from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
import secrets

from app.core.database import (
    create_otp_code,
    verify_otp_code,
    create_user_with_email,
    get_user_by_email_simple,
    get_or_create_session,
    get_conversation_history,
    delete_session,
    get_user_by_id
)
from app.services.email_service import send_otp_email, send_welcome_email
from app.core.config import settings


router = APIRouter(prefix="/auth", tags=["authentication"])


class SendOTPRequest(BaseModel):
    email: EmailStr
    language: Optional[str] = "pt"


class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp_code: str


class OTPResponse(BaseModel):
    message: str
    email: str
    expires_in_minutes: int


class SessionStartResponse(BaseModel):
    user_id: str
    session_id: int
    email: str
    email_verified: bool
    message: str


class UserResponse(BaseModel):
    user_id: str
    email: str
    email_verified: bool
    created_at: str


class HistoryResponse(BaseModel):
    session_id: Optional[int]
    messages: List[Dict[str, Any]]


@router.post("/send-otp", response_model=OTPResponse)
def send_otp(request: SendOTPRequest):
    try:
        email = request.email.lower().strip()
        
        otp_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        
        create_otp_code(
            email=email,
            otp_code=otp_code,
            expiry_minutes=settings.otp_expiry_minutes
        )
        
        email_sent = send_otp_email(
            email=email,
            otp_code=otp_code,
            language=request.language
        )
        
        if not email_sent:
            raise HTTPException(
                status_code=500,
                detail="Failed to send OTP email. Please try again."
            )
        
        return OTPResponse(
            message="OTP code sent to your email",
            email=email,
            expires_in_minutes=settings.otp_expiry_minutes
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error sending OTP: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send OTP: {str(e)}"
        )


@router.post("/verify-otp", response_model=SessionStartResponse)
def verify_otp(request: VerifyOTPRequest):
    try:
        email = request.email.lower().strip()
        otp_code = request.otp_code.strip()
        
        success, error_message = verify_otp_code(email, otp_code)
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail=error_message or "Invalid OTP code"
            )
        
        user = create_user_with_email(email)
        
        session_id = get_or_create_session(str(user['user_id']))
        
        try:
            send_welcome_email(email, language="pt")
        except Exception as e:
            print(f"⚠️ Failed to send welcome email: {e}")
        
        return SessionStartResponse(
            user_id=str(user['user_id']),
            session_id=session_id,
            email=user['email'],
            email_verified=user['email_verified'],
            message="Email verified successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error verifying OTP: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to verify OTP: {str(e)}"
        )


@router.post("/resend-otp", response_model=OTPResponse)
def resend_otp(request: SendOTPRequest):
    return send_otp(request)


@router.post("/session", response_model=SessionStartResponse)
def start_session_with_email(request: SendOTPRequest):
    try:
        email = request.email.lower().strip()
        
        user = get_user_by_email_simple(email)
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found. Please verify your email first."
            )
        
        if not user.get('email_verified', False):
            raise HTTPException(
                status_code=403,
                detail="Email not verified. Please complete OTP verification."
            )
        
        session_id = get_or_create_session(str(user['user_id']))
        
        return SessionStartResponse(
            user_id=str(user['user_id']),
            session_id=session_id,
            email=user['email'],
            email_verified=user['email_verified'],
            message="Session started successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error starting session: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start session: {str(e)}"
        )


@router.get("/history/{session_id}", response_model=HistoryResponse)
def get_history(session_id: int):
    try:
        messages = get_conversation_history(session_id, limit=50)
        
        return HistoryResponse(
            session_id=session_id,
            messages=messages
        )
        
    except Exception as e:
        print(f"❌ Error getting history: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get history: {str(e)}"
        )


@router.delete("/session/{session_id}")
def delete_session_endpoint(session_id: int):
    try:
        success = delete_session(session_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {"message": "Session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error deleting session: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete session: {str(e)}"
        )


@router.get("/user/{user_id}", response_model=UserResponse)
def get_user_info(user_id: str):
    try:
        user = get_user_by_id(user_id)
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return UserResponse(
            user_id=str(user['user_id']),
            email=user['email'],
            email_verified=user.get('email_verified', False),
            created_at=user['created_at'].isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error getting user: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get user: {str(e)}"
        )


@router.get("/health")
def auth_health_check():
    from app.core.database import check_database_connection
    
    db_ok = check_database_connection()
    
    return {
        "status": "healthy" if db_ok else "unhealthy",
        "database": "PostgreSQL",
        "auth_method": "OTP (email verification)",
        "email_provider": "Resend"
    }
