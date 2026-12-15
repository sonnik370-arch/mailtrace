from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from database import get_db
from models import EmailAnalysis
from services.report_generator import generate_html_report, generate_pdf_report, generate_csv_export

router = APIRouter(prefix="/api/reports", tags=["Forensic Reports"])

@router.get("/{analysis_id}/json")
def export_json(analysis_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found")
    return rec.full_forensic_report

@router.get("/{analysis_id}/html")
def export_html(analysis_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found")
    html_str = generate_html_report({
        "analysis_id": rec.analysis_id,
        "report_verification_id": rec.report_verification_id,
        "timestamp": rec.timestamp.isoformat(),
        "risk_score": rec.risk_score,
        "risk_level": rec.risk_level,
        "verdict": rec.verdict,
        "sender_name": rec.sender_name,
        "sender_company": rec.sender_company,
        "full_forensic_report": rec.full_forensic_report
    })
    return Response(content=html_str, media_type="text/html")

@router.get("/{analysis_id}/pdf")
def export_pdf(analysis_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.analysis_id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found")
    pdf_bytes = generate_pdf_report({
        "analysis_id": rec.analysis_id,
        "report_verification_id": rec.report_verification_id,
        "timestamp": rec.timestamp.isoformat(),
        "risk_score": rec.risk_score,
        "risk_level": rec.risk_level,
        "verdict": rec.verdict,
        "sender_name": rec.sender_name,
        "sender_company": rec.sender_company,
        "threat_category": rec.threat_category,
        "full_forensic_report": rec.full_forensic_report
    })
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={analysis_id}.pdf"})

@router.get("/export/csv")
def export_all_csv(db: Session = Depends(get_db)):
    records = db.query(EmailAnalysis).all()
    data = [{
        "analysis_id": r.analysis_id, "timestamp": r.timestamp.isoformat(),
        "risk_score": r.risk_score, "risk_level": r.risk_level, "verdict": r.verdict,
        "sender_name": r.sender_name, "sender_company": r.sender_company,
        "sender_email": r.sender_email, "report_verification_id": r.report_verification_id
    } for r in records]
    csv_str = generate_csv_export(data)
    return Response(content=csv_str, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=mailtrace_export.csv"})

@router.get("/verify/{verification_id}")
def verify_report_authenticity(verification_id: str, db: Session = Depends(get_db)):
    rec = db.query(EmailAnalysis).filter(EmailAnalysis.report_verification_id == verification_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Invalid Report Verification ID")
    return {"verified": True, "analysis_id": rec.analysis_id, "timestamp": rec.timestamp, "verdict": rec.verdict}