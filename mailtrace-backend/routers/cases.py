import sqlite3
import random
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/cases", tags=["Citizen Cases"])

DB_PATH = "mailtrace_cases.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS citizen_cases (
            id TEXT PRIMARY KEY,
            reporterName TEXT NOT NULL,
            reporterEmail TEXT NOT NULL,
            phone TEXT NOT NULL,
            category TEXT NOT NULL,
            suspectDetail TEXT,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'Pending Review',
            submittedAt TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()


class CaseCreate(BaseModel):
    reporterName: str
    reporterEmail: str
    phone: str
    category: str
    suspectDetail: str = "Not provided"
    description: str


class CaseStatusUpdate(BaseModel):
    status: str


@router.get("")
def get_all_cases():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM citizen_cases ORDER BY submittedAt DESC")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


@router.post("")
def create_case(case: CaseCreate):
    case_id = f"TN-CYB-2026-{random.randint(100, 999)}"
    submitted_at = datetime.now().strftime("%d/%m/%Y, %I:%M:%S %p")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO citizen_cases
        (id, reporterName, reporterEmail, phone, category, suspectDetail, description, status, submittedAt)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            case_id,
            case.reporterName.strip(),
            case.reporterEmail.strip(),
            case.phone.strip(),
            case.category,
            case.suspectDetail.strip() or "Not provided",
            case.description.strip(),
            "Pending Review",
            submitted_at,
        ),
    )
    conn.commit()
    conn.close()

    return {
        "id": case_id,
        "reporterName": case.reporterName.strip(),
        "reporterEmail": case.reporterEmail.strip(),
        "phone": case.phone.strip(),
        "category": case.category,
        "suspectDetail": case.suspectDetail.strip() or "Not provided",
        "description": case.description.strip(),
        "status": "Pending Review",
        "submittedAt": submitted_at,
    }


@router.patch("/{case_id}/status")
def update_case_status(case_id: str, payload: CaseStatusUpdate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE citizen_cases SET status = ? WHERE id = ?",
        (payload.status, case_id),
    )
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Case not found")
    conn.commit()
    conn.close()
    return {"id": case_id, "status": payload.status}