from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import EmailAnalysis
from security import encrypt_data, decrypt_data, log_audit
from services.header_dns_analyzer import analyze_headers_and_dns
from services.content_spam_analyzer import analyze_content_and_spam
from services.url_threat_intel import analyze_urls_and_iocs
from services.attachment_sandbox import analyze_attachment
from services.ai_xai_engine import run_ai_xai_analysis
from services.risk_scorer import calculate_weighted_risk
from services.report_generator import trigger_security_alerts_and_siem
from services.url_screenshot_sandbox import capture_cloud_url_screenshot

router = APIRouter(prefix="/api", tags=["Forensic Analysis"])

class ScreenshotRequest(BaseModel):
    url: str

@router.post("/sandbox-screenshot")
def get_on_demand_cloud_screenshot(req: ScreenshotRequest):
    if not req.url or not req.url.strip():
        raise HTTPException(status_code=400, detail="Valid URL is required")
    return capture_cloud_url_screenshot(req.url.strip())

def build_forensic_table(header, content, urls, attach, ai, risk, meta, sender_name_final, sender_company_final) -> list:
    is_low_risk = risk["risk_score"] < 25
    is_high_risk = risk["risk_score"] >= 55

    domain_ok = bool(header.get("is_verified_official_domain")) and not header.get("is_lookalike_typo_domain")
    domain_bad = bool(header.get("is_lookalike_typo_domain")) or (header.get("domain_registered_live") is False)

    spf_dkim_ok = "Pass" in header["spf_status"] and "Pass" in header["dmarc_status"]
    spf_dkim_bad = "Fail" in header["spf_status"] and "Fail" in header["dmarc_status"]

    dns_mx_ok = bool(header["dns_record_valid"] and header["mx_record_valid"])
    dns_mx_bad = not header["dns_record_valid"] and not header["mx_record_valid"]

    cred_bad = bool(content["password_request_detected"] or content["otp_request_detected"] or content["financial_fraud_detected"])
    login_bad = bool(content["fake_login_page_detected"] or content["account_suspension_threats"])
    urls_bad = urls["malicious_urls_count"] > 0

    loc_meta = attach.get("location_metadata") or {}
    loc_meta_summary = loc_meta.get("metadata_summary", "No Attachment Metadata")
    loc_meta_status = "warning" if loc_meta.get("gps_found") else "info"

    return [
        {"category": "Metadata", "parameter": "Unique Analysis ID", "value": meta["analysis_id"], "status": "info"},
        {"category": "Metadata", "parameter": "Report Verification ID", "value": meta["report_verification_id"], "status": "info"},
        {"category": "Metadata", "parameter": "Analysis Timestamp", "value": meta["timestamp"], "status": "info"},
        {"category": "Metadata", "parameter": "Scan Mode", "value": header["input_mode"], "status": "info"},

        {"category": "Risk Assessment", "parameter": "Overall Verdict", "value": risk["overall_verdict"], "status": "safe" if is_low_risk else ("unsafe" if is_high_risk else "warning")},
        {"category": "Risk Assessment", "parameter": "Risk Score & Classification", "value": f"{risk['risk_score']}/100 ({risk['risk_level']})", "status": "safe" if is_low_risk else ("unsafe" if is_high_risk else "warning")},
        {"category": "Risk Assessment", "parameter": "Threat Category", "value": risk["threat_category"], "status": "safe" if is_low_risk else ("unsafe" if is_high_risk else "warning")},
        {"category": "Risk Assessment", "parameter": "Threat Confidence Score", "value": risk["threat_confidence_score"], "status": "safe" if is_low_risk else "info"},
        {"category": "Risk Assessment", "parameter": "Recommended Security Action", "value": risk["recommended_security_action"], "status": "safe" if is_low_risk else ("unsafe" if is_high_risk else "warning")},

        {"category": "Header & Identity", "parameter": "Sender Name & Company", "value": f"{sender_name_final} ({sender_company_final})", "status": "unsafe" if domain_bad else ("safe" if domain_ok else "warning")},
        {"category": "Header & Identity", "parameter": "Sender Address Verification", "value": f"{header['sender_email']} [{header['sender_address_verification']}]", "status": "unsafe" if domain_bad else ("safe" if domain_ok else "warning")},
        {"category": "Header & Identity", "parameter": "Recipient Address", "value": header["recipient_address"], "status": "info"},
        {"category": "Header & Identity", "parameter": "Reply-To Mismatch", "value": "Yes (Suspicious)" if header["reply_to_mismatch"] else "No", "status": "unsafe" if header["reply_to_mismatch"] else "safe"},
        {"category": "Header & Identity", "parameter": "Return-Path Analysis", "value": header["return_path"], "status": "info"},
        {"category": "Header & Identity", "parameter": "Originating IP & Routing Hops", "value": f"{header['originating_ip']} ({header['received_hops_count']} hops)", "status": "info" if header["received_hops_count"] == 0 else "safe"},
        {"category": "Header & Identity", "parameter": "IP Geolocation & ISP Trace", "value": header["ip_geolocation"]["location_summary"], "status": "info"},
        {"category": "Header & Identity", "parameter": "Sender Timezone & Region Hint", "value": header.get("sender_timezone_region", "Not Available"), "status": "info"},
        {"category": "Header & Identity", "parameter": "Law Enforcement Trace Token (Sec 94 BNSS)", "value": header.get("law_enforcement_trace_token", "Not Available"), "status": "info"},
        {"category": "Header & Identity", "parameter": "Message-ID Validation", "value": f"{header['message_id']} (Valid: {header['message_id_valid']})", "status": "safe" if header["message_id_valid"] else "warning"},
        {"category": "Header & Identity", "parameter": "Domain Registration (Live RDAP)", "value": f"Registered: {header.get('domain_registered_live')} | Registrar: {header['whois_registrar']}", "status": "unsafe" if header.get("domain_registered_live") is False else "safe"},
        {"category": "Header & Identity", "parameter": "Header Inconsistencies", "value": "; ".join(header["header_inconsistencies"]) or "None", "status": "unsafe" if header["header_inconsistencies"] else "safe"},

        {"category": "Authentication & DNS", "parameter": "SPF / DKIM / DMARC Status", "value": f"SPF: {header['spf_status']} | DKIM: {header['dkim_status']} | DMARC: {header['dmarc_status']}", "status": "safe" if spf_dkim_ok else ("unsafe" if spf_dkim_bad else "warning")},
        {"category": "Authentication & DNS", "parameter": "DNS & MX Record Verification", "value": f"DNS: {header['dns_record_valid']} | MX: {header['mx_record_valid']}", "status": "safe" if dns_mx_ok else ("unsafe" if dns_mx_bad else "warning")},
        {"category": "Authentication & DNS", "parameter": "Domain Age", "value": f"{header['domain_age_days']} days", "status": "unsafe" if isinstance(header["domain_age_days"], int) and header["domain_age_days"] < 30 else "safe"},
        {"category": "Authentication & DNS", "parameter": "TLS Encryption", "value": header["tls_encryption"], "status": "safe" if "TLS" in header["tls_encryption"] else "info"},

        {"category": "Content & Spam", "parameter": "Phishing & Urgent Keywords", "value": f"Phishing: {content['phishing_keywords']} | Urgent: {content['urgent_phrases']}", "status": "unsafe" if (content["phishing_keywords"] or content["urgent_phrases"]) else "safe"},
        {"category": "Content & Spam", "parameter": "Credential / OTP / Financial Fraud", "value": f"Password Req: {content['password_request_detected']} | OTP Req: {content['otp_request_detected']} | Financial: {content['financial_fraud_detected']}", "status": "unsafe" if cred_bad else "safe"},
        {"category": "Content & Spam", "parameter": "Fake Login & Suspension Threat", "value": f"Fake Login HTML: {content['fake_login_page_detected']} | Suspension Threat: {content['account_suspension_threats']}", "status": "unsafe" if login_bad else "safe"},
        {"category": "Content & Spam", "parameter": "Spam / Bulk / Promotional Analysis", "value": f"Spam Score: {content['spam_pattern_score']}/100 | Bulk: {content['bulk_email_detected']} | Promo: {content['promotional_email_detected']}", "status": "warning" if content["spam_pattern_score"] >= 30 else "safe"},

        {"category": "URL & Threat Intel", "parameter": "Extracted URLs & IOCs", "value": f"Total URLs: {urls['total_urls']} | Malicious: {urls['malicious_urls_count']} | Domains: {', '.join(urls['iocs']['domains']) or 'None'}", "status": "unsafe" if urls_bad else "safe"},
        {"category": "Attachments & Sandbox", "parameter": "Attachment Forensic Status", "value": str(attach["attachments"]) if attach["has_attachment"] else "No Attachments", "status": "unsafe" if (attach["has_attachment"] and attach["attachments"][0]["attachment_risk"] in ["Critical", "High"]) else "safe"},
        {"category": "Attachments & Sandbox", "parameter": "Attachment GPS / EXIF Metadata", "value": loc_meta_summary, "status": loc_meta_status},

        {"category": "Explainable AI (XAI)", "parameter": "Live Domain & Official Check", "value": ai.get("domain_verification_warning") or f"Verified Official Domain: {ai.get('official_real_domain') or header['sender_domain']}", "status": "unsafe" if (ai.get("domain_verification_warning") or domain_bad) else ("safe" if domain_ok else "warning")},
        {"category": "Explainable AI (XAI)", "parameter": "Language & AI Explanation", "value": f"[{ai['language_detected']}] {ai['ai_explanation']}", "status": "safe" if is_low_risk else ("unsafe" if is_high_risk else "warning")},
        {"category": "Explainable AI (XAI)", "parameter": "Suspicious Sentences", "value": " | ".join(ai["suspicious_sentences"]) or "None", "status": "unsafe" if ai["suspicious_sentences"] else "safe"}
    ]

