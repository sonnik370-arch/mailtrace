from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from database import get_db, backup_database, restore_database
from models import User, EmailAnalysis, AuditLog, NotificationAlert, SystemConfig, Organization
from security import hash_password

router = APIRouter(prefix="/api/admin", tags=["Admin & SOC Governance"])

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "analyst"
    org_id: str = None

@router.post("/users")
def create_analyst(payload: UserCreate, db: Session = Depends(get_db)):
    user = User(name=payload.name, email=payload.email, hashed_password=hash_password(payload.password), role=payload.role, org_id=payload.org_id)
    db.add(user)
    db.commit()
    return {"message": "User created", "email": user.email, "role": user.role}

@router.patch("/users/{user_id}/toggle")
def toggle_user_status(user_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}

@router.get("/stats")
def get_system_statistics(db: Session = Depends(get_db)):
    total = db.query(EmailAnalysis).count()
    critical = db.query(EmailAnalysis).filter(EmailAnalysis.risk_level == "Critical").count()
    high = db.query(EmailAnalysis).filter(EmailAnalysis.risk_level == "High").count()
    return {
        "total_emails_scanned": total,
        "critical_threats": critical,
        "high_risk_threats": high,
        "active_analysts": db.query(User).filter(User.is_active == True).count()
    }

@router.get("/audit-logs")
def view_audit_logs(db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(200).all()

@router.get("/notifications")
def get_notifications(db: Session = Depends(get_db)):
    return db.query(NotificationAlert).order_by(NotificationAlert.timestamp.desc()).limit(50).all()

@router.post("/config")
def set_system_config(key: str, value: str, db: Session = Depends(get_db)):
    cfg = db.query(SystemConfig).filter(SystemConfig.key == key).first()
    if cfg:
        cfg.value = value
    else:
        db.add(SystemConfig(key=key, value=value))
    db.commit()
    return {"key": key, "status": "Updated"}

@router.post("/backup")
def run_db_backup():
    path = backup_database()
    return {"message": "Database backup created", "path": path}

@router.post("/restore")
def run_db_restore(backup_path: str):
    restore_database(backup_path)
    return {"message": "Database restored successfully"}

@router.delete("/retention-cleanup")
def enforce_data_retention(days: int = 365, db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(days=days)
    deleted = db.query(EmailAnalysis).filter(EmailAnalysis.timestamp < cutoff, EmailAnalysis.is_saved == False).delete()
    db.commit()
    return {"deleted_expired_records": deleted}

@router.post("/organizations")
def create_organization(name: str, domain: str, db: Session = Depends(get_db)):
    org = Organization(name=name, domain=domain)
    db.add(org)
    db.commit()
    return org