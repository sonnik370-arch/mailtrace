import os
import re
import ssl
import socket
import difflib
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "rb.gy", "cutt.ly"}
SUSPICIOUS_TLDS = {".xyz", ".top", ".tk", ".ml", ".ga", ".cf", ".gq", ".icu", ".buzz", ".click", ".loan"}

OFFICIAL_BRAND_DOMAINS = {
    "google": ["google.com", "accounts.google.com"],
    "sbi": ["sbi.co.in", "onlinesbi.sbi"],
    "state bank of india": ["sbi.co.in", "onlinesbi.sbi"],
    "hdfc": ["hdfcbank.com"],
    "icici": ["icicibank.com"],
    "axis bank": ["axisbank.com"],
    "tamil nadu": ["tn.gov.in", "tnesevai.tn.gov.in"],
    "tnega": ["tnesevai.tn.gov.in", "tn.gov.in"],
    "nic": ["nic.in"],
    "income tax": ["incometax.gov.in"],
    "epfo": ["epfindia.gov.in"],
    "uidai": ["uidai.gov.in"],
    "aadhaar": ["uidai.gov.in"],
    "paypal": ["paypal.com"],
    "microsoft": ["microsoft.com", "live.com", "office.com"],
    "amazon": ["amazon.in", "amazon.com"],
    "apple": ["apple.com", "icloud.com"],
    "irctc": ["irctc.co.in"],
    "flipkart": ["flipkart.com"]
}

def check_https_cert(hostname: str) -> bool:
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.socket(), server_hostname=hostname) as s:
            s.settimeout(3.0)
            s.connect((hostname, 443))
            cert = s.getpeercert()
            return bool(cert)
    except Exception:
        return False

def follow_redirects(url: str) -> list:
    chain = [url]
    try:
        resp = requests.head(url, allow_redirects=True, timeout=4, headers={"User-Agent": "Mozilla/5.0"})
        for r in resp.history:
            chain.append(r.headers.get("Location", r.url))
        if resp.url not in chain:
            chain.append(resp.url)
    except Exception:
        pass
    return chain

def inspect_live_webpage(url: str, domain: str) -> dict:
    result = {
        "reachable": False,
        "page_title": "Unreachable / Blocked",
        "has_login_form": False,
        "impersonated_brand": None,
        "is_unofficial_clone": False,
        "clone_reason": "None"
    }
    try:
        resp = requests.get(
            url,
            timeout=5,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) MailTraceForensics/1.0"},
            allow_redirects=True
        )
        if resp.status_code == 200 and "text/html" in resp.headers.get("Content-Type", ""):
            result["reachable"] = True
            final_domain = urlparse(resp.url).hostname.lower() if urlparse(resp.url).hostname else domain
            soup = BeautifulSoup(resp.text, "html.parser")
            title = soup.title.string.strip() if soup.title and soup.title.string else "No Title"
            result["page_title"] = title[:120]
            result["has_login_form"] = bool(soup.find("input", {"type": "password"}))

            page_text = f"{title} {soup.get_text(' ', strip=True)[:2500]}".lower()

            for brand, official_list in OFFICIAL_BRAND_DOMAINS.items():
                if brand in page_text or brand.replace(" ", "") in final_domain:
                    is_official = any(final_domain == off or final_domain.endswith("." + off) for off in official_list)
                    if not is_official:
                        result["impersonated_brand"] = brand.upper()
                        result["is_unofficial_clone"] = True
                        result["clone_reason"] = (
                            f"FAKE / UNOFFICIAL PAGE: '{final_domain}' is NOT {brand.upper()}'s official domain! "
                            f"Official domain is '{official_list[0]}'."
                        )
                        break
    except Exception:
        pass
    return result