@router.post("/analyze")
async def analyze_email_endpoint(
    email_content: Optional[str] = Form(""),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    raw_input = email_content or ""
    filename, file_bytes = None, None

    if file:
        file_bytes = await file.read()
        if len(file_bytes) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File exceeds 10MB limit")
        filename = file.filename
        if filename.lower().endswith((".eml", ".txt", ".msg")):
            raw_input += "\n" + file_bytes.decode("utf-8", errors="ignore")

    if not raw_input.strip() and not file_bytes:
        raise HTTPException(status_code=400, detail="Provide email content or upload an email file")

    header_res = analyze_headers_and_dns(raw_input)
    content_res = analyze_content_and_spam(raw_input)
    url_res = analyze_urls_and_iocs(raw_input, header_res["originating_ip"])

    # Identify primary URL for optional on-demand screenshot button
    primary_url = None
    if url_res.get("extracted_urls"):
        first_item = url_res["extracted_urls"][0]
        primary_url = first_item["url"] if isinstance(first_item, dict) else str(first_item)
    elif raw_input.strip().startswith(("http://", "https://", "www.")):
        primary_url = raw_input.strip().split()[0]

    attach_res = analyze_attachment(filename, file_bytes)
    ai_res = run_ai_xai_analysis(raw_input, header_res, content_res, url_res)
    risk_res = calculate_weighted_risk(header_res, content_res, url_res, attach_res, ai_res)

    sender_name_final = ai_res.get("extracted_sender_name") or header_res["sender_name"]
    sender_company_final = ai_res.get("extracted_company_name") or header_res["sender_company"]

    record = EmailAnalysis(
        risk_score=risk_res["risk_score"],
        risk_level=risk_res["risk_level"],
        verdict=risk_res["overall_verdict"],
        sender_name=sender_name_final,
        sender_company=sender_company_final,
        sender_email=header_res["sender_email"],
        subject=content_res["subject"],
        threat_category=risk_res["threat_category"],
        raw_input_encrypted=encrypt_data(raw_input),
        full_forensic_report={}
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    meta = {
        "analysis_id": record.analysis_id,
        "report_verification_id": record.report_verification_id,
        "timestamp": record.timestamp.isoformat()
    }

    table_rows = build_forensic_table(
        header_res, content_res, url_res, attach_res, ai_res, risk_res, meta,
        sender_name_final, sender_company_final
    )

    full_report = {
        "metadata": meta,
        "risk_assessment": risk_res,
        "header_analysis": header_res,
        "content_spam_analysis": content_res,
        "url_analysis": url_res,
        "attachment_analysis": attach_res,
        "ai_xai_analysis": ai_res,
        "detailed_table_rows": table_rows
    }
    record.full_forensic_report = full_report
    db.commit()

    domain_warning = ai_res.get("domain_verification_warning") or (
        header_res["header_inconsistencies"][0] if header_res.get("header_inconsistencies") else None
    )

    response_payload = {
        "summary": {
            "analysis_id": record.analysis_id,
            "risk_score": record.risk_score,
            "risk_level": record.risk_level,
            "sender_name": record.sender_name,
            "sender_company": record.sender_company,
            "domain_warning": domain_warning,
            "geolocation": header_res["ip_geolocation"],
            "detected_url": primary_url
        },
        "original_input": raw_input,
        "detailed_table_rows": table_rows,
        "full_forensic_report": full_report
    }

    trigger_security_alerts_and_siem(db, {
        **response_payload["summary"],
        "verdict": record.verdict,
        "sender_email": record.sender_email
    })
    log_audit(db, "officer@tn.gov.in", "EMAIL_ANALYZED", f"Analyzed {record.analysis_id} (Score: {record.risk_score})")

    return response_payload

@router.get("/history")
def get_analysis_history(
    search: Optional[str] = None,
    risk_level: Optional[str] = None,
    verdict: Optional[str] = None,
    date_from: Optional[str] = None,
    sort_by: str = Query("timestamp", pattern="^(timestamp|risk_score)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db)
):
    q = db.query(EmailAnalysis)
    if search:
        q = q.filter(
            EmailAnalysis.sender_email.contains(search)
            | EmailAnalysis.sender_company.contains(search)
            | EmailAnalysis.analysis_id.contains(search)
        )
    if risk_level:
        q = q.filter(EmailAnalysis.risk_level == risk_level)
    if verdict:
        q = q.filter(EmailAnalysis.verdict.contains(verdict))
    if date_from:
        q = q.filter(EmailAnalysis.timestamp >= date_from)

    col = getattr(EmailAnalysis, sort_by)
    q = q.order_by(col.desc() if order == "desc" else col.asc())
    return q.all()

@router.post("/history/{analysis_id}/reanalyze")
async def reanalyze_record(analysis_id: str, db: Session = Depends(get_db)):
    old = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not old:
        raise HTTPException(status_code=404, detail="Record not found")
    raw_text = decrypt_data(old.raw_input_encrypted)
    return await analyze_email_endpoint(email_content=raw_text, file=None, db=db)

@router.patch("/history/{analysis_id}/save")
def save_important_analysis(analysis_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    rec.is_saved = not rec.is_saved
    db.commit()
    return {"analysis_id": analysis_id, "is_saved": rec.is_saved}

@router.patch("/history/{analysis_id}/quarantine")
def quarantine_email(analysis_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    rec.quarantined = True
    db.commit()
    return {"analysis_id": analysis_id, "quarantined": True, "message": "Email moved to SOC Quarantine"}

@router.delete("/history/{analysis_id}")
def delete_analysis_record(analysis_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    db.delete(rec)
    db.commit()
    return {"message": f"Record {analysis_id} permanently deleted"}