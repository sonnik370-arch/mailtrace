import os
import json
import re
import time
import requests

def call_gemini_api(prompt: str, api_key: str) -> dict | None:
    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.5-flash"]
    for model_name in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"}
        }
        for attempt in range(2):
            try:
                res = requests.post(url, json=payload, timeout=25)
                if res.status_code == 200:
                    data = res.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    clean_json = re.sub(r"```json|```", "", text).strip()
                    print(f"[Gemini {model_name} SUCCESS]")
                    return json.loads(clean_json)
                elif res.status_code in (429, 503):
                    print(f"[Gemini {model_name} HTTP {res.status_code}] retrying...")
                    time.sleep(1.5)
                else:
                    print(f"[Gemini {model_name} HTTP {res.status_code}]: {res.text[:160]}")
                    break
            except Exception as e:
                print(f"[Gemini {model_name} Error]: {e}")
                break
    return None

def run_ai_xai_analysis(raw_email: str, header_data: dict, content_data: dict, url_data: dict) -> dict:
    has_tamil = bool(re.search(r"[\u0B80-\u0BFF]", raw_email))
    language = "Tamil / Bilingual" if has_tamil else "English"

    is_official = header_data.get("is_verified_official_domain", False)
    is_lookalike = header_data.get("is_lookalike_typo_domain", False)
    official_domain = header_data.get("closest_official_domain")
    db_warning = header_data.get("domain_verification_warning")

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key and "your_" not in gemini_key:
        prompt = f"""
        You are a Government Cyber Forensics AI Analyst. We verified the domain against the World Top 100,000 Official Domains Database + Live DNS/RDAP.
        Global Official Database Verdict:
        - Sender Domain: {header_data.get("sender_domain")}
        - Verified Official Global Domain: {is_official}
        - Lookalike / Typo Domain Detected: {is_lookalike}
        - Closest Real Official Domain: {official_domain}
        - Database Warning: {db_warning}

        Return strictly valid JSON:
        {{
          "domain_exists_and_legitimate": {str(is_official).lower()},
          "is_lookalike_or_fake_domain": {str(is_lookalike).lower()},
          "official_real_domain": "{official_domain or header_data.get('sender_domain')}",
          "domain_verification_warning": {json.dumps(db_warning)},
          "extracted_sender_name": "sender person or team name",
          "extracted_company_name": "organization or provider name",
          "intent_classification": "Legitimate | Domain Typosquatting | Fake / Unregistered Domain | Credential Harvesting | Financial Fraud | Marketing Spam",
          "ai_risk_score": 10,
          "suspicious_sentences": [],
          "ai_explanation": "clear 2-3 sentence forensic explanation referencing the Global Official Domains Database and email content",
          "xai_feature_contributions": [{{"feature": "indicator", "impact": "Critical/High/Medium/Low", "reason": "why"}}],
          "recommended_action": "specific SOC action"
        }}

        Rules:
        - If Lookalike / Typo Domain Detected is True ({is_lookalike}), you MUST keep is_lookalike_or_fake_domain=true, preserve domain_verification_warning, and set ai_risk_score between 85 and 98.
        - If Verified Official Global Domain is True ({is_official}) and there is no phishing/OTP/malware content, set ai_risk_score between 5 and 15 (Low Risk).
        - If Verified Official Global Domain is False and DNS/MX is invalid, set ai_risk_score between 75 and 92.

        Technical Header Data: {json.dumps(header_data)}
        Content Signals: {json.dumps(content_data)}
        URL Threat Intel: {json.dumps(url_data)}
        Raw Input:
        {raw_email[:3500]}
        """
        ai_out = call_gemini_api(prompt, gemini_key)
        if ai_out and isinstance(ai_out, dict):
            ai_out["language_detected"] = language
            if db_warning:
                ai_out["is_lookalike_or_fake_domain"] = True
                ai_out["domain_verification_warning"] = db_warning
            return ai_out

    # Deterministic Fallback powered by Global Official Domains Database
    has_valid_mail_infra = bool(header_data.get("dns_record_valid") and header_data.get("mx_record_valid"))
    is_unregistered = (header_data.get("domain_registered_live") is False) or (not has_valid_mail_infra)

    if is_lookalike:
        score = 90
        intent = "Domain Typosquatting / Brand Impersonation"
        explanation = db_warning
    elif is_unregistered:
        score = 80
        intent = "Fake / Unregistered Mail Domain"
        explanation = f"Domain '{header_data.get('sender_domain')}' is not in the Global Official Domains Database and lacks valid DNS/MX mail records."
    elif is_official:
        score = 8
        intent = "Legitimate Official Domain"
        explanation = f"'{header_data.get('sender_domain')}' is verified in the Global Official Domains Database with active DNS & MX records."
    else:
        score = 45
        intent = "Unverified / Non-Top Global Domain"
        explanation = f"'{header_data.get('sender_domain')}' is not in the Top 100,000 Official Domains Database; manual verification advised."

    return {
        "language_detected": language,
        "domain_exists_and_legitimate": is_official and not is_unregistered,
        "is_lookalike_or_fake_domain": is_lookalike or is_unregistered,
        "official_real_domain": official_domain or header_data.get("sender_domain"),
        "domain_verification_warning": db_warning,
        "extracted_sender_name": header_data.get("sender_name"),
        "extracted_company_name": header_data.get("sender_company"),
        "intent_classification": intent,
        "ai_risk_score": score,
        "suspicious_sentences": [],
        "ai_explanation": explanation,
        "xai_feature_contributions": [],
        "recommended_action": "Block lookalike/unverified domain." if score >= 55 else "Safe to allow."
    }