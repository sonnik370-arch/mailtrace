def calculate_weighted_risk(header: dict, content: dict, urls: dict, attach: dict, ai: dict) -> dict:
    tech_score = 0

    # 1. Global Official Domains Database + Live DNS/MX Posture
    if header.get("is_lookalike_typo_domain"):
        tech_score += 88
    elif header.get("domain_registered_live") is False:
        tech_score += 80
    elif not header.get("dns_record_valid", False) and not header.get("mx_record_valid", False):
        tech_score += 75
    elif not header.get("mx_record_valid", False):
        tech_score += 55
    elif header.get("is_verified_official_domain"):
        tech_score += 5
    else:
        tech_score += 35  # Valid DNS/MX, but not in Top 100K Official Domains

    age = header.get("domain_age_days")
    if isinstance(age, int):
        if age < 30:
            tech_score += 40
        elif age < 180:
            tech_score += 20

    # 2. Header Spoofing Signals
    if header.get("reply_to_mismatch"):
        tech_score += 35
    if header.get("received_hops_count", 0) > 0:
        if "Fail" in header.get("spf_status", ""):
            tech_score += 20
        if "Fail" in header.get("dmarc_status", ""):
            tech_score += 20

    # 3. Malicious / Phishing Content Signals
    if content.get("password_request_detected") or content.get("otp_request_detected"):
        tech_score += 45
    if content.get("fake_login_page_detected"):
        tech_score += 45
    if content.get("urgent_action_detected"):
        tech_score += 20
    if content.get("account_suspension_threats"):
        tech_score += 25
    if content.get("financial_fraud_detected"):
        tech_score += 35
    if content.get("promotional_email_detected"):
        tech_score += 20

    # 4. Live Threat Intel APIs
    for u in urls.get("url_details", []):
        intel = u.get("threat_intel", {})
        if "MALICIOUS" in intel.get("urlhaus", "") or "THREAT" in intel.get("google_safe_browsing", ""):
            tech_score += 70
        if "Malicious:" in intel.get("virustotal", "") and "Malicious: 0" not in intel.get("virustotal", ""):
            tech_score += 65
        if intel.get("abuseipdb_confidence", 0) > 50:
            tech_score += 40
        if u.get("ip_based_url"):
            tech_score += 45
        if u.get("is_shortened"):
            tech_score += 20

    # 5. Attachments
    if attach.get("has_attachment"):
        att = attach["attachments"][0]
        if att["attachment_risk"] == "Critical":
            tech_score += 70
        elif att["attachment_risk"] == "High":
            tech_score += 40

    tech_score = min(100, tech_score)

    ai_score = ai.get("ai_risk_score")
    if isinstance(ai_score, (int, float)):
        final_score = max(tech_score, int(ai_score))
    else:
        final_score = tech_score

    if header.get("is_lookalike_typo_domain") or ai.get("is_lookalike_or_fake_domain"):
        final_score = max(final_score, 88)

    final_score = max(0, min(100, final_score))

    if final_score >= 80:
        risk_level = "Critical"
        verdict = "Critical Threat / Fake or Lookalike Domain"
        action = "BLOCK & QUARANTINE IMMEDIATELY: Fraudulent, lookalike, or malicious domain/content detected."
    elif final_score >= 55:
        risk_level = "High"
        verdict = "High-Risk / Unverified Threat"
        action = "QUARANTINE EMAIL: Block sender domain at email gateway and alert recipient."
    elif final_score >= 25:
        risk_level = "Medium"
        verdict = "Suspicious / Unverified Domain"
        action = "FLAG WITH WARNING BANNER: Domain is not in the Global Official Domains Database."
    else:
        risk_level = "Low"
        verdict = "Safe / Verified Global Official Domain"
        action = "ALLOW DELIVERY: Domain verified in Global Official Domains Database with no malicious indicators."

    warning_msg = header.get("domain_verification_warning") or ai.get("domain_verification_warning")

    return {
        "risk_score": final_score,
        "risk_level": risk_level,
        "overall_verdict": verdict,
        "threat_category": ai.get("intent_classification", "Legitimate"),
        "threat_confidence_score": "98%" if (header.get("is_lookalike_typo_domain") or header.get("is_verified_official_domain")) else "88%",
        "weighted_risk_factors": {"technical_score": tech_score, "ai_score": ai_score},
        "risk_explanation": warning_msg or ai.get("ai_explanation"),
        "recommended_security_action": warning_msg or ai.get("recommended_action") or action
    }