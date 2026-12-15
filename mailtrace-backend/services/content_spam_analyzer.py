import re
import email
from email import policy
from collections import Counter

PHISHING_KEYWORDS = [
    "verify your account", "click here immediately", "unauthorized login",
    "security alert", "confirm identity", "kyc update", "pan card link"
]
URGENT_KEYWORDS = [
    "urgent", "immediately", "within 24 hours", "act now",
    "final warning", "expires today", "action required"
]
PASSWORD_KEYWORDS = [
    "password", "reset your password", "confirm password",
    "login credentials", "passcode"
]
OTP_KEYWORDS = [
    "otp", "one time password", "verification code",
    "6-digit code", "sms code"
]
FINANCIAL_KEYWORDS = [
    "bank transfer", "wire transfer", "lottery", "prize money",
    "refund", "invoice overdue", "upi", "cvv", "credit card", "bitcoin"
]
SUSPENSION_KEYWORDS = [
    "account suspended", "account blocked", "account terminated",
    "will be deactivated", "restricted access"
]
SPAM_PROMO_KEYWORDS = [
    "unsubscribe", "100% free", "limited time offer", "buy now",
    "discount", "winner", "click below to claim", "promotion"
]

def analyze_content_and_spam(raw_email: str) -> dict:
    msg = email.message_from_string(raw_email, policy=policy.default)
    subject = msg.get("Subject", "")
    body = ""

    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() in ["text/plain", "text/html"]:
                try:
                    body += part.get_content() + "\n"
                except Exception:
                    pass
    else:
        try:
            body = msg.get_content() if hasattr(msg, "get_content") else raw_email
        except Exception:
            body = raw_email

    full_text = f"{subject}\n{body}".lower()
    clean_text = re.sub(r"<[^>]+>", " ", full_text)

    def match_list(kw_list):
        return [kw for kw in kw_list if kw in clean_text]

    phishing_hits = match_list(PHISHING_KEYWORDS)
    urgent_hits = match_list(URGENT_KEYWORDS)
    password_hits = match_list(PASSWORD_KEYWORDS)
    otp_hits = match_list(OTP_KEYWORDS)
    financial_hits = match_list(FINANCIAL_KEYWORDS)
    suspension_hits = match_list(SUSPENSION_KEYWORDS)
    spam_hits = match_list(SPAM_PROMO_KEYWORDS)

    fake_login_detected = bool(re.search(r"<form|<input[^>]*type=['\"]password['\"]", full_text))
    is_bulk = bool(msg.get("List-Unsubscribe") or msg.get("Precedence", "").lower() in ["bulk", "list"])
    is_promotional = len(spam_hits) >= 2 or "unsubscribe" in clean_text

    sentences = [s.strip() for s in re.split(r"[.!?\n]", clean_text) if len(s.strip()) > 15]
    counts = Counter(sentences)
    repeated_content = any(c > 1 for c in counts.values())

    caps_ratio = sum(1 for c in body if c.isupper()) / max(len(body), 1)
    content_anomaly = caps_ratio > 0.45 or "\u200b" in body or "\u200c" in body

    social_engineering = bool(urgent_hits or suspension_hits or financial_hits)

    return {
        "subject": subject or "(No Subject)",
        "body_preview": clean_text[:500].strip(),
        "phishing_keywords": phishing_hits,
        "fake_login_page_detected": fake_login_detected,
        "urgent_action_detected": bool(urgent_hits),
        "urgent_phrases": urgent_hits,
        "password_request_detected": bool(password_hits),
        "otp_request_detected": bool(otp_hits),
        "financial_fraud_detected": bool(financial_hits),
        "financial_indicators": financial_hits,
        "account_suspension_threats": bool(suspension_hits),
        "social_engineering_detected": social_engineering,
        "content_anomaly_detected": content_anomaly,
        "promotional_email_detected": is_promotional,
        "bulk_email_detected": is_bulk,
        "spam_keywords": spam_hits,
        "unwanted_advertisement": is_promotional and not is_bulk,
        "repeated_content_detected": repeated_content,
        "spam_pattern_score": min(100, len(spam_hits) * 20 + (25 if repeated_content else 0))
    }