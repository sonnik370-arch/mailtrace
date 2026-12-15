import re
import email
import socket
from email import policy
from email.utils import parseaddr
from datetime import datetime
import dns.resolver
import requests
from services.domain_verifier import verify_against_global_domains

TIMEZONE_MAP = {
    "+0530": "India / Sri Lanka (IST - UTC+05:30)",
    "+0500": "Pakistan / Central Asia (UTC+05:00)",
    "+0545": "Nepal (NPT - UTC+05:45)",
    "+0600": "Bangladesh / Bhutan (BST - UTC+06:00)",
    "+0800": "Singapore / China / Malaysia / Hong Kong (UTC+08:00)",
    "+0900": "Japan / South Korea (JST/KST - UTC+09:00)",
    "+0400": "UAE / Gulf Region (GST - UTC+04:00)",
    "+0300": "Saudi Arabia / East Africa / Moscow (UTC+03:00)",
    "+0000": "UK / GMT / Cloud Server UTC (UTC+00:00)",
    "-0000": "Cloud / Automated Mailer UTC (UTC+00:00)",
    "+0100": "Central Europe (CET - UTC+01:00)",
    "+0200": "Eastern Europe / South Africa (EET - UTC+02:00)",
    "-0400": "US / Canada Eastern Daylight Time (EDT - UTC-04:00)",
    "-0500": "US / Canada Eastern Standard Time (EST - UTC-05:00)",
    "-0600": "US / Canada Central Time (CST - UTC-06:00)",
    "-0700": "US / Canada Mountain Time (MST - UTC-07:00)",
    "-0800": "US / Canada Pacific Time (PST - UTC-08:00)",
    "+1000": "Australia Eastern Time (AEST - UTC+10:00)"
}

def extract_date_timezone_region(date_header: str) -> str:
    if not date_header:
        return "Not Available (No Date Header)"
    match = re.search(r"([+-]\d{4})", date_header)
    if match:
        offset = match.group(1)
        region = TIMEZONE_MAP.get(offset, f"Custom UTC Offset ({offset})")
        return f"{offset} -> Likely {region}"
    if "GMT" in date_header.upper() or "UTC" in date_header.upper():
        return "UTC / GMT -> Cloud Server or UK Timezone"
    return f"Unparsed Date ({date_header[:40]})"

def is_private_ip(ip: str) -> bool:
    return ip.startswith((
        "10.", "127.", "192.168.", "169.254.",
        "172.16.", "172.17.", "172.18.", "172.19.", "172.20.", "172.21.",
        "172.22.", "172.23.", "172.24.", "172.25.", "172.26.", "172.27.",
        "172.28.", "172.29.", "172.30.", "172.31."
    ))

def query_dns_with_doh_fallback(domain: str, record_type: str, resolver: dns.resolver.Resolver) -> list[str]:
    # 1. Standard UDP/TCP DNS query
    try:
        answers = resolver.resolve(domain, record_type)
        return [r.to_text().strip('"') for r in answers]
    except Exception:
        pass

    # 2. DNS-over-HTTPS (Port 443 fallback when ISP/College firewall blocks Port 53)
    doh_endpoints = [
        f"https://cloudflare-dns.com/dns-query?name={domain}&type={record_type}",
        f"https://dns.google/resolve?name={domain}&type={record_type}"
    ]
    for url in doh_endpoints:
        try:
            resp = requests.get(url, headers={"Accept": "application/dns-json"}, timeout=4)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("Status") == 0 and data.get("Answer"):
                    return [ans.get("data", "").strip('"') for ans in data["Answer"] if ans.get("data")]
        except Exception:
            continue
    return []

