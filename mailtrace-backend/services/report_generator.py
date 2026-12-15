import io
import csv
import json
import os
import requests
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session
from models import NotificationAlert

def generate_html_report(record: dict) -> str:
    rep = record["full_forensic_report"]
    return f"""
    <!DOCTYPE html>
    <html>
    <head><title>MailTrace Forensic Report - {record['analysis_id']}</title>
    <style>
      body {{ font-family: Arial, sans-serif; padding: 30px; color: #0f172a; }}
      .header {{ border-bottom: 2px solid #0f3d68; padding-bottom: 10px; }}
      .badge {{ padding: 6px 12px; background: #0f3d68; color: white; border-radius: 4px; }}
      table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
      th, td {{ border: 1px solid #cbd5e1; padding: 10px; text-align: left; }}
      th {{ background: #f1f5f9; }}
      @media print {{ .no-print {{ display: none; }} }}
    </style>
    </head>
    <body>
      <div class="header">
        <h1>Government of Tamil Nadu - Department of Cybersecurity</h1>
        <h3>MailTrace Forensic Investigation Report</h3>
        <p><b>Analysis ID:</b> {record['analysis_id']} | <b>Verification ID:</b> {record['report_verification_id']} | <b>Timestamp:</b> {record['timestamp']}</p>
      </div>
      <h2>Executive Summary</h2>
      <p><b>Risk Score:</b> {record['risk_score']}/100 (<span class="badge">{record['risk_level']}</span>)</p>
      <p><b>Verdict:</b> {record['verdict']} | <b>Sender:</b> {record['sender_name']} ({record['sender_company']})</p>
      <p><b>Recommended Action:</b> {rep['risk_assessment']['recommended_security_action']}</p>
      <h2>Forensic Evidence Table</h2>
      <table>
        <tr><th>Parameter</th><th>Forensic Finding</th></tr>
        <tr><td>Sender Email</td><td>{rep['header_analysis']['sender_email']}</td></tr>
        <tr><td>Originating IP</td><td>{rep['header_analysis']['originating_ip']}</td></tr>
        <tr><td>SPF / DKIM / DMARC</td><td>{rep['header_analysis']['spf_status']} / {rep['header_analysis']['dkim_status']} / {rep['header_analysis']['dmarc_status']}</td></tr>
        <tr><td>AI Explanation</td><td>{rep['ai_xai_analysis']['ai_explanation']}</td></tr>
        <tr><td>IOCs Extracted</td><td>{json.dumps(rep['url_analysis']['iocs'])}</td></tr>
      </table>
    </body>
    </html>
    """

def generate_pdf_report(record: dict) -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, 800, "GOVERNMENT OF TAMIL NADU - DEPARTMENT OF CYBERSECURITY")
    c.setFont("Helvetica", 10)
    c.drawString(40, 780, f"Analysis ID: {record['analysis_id']}   |   Verification ID: {record['report_verification_id']}")
    c.drawString(40, 760, f"Timestamp: {record['timestamp']}")
    c.line(40, 750, 550, 750)

    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, 725, f"Risk Score: {record['risk_score']}/100 ({record['risk_level']}) - Verdict: {record['verdict']}")
    c.setFont("Helvetica", 10)
    c.drawString(40, 705, f"Sender Name: {record['sender_name']}   |   Company: {record['sender_company']}")

    rep = record["full_forensic_report"]
    y = 675
    lines = [
        f"Sender Address: {rep['header_analysis']['sender_email']}",
        f"Originating IP: {rep['header_analysis']['originating_ip']}",
        f"SPF: {rep['header_analysis']['spf_status']} | DKIM: {rep['header_analysis']['dkim_status']} | DMARC: {rep['header_analysis']['dmarc_status']}",
        f"Threat Category: {record['threat_category']}",
        f"AI Summary: {rep['ai_xai_analysis']['ai_explanation'][:95]}",
        f"Action: {rep['risk_assessment']['recommended_security_action'][:95]}"
    ]
    for line in lines:
        c.drawString(40, y, line)
        y -= 22

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()

def generate_csv_export(records: list) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Analysis ID", "Timestamp", "Risk Score", "Risk Level", "Verdict", "Sender Name", "Company", "Sender Email", "Verification ID"])
    for r in records:
        writer.writerow([r["analysis_id"], r["timestamp"], r["risk_score"], r["risk_level"], r["verdict"], r["sender_name"], r["sender_company"], r["sender_email"], r["report_verification_id"]])
    return output.getvalue()

def trigger_security_alerts_and_siem(db: Session, analysis_record: dict):
    score = analysis_record["risk_score"]
    if score >= 55:
        severity = "CRITICAL" if score >= 80 else "HIGH"
        msg = f"[{severity} ALERT] {analysis_record['verdict']} detected from {analysis_record['sender_email']} (Score: {score}/100, ID: {analysis_record['analysis_id']})"
        db.add(NotificationAlert(severity=severity, category="THREAT_ALERT", message=msg))
        db.commit()

        # Forward to SIEM / SOAR Webhooks if configured
        for hook_env in ["SIEM_WEBHOOK_URL", "SOAR_WEBHOOK_URL"]:
            hook_url = os.getenv(hook_env)
            if hook_url and "soc.local" not in hook_url:
                try:
                    requests.post(hook_url, json=analysis_record, timeout=3)
                except Exception:
                    pass