def check_threat_intel_apis(url: str, domain: str, originating_ip: str) -> dict:
    vt_result = "Not Configured"
    gsb_result = "Not Configured"
    urlhaus_result = "Clean"
    abuseipdb_score = 0

    try:
        r = requests.post("https://urlhaus-api.abuse.ch/v1/url/", data={"url": url}, timeout=4)
        if r.status_code == 200 and r.json().get("query_status") == "ok":
            urlhaus_result = "MALICIOUS (Listed on URLhaus)"
    except Exception:
        urlhaus_result = "Lookup Timeout"

    gsb_key = os.getenv("GOOGLE_SAFE_BROWSING_KEY")
    if gsb_key and "your_" not in gsb_key:
        try:
            payload = {
                "client": {"clientId": "mailtrace-tn", "clientVersion": "1.0"},
                "threatInfo": {
                    "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
                    "platformTypes": ["ANY_PLATFORM"],
                    "threatEntryTypes": ["URL"],
                    "threatEntries": [{"url": url}]
                }
            }
            res = requests.post(f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={gsb_key}", json=payload, timeout=4)
            gsb_result = "THREAT DETECTED" if res.json().get("matches") else "Clean"
        except Exception:
            gsb_result = "API Error"

    vt_key = os.getenv("VIRUSTOTAL_API_KEY")
    if vt_key and "your_" not in vt_key:
        try:
            import base64
            url_id = base64.urlsafe_b64encode(url.encode()).decode().strip("=")
            res = requests.get(f"https://www.virustotal.com/api/v3/urls/{url_id}", headers={"x-apikey": vt_key}, timeout=4)
            if res.status_code == 200:
                stats = res.json()["data"]["attributes"]["last_analysis_stats"]
                vt_result = f"Malicious: {stats.get('malicious', 0)}, Suspicious: {stats.get('suspicious', 0)}"
        except Exception:
            vt_result = "API Error"

    abuse_key = os.getenv("ABUSEIPDB_API_KEY")
    if abuse_key and "your_" not in abuse_key and originating_ip not in ["Not Found", "", "Not Available (No Received Headers)"]:
        try:
            res = requests.get(
                "https://api.abuseipdb.com/api/v2/check",
                headers={"Key": abuse_key, "Accept": "application/json"},
                params={"ipAddress": originating_ip, "maxAgeInDays": 90},
                timeout=4
            )
            if res.status_code == 200:
                abuseipdb_score = res.json()["data"].get("abuseConfidenceScore", 0)
        except Exception:
            pass

    return {
        "virustotal": vt_result,
        "google_safe_browsing": gsb_result,
        "urlhaus": urlhaus_result,
        "abuseipdb_confidence": abuseipdb_score
    }

def analyze_urls_and_iocs(raw_email: str, originating_ip: str) -> dict:
    # Extract both http(s):// URLs and bare domains like gooogle.com
    http_urls = re.findall(r"https?://[^\s<>\"'\)\]]+", raw_email)
    bare_domains = re.findall(r"(?<![@\w.-])\b([a-zA-Z0-9-]+\.(?:com|in|org|net|co\.in|gov\.in|xyz|top|tk|icu|info|biz))\b", raw_email)
    for bd in bare_domains:
        if not any(bd in u for u in http_urls):
            http_urls.append(f"https://{bd}")

    urls = list(set(http_urls))
    url_reports = []
    extracted_domains = set()
    malicious_count = 0
    unofficial_pages = []

    for u in urls[:15]:
        parsed = urlparse(u)
        domain = parsed.hostname.lower() if parsed.hostname else ""
        if domain.startswith("www."):
            domain = domain[4:]
        extracted_domains.add(domain)
        base_name = domain.split(".")[0]

        is_shortened = domain in SHORTENERS
        is_ip_url = bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", domain))
        is_homograph = domain.startswith("xn--") or any(ord(ch) > 127 for ch in domain)
        has_suspicious_tld = any(domain.endswith(tld) for tld in SUSPICIOUS_TLDS)
        https_valid = check_https_cert(domain) if parsed.scheme == "https" and domain else False
        redirects = follow_redirects(u) if is_shortened else [u]

        # Check Typosquatting & Brand Spoofing (e.g. gooogle.com vs google.com)
        typosquat_target = None
        domain_brand_spoof = None
        custom_warning = None

        for brand, official_list in OFFICIAL_BRAND_DOMAINS.items():
            primary_official = official_list[0]
            official_base = primary_official.split(".")[0]

            if any(domain == off or domain.endswith("." + off) for off in official_list):
                break

            full_ratio = difflib.SequenceMatcher(None, domain, primary_official).ratio()
            base_ratio = difflib.SequenceMatcher(None, base_name, official_base).ratio()
            token = brand.replace(" ", "")

            if (0.72 <= full_ratio < 1.0) or (0.75 <= base_ratio < 1.0 and len(base_name) >= 3) or (len(token) >= 3 and token in domain):
                typosquat_target = primary_official
                domain_brand_spoof = brand.upper()
                custom_warning = (
                    f"FAKE DOMAIN ALERT: '{domain}' is NOT {brand.upper()}'s official domain! "
                    f"The real official domain is '{primary_official}'."
                )
                break

        webpage_info = inspect_live_webpage(u, domain)
        intel = check_threat_intel_apis(u, domain, originating_ip)

        is_unofficial = bool(custom_warning or webpage_info["is_unofficial_clone"])
        if is_unofficial:
            unofficial_pages.append(custom_warning or webpage_info["clone_reason"])

        is_flagged = (
            is_ip_url or is_homograph or bool(typosquat_target) or is_unofficial
            or "MALICIOUS" in intel["urlhaus"] or "THREAT" in intel["google_safe_browsing"]
        )
        if is_flagged:
            malicious_count += 1

        url_reports.append({
            "url": u,
            "domain": domain,
            "is_shortened": is_shortened,
            "redirect_chain": redirects,
            "ip_based_url": is_ip_url,
            "https_cert_valid": https_valid,
            "typosquatting_target": typosquat_target,
            "homograph_attack": is_homograph,
            "suspicious_tld": has_suspicious_tld,
            "unofficial_page_detected": is_unofficial,
            "domain_warning": custom_warning,
            "webpage_inspection": webpage_info,
            "threat_intel": intel,
            "verdict": custom_warning if custom_warning else ("Malicious / Phishing" if is_flagged else ("Suspicious" if (is_shortened or has_suspicious_tld) else "Clean"))
        })

    return {
        "total_urls": len(urls),
        "malicious_urls_count": malicious_count,
        "unofficial_pages_detected": unofficial_pages,
        "url_details": url_reports,
        "iocs": {
            "urls": urls,
            "domains": list(extracted_domains),
            "ips": [originating_ip] if originating_ip not in ["Not Found", "Not Available (No Received Headers)"] else []
        }
    }