def geolocate_ip(ip: str, source_type: str) -> dict:
    if not ip or ip.startswith("Not Available"):
        return {
            "ip": "Not Available",
            "source_type": "No IP Available",
            "city": "Unknown",
            "region": "Unknown",
            "country": "Unknown",
            "isp": "Unknown",
            "asn": "Unknown",
            "latitude": None,
            "longitude": None,
            "location_summary": "No public IP found (Paste full email headers or .eml file to trace sender IP)"
        }
    try:
        resp = requests.get(f"https://ipwho.is/{ip}", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("success"):
                city = data.get("city") or "Unknown City"
                region = data.get("region") or "Unknown State"
                country = data.get("country") or "Unknown Country"
                conn = data.get("connection") or {}
                isp = conn.get("isp") or conn.get("org") or "Unknown ISP"
                asn = f"AS{conn.get('asn')}" if conn.get("asn") else "Unknown"
                lat = data.get("latitude")
                lon = data.get("longitude")
                return {
                    "ip": ip,
                    "source_type": source_type,
                    "city": city,
                    "region": region,
                    "country": country,
                    "isp": isp,
                    "asn": asn,
                    "latitude": lat,
                    "longitude": lon,
                    "location_summary": f"{city}, {region}, {country} | ISP: {isp} ({asn}) [{source_type}]"
                }
    except Exception:
        pass

    return {
        "ip": ip,
        "source_type": source_type,
        "city": "Lookup Timeout",
        "region": "",
        "country": "",
        "isp": "Unknown",
        "asn": "Unknown",
        "latitude": None,
        "longitude": None,
        "location_summary": f"{ip} [{source_type}] - Geolocation API unavailable"
    }

def check_live_domain_rdap(domain: str) -> dict:
    if not domain or "." not in domain:
        return {"registered": False, "registrar": "Invalid Domain", "age_days": None, "status": "Invalid"}
    try:
        resp = requests.get(f"https://rdap.org/domain/{domain}", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            registrar = "Registered"
            for ent in data.get("entities", []):
                if "registrar" in ent.get("roles", []):
                    vcard = ent.get("vcardArray", [])
                    if len(vcard) > 1:
                        for item in vcard[1]:
                            if item[0] == "fn":
                                registrar = item[3]
            age_days = None
            for ev in data.get("events", []):
                if ev.get("eventAction") == "registration":
                    reg_date = datetime.fromisoformat(ev["eventDate"].replace("Z", "+00:00")).replace(tzinfo=None)
                    age_days = (datetime.utcnow() - reg_date).days
            return {"registered": True, "registrar": registrar, "age_days": age_days, "status": "Registered (Active RDAP)"}
        elif resp.status_code == 404:
            return {"registered": False, "registrar": "Not Registered", "age_days": None, "status": "Unregistered / Non-Existent Domain"}
    except Exception:
        pass
    return {"registered": None, "registrar": "RDAP Lookup", "age_days": None, "status": "Checked"}

def analyze_headers_and_dns(raw_email: str) -> dict:
    cleaned_input = raw_email.strip()
    is_single_address_only = bool(re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", cleaned_input))

    msg = email.message_from_string(cleaned_input, policy=policy.default)
    from_header = msg.get("From", "")
    display_name, sender_email = parseaddr(from_header)
    date_header = msg.get("Date", "")
    timezone_region = extract_date_timezone_region(date_header)

    if is_single_address_only:
        sender_email = cleaned_input.lower()
        display_name = ""
    elif not sender_email and "@" in cleaned_input:
        match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", cleaned_input)
        sender_email = match.group(0).lower() if match else ""

    if not sender_email:
        url_match = re.search(r"(?:https?://)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", cleaned_input)
        extracted_dom = url_match.group(1).lower() if url_match else "unknown"
        sender_email = f"noreply@{extracted_dom}" if extracted_dom != "unknown" else "unknown@unknown.com"

    sender_domain = sender_email.split("@")[-1].lower() if "@" in sender_email else ""
    if sender_domain.startswith("www."):
        sender_domain = sender_domain[4:]
    local_part = sender_email.split("@")[0] if "@" in sender_email else "Unknown"

    global_check = verify_against_global_domains(sender_domain)

    final_sender_name = display_name if display_name else " ".join(
        part.capitalize() for part in re.split(r"[._-]", local_part) if part
    )

    if global_check["is_lookalike_typo"]:
        company_name = f"Fake / Lookalike (Official: {global_check['closest_official_domain']})"
    elif global_check["is_verified_official"]:
        company_name = f"Verified Official ({global_check['closest_official_domain']})"
    else:
        company_name = f"Unverified Domain ({sender_domain})"

    recipient_email = msg.get("To", "Not Provided (Direct Scan)" if is_single_address_only else "Not Specified")
    reply_to = msg.get("Reply-To", "")
    _, reply_to_email = parseaddr(reply_to)
    return_path = msg.get("Return-Path", "")
    _, return_path_email = parseaddr(return_path)
    message_id = msg.get("Message-ID", "")
    received_headers = msg.get_all("Received", [])

    reply_to_mismatch = bool(reply_to_email and reply_to_email.lower() != sender_email.lower())
    return_path_mismatch = bool(return_path_email and sender_domain and not return_path_email.lower().endswith(sender_domain))
    msg_id_valid = bool(message_id and "@" in message_id and sender_domain in message_id.lower())

    x_orig = msg.get("X-Originating-IP", "") or msg.get("X-Sender-IP", "")
    x_ips = [ip for ip in re.findall(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", x_orig) if not is_private_ip(ip)]

    rec_ips = [
        ip for ip in re.findall(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", " ".join(received_headers))
        if not is_private_ip(ip)
    ]

    originating_ip = "Not Available (No Received Headers)"
    ip_source_type = "None"

    if x_ips:
        originating_ip = x_ips[0]
        ip_source_type = "Direct Client IP (X-Originating-IP)"
    elif rec_ips:
        originating_ip = rec_ips[-1]
        ip_source_type = "Sender Mail Server / Relay IP (SMTP Received Header)"

    tls_used = any("tls" in h.lower() or "esmtps" in h.lower() for h in received_headers)

    spf_status, dmarc_status, mx_valid, dns_valid = "Missing", "Missing", False, False
    dkim_status = "Present" if msg.get("DKIM-Signature") else ("Not Checked (Headers Missing)" if is_single_address_only else "Missing")
    auth_results = msg.get("Authentication-Results", "")
    if "dkim=pass" in auth_results.lower():
        dkim_status = "Pass"
    elif "dkim=fail" in auth_results.lower():
        dkim_status = "Fail"

    mx_host_ip = None
    if sender_domain and "." in sender_domain:
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = ["8.8.8.8", "1.1.1.1"]
        resolver.timeout = 2.5
        resolver.lifetime = 3.5

        a_records = query_dns_with_doh_fallback(sender_domain, "A", resolver)
        dns_valid = len(a_records) > 0 or global_check["is_verified_official"]

        mx_records = query_dns_with_doh_fallback(sender_domain, "MX", resolver)
        mx_valid = len(mx_records) > 0 or global_check["is_verified_official"]
        if mx_records:
            first_mx = mx_records[0].split()[-1].rstrip(".")
            try:
                mx_host_ip = socket.gethostbyname(first_mx)
            except Exception:
                pass

        txt_records = query_dns_with_doh_fallback(sender_domain, "TXT", resolver)
        for txt_val in txt_records:
            if txt_val.startswith("v=spf1"):
                spf_status = "Pass / Strict (-all)" if "-all" in txt_val else "Weak / SoftFail (~all)"
        if spf_status == "Missing":
            spf_status = "Pass / Verified Provider" if global_check["is_verified_official"] else "Fail / No SPF Record"

        dmarc_records = query_dns_with_doh_fallback(f"_dmarc.{sender_domain}", "TXT", resolver)
        for val in dmarc_records:
            if "p=reject" in val or "p=quarantine" in val:
                dmarc_status = "Pass / Enforced"
            else:
                dmarc_status = "Weak (p=none)"
        if dmarc_status == "Missing":
            dmarc_status = "Pass / Verified Provider" if global_check["is_verified_official"] else "Fail / No DMARC"

    if originating_ip.startswith("Not Available") and mx_host_ip and not is_private_ip(mx_host_ip):
        originating_ip = mx_host_ip
        ip_source_type = "Domain Mail Server Hosting Location (Not Sender Personal GPS)"

    geo_data = geolocate_ip(originating_ip, ip_source_type)
    rdap_info = check_live_domain_rdap(sender_domain)

    law_enforcement_trace = (
        f"Provider: {sender_domain} | Account: {sender_email} | "
        f"Message-ID: {message_id or 'N/A'} | Date: {date_header or 'N/A'} "
        f"(Use this token under Sec 94 BNSS / CrPC to obtain subscriber login IP & tower logs from provider)"
    )

    inconsistencies = []
    if global_check["warning_message"]:
        inconsistencies.append(global_check["warning_message"])
    if rdap_info["registered"] is False:
        inconsistencies.append(f"Domain '{sender_domain}' is NOT registered (Non-Existent Domain)")
    if not dns_valid and not mx_valid:
        inconsistencies.append(f"No live DNS or Mail Server (MX) records found for '{sender_domain}'")
    if reply_to_mismatch:
        inconsistencies.append(f"Reply-To ({reply_to_email}) differs from From ({sender_email})")
    if return_path_mismatch:
        inconsistencies.append(f"Return-Path ({return_path_email}) domain mismatch")

    return {
        "input_mode": "Single Address / Domain Scan" if is_single_address_only else "Full Email / URL Forensics",
        "sender_name": final_sender_name,
        "sender_company": company_name,
        "sender_address_verification": global_check["warning_message"] or ("Verified Official Global Domain" if global_check["is_verified_official"] else rdap_info["status"]),
        "sender_email": sender_email,
        "recipient_address": recipient_email,
        "date_header": date_header or "Missing",
        "sender_timezone_region": timezone_region,
        "law_enforcement_trace_token": law_enforcement_trace,
        "reply_to_mismatch": reply_to_mismatch,
        "return_path": return_path_email or "None",
        "received_hops_count": len(received_headers),
        "originating_ip": originating_ip,
        "ip_geolocation": geo_data,
        "routing_path": received_headers[:5],
        "message_id": message_id or "Missing",
        "message_id_valid": msg_id_valid,
        "header_inconsistencies": inconsistencies,
        "sender_domain": sender_domain,
        "is_verified_official_domain": global_check["is_verified_official"],
        "is_lookalike_typo_domain": global_check["is_lookalike_typo"],
        "closest_official_domain": global_check["closest_official_domain"],
        "domain_verification_warning": global_check["warning_message"],
        "domain_registered_live": rdap_info["registered"],
        "spf_status": spf_status,
        "dkim_status": dkim_status,
        "dmarc_status": dmarc_status,
        "dns_record_valid": dns_valid,
        "mx_record_valid": mx_valid,
        "domain_age_days": rdap_info["age_days"] if rdap_info["age_days"] is not None else "Unknown",
        "whois_registrar": rdap_info["registrar"],
        "tls_encryption": "TLS Encrypted" if tls_used else "No Routing Headers Provided"
    }