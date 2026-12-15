import imaplib
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from routers.analyze import analyze_email_endpoint

router = APIRouter(prefix="/api/integrations", tags=["Enterprise Integrations"])

@router.post("/imap/scan")
async def scan_imap_mailbox(host: str, username: str, password: str, db: Session = Depends(get_db)):
    mail = imaplib.IMAP4_SSL(host)
    mail.login(username, password)
    mail.select("inbox")
    _, data = mail.search(None, "UNSEEN")
    scanned = []
    for num in data[0].split()[:5]:
        _, msg_data = mail.fetch(num, "(RFC822)")
        raw_email = msg_data[0][1].decode("utf-8", errors="ignore")
        res = await analyze_email_endpoint(email_content=raw_email, file=None, db=db)
        scanned.append(res["summary"])
    mail.logout()
    return {"source": "IMAP", "scanned_count": len(scanned), "results": scanned}

@router.post("/webhook/ingest")
async def ingest_m365_gmail_webhook(payload: dict, db: Session = Depends(get_db)):
    """Ingests forwarded raw emails from Microsoft 365 Graph API, Gmail Pub/Sub, or SOAR playbooks"""
    raw_email = payload.get("raw_email", "")
    result = await analyze_email_endpoint(email_content=raw_email, file=None, db=db)
    return {"ingested": True, "source": payload.get("provider", "Webhook"), "analysis": result["summary"]}