"""
Pain Telehealth - Authentication Routes (Supabase Auth Integration)

Two authentication flows:
1. Email-only flow (HubSpot style) - Auto-creates user, no OTP required
2. OTP flow (secure) - Sends magic link/OTP to email for verification
"""
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional

from app.core.database import (
    get_db,
    get_or_create_session,
    get_conversation_history
)
from app.core.supabase_client import (
    get_or_create_user_by_email,
    sign_in_with_otp,
    verify_otp,
    get_user_from_token,
    sign_out
)


router = APIRouter(prefix="/auth", tags=["authentication"])


# ============================================================================
# Request/Response Models
# ============================================================================

class EmailRequest(BaseModel):
    """Request with email only"""
    email: str


class OTPRequest(BaseModel):
    """Request to verify OTP"""
    email: str
    token: str


class SessionStartResponse(BaseModel):
    """Response with session info"""
    user_id: str
    session_id: int
    message: str
    access_token: Optional[str] = None  # Only for OTP flow


class HistoryResponse(BaseModel):
    """Response with conversation history"""
    session_id: int | None
    messages: List[Dict[str, Any]]


class OTPResponse(BaseModel):
    """Response after sending OTP"""
    message: str
    email: str


class UserInfoResponse(BaseModel):
    """User information response"""
    user_id: str
    email: str
    created_at: str


# ============================================================================
# Email-Only Flow (HubSpot Style - No OTP)
# ============================================================================

@router.post("/session", response_model=SessionStartResponse)
def start_session(
    request: EmailRequest,
    db: Session = Depends(get_db)
):
    """
    Start or resume session with email only (HubSpot style).
    No OTP verification required - auto-creates user.
    
    Flow:
    1. Get or create user in Supabase Auth
    2. Get or create chat session in PostgreSQL
    3. Return session info
    
    Args:
        request: Email request
        db: Database session
        
    Returns:
        Session info with user_id and session_id
    """
    try:
        email = request.email.strip()
        
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        
        # Get or create user in Supabase Auth
        user_id = get_or_create_user_by_email(email)
        
        # Get or create chat session in PostgreSQL
        session_id = get_or_create_session(db, user_id)
        
        return SessionStartResponse(
            user_id=user_id,
            session_id=session_id,
            message="Session started successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error starting session: {e}")
        raise HTTPException(status_code=500, detail=f"Error starting session: {str(e)}")


@router.post("/history", response_model=HistoryResponse)
def get_history(
    request: EmailRequest,
    db: Session = Depends(get_db)
):
    """
    Get conversation history for email.
    
    Args:
        request: Email request
        db: Database session (Supabase client)
        
    Returns:
        Conversation history (session_id + messages)
    """
    try:
        email = request.email.strip()
        
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        
        # Get user from Supabase Auth
        from app.core.supabase_client import get_supabase_admin_client, get_supabase_client
        supabase_admin = get_supabase_admin_client()
        supabase = get_supabase_client()
        
        # Find user by email
        response = supabase_admin.auth.admin.list_users()
        user_id = None
        
        for user in response:
            if user.email == email.lower():
                user_id = user.id
                break
        
        if not user_id:
            # User doesn't exist yet
            return HistoryResponse(session_id=None, messages=[])
        
        # Get latest session from Supabase database
        session_result = supabase.table('chat_sessions') \
            .select('session_id') \
            .eq('user_id', user_id) \
            .order('created_at', desc=True) \
            .limit(1) \
            .execute()
        
        if not session_result.data or len(session_result.data) == 0:
            # No session yet
            return HistoryResponse(session_id=None, messages=[])
        
        session_id = session_result.data[0]['session_id']
        
        # Get conversation history
        messages = get_conversation_history(db, session_id, limit=20)
        
        return HistoryResponse(session_id=session_id, messages=messages)
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting history: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting history: {str(e)}")


# ============================================================================
# OTP Flow (Secure - With Email Verification)
# ============================================================================

@router.post("/otp/send", response_model=OTPResponse)
def send_otp(request: EmailRequest):
    """
    Send OTP (magic link) to email for secure authentication.
    
    Args:
        request: Email request
        
    Returns:
        Confirmation message
    """
    try:
        email = request.email.strip()
        
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        
        # Send OTP via Supabase
        sign_in_with_otp(email)
        
        return OTPResponse(
            message="OTP sent to email. Please check your inbox.",
            email=email
        )
    
    except Exception as e:
        print(f"Error sending OTP: {e}")
        raise HTTPException(status_code=500, detail=f"Error sending OTP: {str(e)}")


@router.post("/otp/verify", response_model=SessionStartResponse)
def verify_otp_and_start_session(
    request: OTPRequest,
    db: Session = Depends(get_db)
):
    """
    Verify OTP and start authenticated session.
    
    Args:
        request: OTP verification request
        db: Database session
        
    Returns:
        Session info with access token
    """
    try:
        email = request.email.strip()
        token = request.token.strip()
        
        if not email or not token:
            raise HTTPException(status_code=400, detail="Email and token are required")
        
        # Verify OTP with Supabase
        response = verify_otp(email, token)
        
        if not response or not response.user:
            raise HTTPException(status_code=401, detail="Invalid OTP")
        
        user_id = response.user.id
        access_token = response.session.access_token
        
        # Get or create chat session in PostgreSQL
        session_id = get_or_create_session(db, user_id)
        
        return SessionStartResponse(
            user_id=user_id,
            session_id=session_id,
            message="Authenticated successfully",
            access_token=access_token
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error verifying OTP: {e}")
        raise HTTPException(status_code=500, detail=f"Error verifying OTP: {str(e)}")


# ============================================================================
# Token-Based Authentication
# ============================================================================

@router.get("/me", response_model=UserInfoResponse)
def get_current_user(authorization: str = Header(None)):
    """
    Get current user info from access token.
    
    Args:
        authorization: Bearer token in header
        
    Returns:
        User information
    """
    try:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
        
        access_token = authorization.replace("Bearer ", "")
        
        # Get user from token
        user = get_user_from_token(access_token)
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        
        return UserInfoResponse(
            user_id=user.id,
            email=user.email,
            created_at=user.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting user: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting user: {str(e)}")


@router.post("/logout")
def logout(authorization: str = Header(None)):
    """
    Logout user (invalidate token).
    
    Args:
        authorization: Bearer token in header
        
    Returns:
        Success message
    """
    try:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
        
        access_token = authorization.replace("Bearer ", "")
        
        # Sign out
        sign_out(access_token)
        
        return {"message": "Logged out successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error logging out: {e}")
        raise HTTPException(status_code=500, detail=f"Error logging out: {str(e)}")


# ============================================================================
# Health Check
# ============================================================================

@router.get("/health")
def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy", "service": "Pain Telehealth Auth (Supabase)"}
