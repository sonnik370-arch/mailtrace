import os
import re
import html
import secrets
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from cryptography.fernet import Fernet
from fastapi import Request, HTTPException, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import User, AuditLog

SECRET_KEY = os.getenv("SECRET_KEY", "TN_CYBER_FORENSICS_SUPER_SECRET_KEY_2026")
ALGORITHM = "HS256"
SESSION_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Data Encryption at Rest
_fernet_key = os.getenv("ENCRYPTION_KEY")
if not _fernet_key or len(_fernet_key) != 44:
    _fernet_key = Fernet.generate_key().decode()
cipher_suite = Fernet(_fernet_key.encode())

def encrypt_data(plain_text: str) -> str:
    return cipher_suite.encrypt(plain_text.encode()).decode()

def decrypt_data(cipher_text: str) -> str:
    return cipher_suite.decrypt(cipher_text.encode()).decode()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_session_token(email: str, role: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=SESSION_EXPIRE_MINUTES)
    payload = {"sub": email, "role": role, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)

def sanitize_input(text: str) -> str:
    # XSS & Injection safe cleaning while preserving raw analysis copy separately
    return html.escape(text.strip()) if text else ""

def log_audit(db: Session, user_email: str, action: str, details: str, ip: str = "127.0.0.1"):
    entry = AuditLog(user_email=user_email, action=action, details=details, ip_address=ip)
    db.add(entry)
    db.commit()

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated or session expired")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        user = db.query(User).filter(User.email == email, User.is_active == True).first()
        if not user:
            raise HTTPException(status_code=401, detail="User inactive or not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")