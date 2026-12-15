import os
import zipfile
import io
import difflib
import requests

CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "official_domains_cache.txt")
TRANCO_ZIP_URL = "https://tranco-list.eu/top-1m.csv.zip"

# Core Govt / Indian / Global Official Anchors + Dynamic Top 100K Global Domains
ESSENTIAL_OFFICIAL_DOMAINS = {
    "google.com", "gmail.com", "youtube.com", "microsoft.com", "outlook.com", "hotmail.com",
    "live.com", "office.com", "apple.com", "icloud.com", "yahoo.com", "amazon.com", "amazon.in",
    "flipkart.com", "zoho.com", "proton.me", "protonmail.com", "paypal.com", "meta.com",
    "facebook.com", "instagram.com", "whatsapp.com", "x.com", "twitter.com", "linkedin.com",
    "github.com", "sbi.co.in", "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "axisbank.com",
    "kotak.com", "pnbindia.in", "bankofbaroda.in", "canarabank.com", "unionbankofindia.co.in",
    "tn.gov.in", "tnesevai.tn.gov.in", "nic.in", "india.gov.in", "incometax.gov.in",
    "uidai.gov.in", "epfindia.gov.in", "irctc.co.in", "rbi.org.in", "npci.org.in",
    "paytm.com", "phonepe.com", "razorpay.com", "rediffmail.com", "airtel.in", "jio.com"
}

OFFICIAL_SET: set[str] = set()
TOP_BRAND_BASES: dict[str, str] = {}

def edit_distance(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return edit_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (c1 != c2)))
        prev = curr
    return prev[-1]

def load_global_official_domains(limit: int = 100000):
    global OFFICIAL_SET, TOP_BRAND_BASES
    domains = set(ESSENTIAL_OFFICIAL_DOMAINS)

    if not os.path.exists(CACHE_FILE):
        try:
            print("[DomainVerifier] Downloading World Top 100,000 Official Domains database...")
            resp = requests.get(TRANCO_ZIP_URL, timeout=20)
            if resp.status_code == 200:
                with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
                    csv_name = zf.namelist()[0]
                    with zf.open(csv_name) as f:
                        for idx, line in enumerate(f):
                            if idx >= limit:
                                break
                            parts = line.decode("utf-8", errors="ignore").strip().split(",")
                            if len(parts) == 2 and "." in parts[1]:
                                domains.add(parts[1].lower())
                with open(CACHE_FILE, "w", encoding="utf-8") as out:
                    out.write("\n".join(sorted(domains)))
                print(f"[DomainVerifier] Cached {len(domains)} global official domains.")
        except Exception as e:
            print(f"[DomainVerifier] Download skipped ({e}), using core official domains.")

    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            for line in f:
                d = line.strip().lower()
                if d:
                    domains.add(d)

    OFFICIAL_SET = domains
    # Index top 15,000 domains by base name for fast fuzzy lookalike detection
    for d in list(OFFICIAL_SET)[:15000]:
        base = d.split(".")[0]
        if len(base) >= 4 and base not in TOP_BRAND_BASES:
            TOP_BRAND_BASES[base] = d
    for d in ESSENTIAL_OFFICIAL_DOMAINS:
        base = d.split(".")[0]
        TOP_BRAND_BASES[base] = d

# Load at startup
load_global_official_domains()

def verify_against_global_domains(domain: str) -> dict:
    if not domain or "." not in domain:
        return {
            "is_verified_official": False,
            "is_lookalike_typo": False,
            "closest_official_domain": None,
            "warning_message": "Invalid domain format."
        }

    d = domain.lower().strip()
    if d.startswith("www."):
        d = d[4:]

    # 1. Exact Match or Subdomain of Official Domain (e.g., accounts.google.com, mail.tn.gov.in)
    if d in OFFICIAL_SET or d.endswith(".gov.in") or d.endswith(".nic.in") or d.endswith(".edu.in"):
        return {
            "is_verified_official": True,
            "is_lookalike_typo": False,
            "closest_official_domain": d,
            "warning_message": None
        }

    parts = d.split(".")
    if len(parts) > 2:
        parent = ".".join(parts[-2:])
        parent_3 = ".".join(parts[-3:])
        if parent in OFFICIAL_SET or parent_3 in OFFICIAL_SET:
            return {
                "is_verified_official": True,
                "is_lookalike_typo": False,
                "closest_official_domain": parent_3 if parent_3 in OFFICIAL_SET else parent,
                "warning_message": None
            }

    # 2. Check Lookalike / Typosquatting against Global Official Domains
    input_base = parts[0]
    best_official = None
    best_score = 0.0

    # Fast check against ESSENTIAL_OFFICIAL_DOMAINS first
    for off in ESSENTIAL_OFFICIAL_DOMAINS:
        off_base = off.split(".")[0]
        dist_base = edit_distance(input_base, off_base)
        dist_full = edit_distance(d, off)
        ratio = difflib.SequenceMatcher(None, input_base, off_base).ratio()

        if (len(off_base) >= 4 and (dist_base <= 2 or dist_full <= 2)) or (ratio >= 0.78 and len(input_base) >= 4):
            best_official = off
            best_score = ratio
            break

        # Brand keyword embedded in fake domain (e.g. google-verify.xyz, sbi-kyc.in)
        if len(off_base) >= 3 and off_base in input_base and d != off:
            best_official = off
            best_score = 0.85
            break

    # Check against broader Top 15,000 Global Domains
    if not best_official and len(input_base) >= 4:
        matches = difflib.get_close_matches(input_base, TOP_BRAND_BASES.keys(), n=1, cutoff=0.84)
        if matches:
            matched_base = matches[0]
            candidate_off = TOP_BRAND_BASES[matched_base]
            if edit_distance(input_base, matched_base) <= 2:
                best_official = candidate_off
                best_score = 0.88

    if best_official:
        warning = (
            f"FAKE / LOOKALIKE DOMAIN DETECTED: '{d}' is NOT an official domain! "
            f"The real official domain is '{best_official}'."
        )
        return {
            "is_verified_official": False,
            "is_lookalike_typo": True,
            "closest_official_domain": best_official,
            "similarity": round(best_score * 100, 1),
            "warning_message": warning
        }

    return {
        "is_verified_official": False,
        "is_lookalike_typo": False,
        "closest_official_domain": None,
        "warning_message": None
    }