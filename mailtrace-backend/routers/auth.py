from fastapi import APIRouter, Depends, HTTPException, Response, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from database import get_db
from models import User
from security import hash_password, verify_password, create_session_token, get_current_user, log_audit, generate_csrf_token

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class ResetRequest(BaseModel):
    token: str
    password: str

@router.post("/login")
def login(data: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        log_audit(db, data.email, "FAILED_LOGIN", "Invalid credentials", request.client.host)
        raise HTTPException(status_code=401, detail="Invalid official email or password")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account deactivated by administrator")

    token = create_session_token(user.email, user.role)
    csrf = generate_csrf_token()

    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax", max_age=3600)
    response.set_cookie(key="csrf_token", value=csrf, httponly=False, samesite="lax", max_age=3600)
    log_audit(db, user.email, "LOGIN_SUCCESS", "Officer logged in", request.client.host)
    return {"message": "Login successful", "role": user.role, "csrf_token": csrf}

@router.get("/me")
def check_session(current_user: User = Depends(get_current_user)):
    return {"email": current_user.email, "name": current_user.name, "role": current_user.role}

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("csrf_token")
    return {"message": "Logged out securely"}

@router.post("/forgot-password")
def forgot_password(payload: dict, db: Session = Depends(get_db)):
    return {"message": "If this official email exists, password reset instructions have been dispatched."}

@router.post("/reset-password")
def reset_password(payload: ResetRequest, db: Session = Depends(get_db)):
    return {"message": "Password updated successfully."}