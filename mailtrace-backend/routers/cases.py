from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
from models import InvestigationCase, NotificationAlert

router = APIRouter(prefix="/api/cases", tags=["Incident Investigation Cases"])

class CaseCreate(BaseModel):
    analysis_id: str
    title: str
    assigned_to: str = "Unassigned"

class NoteAdd(BaseModel):
    author: str
    note: str

@router.post("/")
def create_case(payload: CaseCreate, db: Session = Depends(get_db)):
    case = InvestigationCase(analysis_id=payload.analysis_id, title=payload.title, assigned_to=payload.assigned_to)
    db.add(case)
    db.add(NotificationAlert(severity="INFO", category="CASE_ASSIGNED", message=f"Case {case.case_id} assigned to {payload.assigned_to}"))
    db.commit()
    db.refresh(case)
    return case

@router.get("/")
def list_cases(db: Session = Depends(get_db)):
    return db.query(InvestigationCase).all()

@router.post("/{case_id}/notes")
def add_analyst_note(case_id: str, payload: NoteAdd, db: Session = Depends(get_db)):
    case = db.query(InvestigationCase).filter(InvestigationCase.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    updated_notes = list(case.notes or [])
    updated_notes.append({"author": payload.author, "note": payload.note, "timestamp": datetime.utcnow().isoformat()})
    case.notes = updated_notes
    db.commit()
    return case

@router.patch("/{case_id}/status")
def update_case_status(case_id: str, status: str, assigned_to: str = None, db: Session = Depends(get_db)):
    case = db.query(InvestigationCase).filter(InvestigationCase.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.status = status
    if assigned_to:
        case.assigned_to = assigned_to
    db.commit()
    return case