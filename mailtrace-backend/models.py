import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey
from database import Base

class Organization(Base):
    __tablename__ = "organizations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, unique=True, nullable=False)
    domain = Column(String)
    retention_days = Column(Integer, default=365)
    created_at = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="analyst")  # admin, senior_analyst, analyst
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class EmailAnalysis(Base):
    __tablename__ = "email_analyses"
    analysis_id = Column(String, primary_key=True, default=lambda: f"MT-{uuid.uuid4().hex[:10].upper()}")
    report_verification_id = Column(String, unique=True, default=lambda: f"VER-{uuid.uuid4().hex[:12].upper()}")
    org_id = Column(String, nullable=True)
    analyst_email = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # Summary View Fields (Frontend Default Display)
    risk_score = Column(Integer, index=True)          # 0 - 100
    risk_level = Column(String, index=True)           # Low, Medium, High, Critical
    verdict = Column(String, index=True)              # Safe, Spam, Suspicious, Phishing, Malware
    sender_name = Column(String)
    sender_company = Column(String)
    sender_email = Column(String, index=True)
    subject = Column(String)
    threat_category = Column(String)

    # Full Detailed Forensics (Original Input Table View)
    raw_input_encrypted = Column(Text)
    full_forensic_report = Column(JSON)               # Contains all 100+ forensic checks
    is_saved = Column(Boolean, default=False)
    quarantined = Column(Boolean, default=False)

class InvestigationCase(Base):
    __tablename__ = "investigation_cases"
    case_id = Column(String, primary_key=True, default=lambda: f"CASE-{uuid.uuid4().hex[:8].upper()}")
    analysis_id = Column(String, ForeignKey("email_analyses.analysis_id"))
    title = Column(String, nullable=False)
    status = Column(String, default="Open")           # Open, In Progress, Escalated, Closed
    assigned_to = Column(String, nullable=True)
    notes = Column(JSON, default=list)                # Analyst collaboration notes
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    user_email = Column(String)
    action = Column(String)
    details = Column(Text)
    ip_address = Column(String)

class NotificationAlert(Base):
    __tablename__ = "notifications"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime, default=datetime.utcnow)
    severity = Column(String)  # INFO, WARNING, HIGH, CRITICAL
    category = Column(String)  # PHISHING, MALWARE, CASE_ASSIGNED, API_ERROR, SYSTEM_ERROR
    message = Column(Text)
    is_read = Column(Boolean, default=False)

class SystemConfig(Base):
    __tablename__ = "system_configs"
    key = Column(String, primary_key=True)
    value = Column(String)