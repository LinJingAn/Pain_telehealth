
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from typing import List, Dict, Any, Optional

from app.core.database import (
    create_user,
    authenticate_user,
    get_user_by_email,
    get_or_create_user_by_email,
    get_or_create_session,
    get_conversation_history,
    delete_session,
    get_user_by_id
)


router = APIRouter(prefix="/auth", tags=["authentication"])

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class EmailRequest(BaseModel):
    email: EmailStr


class SessionStartResponse(BaseModel):
    user_id: str
    session_id: int
    email: str
    message: str


class UserResponse(BaseModel):
    user_id: str
    email: str
    full_name: Optional[str]
    created_at: str


class HistoryResponse(BaseModel):
    session_id: Optional[int]
    messages: List[Dict[str, Any]]


@router.post("/register", response_model=UserResponse)
def register_user(request: RegisterRequest):
    try:
        if len(request.password) < 6:
            raise HTTPException(
                status_code=400,
                detail="Password must be at least 6 characters long"
            )
        
        user = create_user(
            email=request.email,
            password=request.password,
            full_name=request.full_name
        )
        
        return UserResponse(
            user_id=str(user['user_id']),
            email=user['email'],
            full_name=user.get('full_name'),
            created_at=user['created_at'].isoformat()
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@router.post("/login", response_model=SessionStartResponse)
def login_user(request: LoginRequest):
    try:
        user = authenticate_user(request.email, request.password)
        
        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        
        session_id = get_or_create_session(str(user['user_id']))
        
        return SessionStartResponse(
            user_id=str(user['user_id']),
            session_id=session_id,
            email=user['email'],
            message="Login successful"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")


@router.post("/session", response_model=SessionStartResponse)
def start_session(request: EmailRequest):
    try:
        email = request.email.strip()
        
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        
        user_id = get_or_create_user_by_email(email, default_password="changeme123")
        
        session_id = get_or_create_session(user_id)
        
        return SessionStartResponse(
            user_id=user_id,
            session_id=session_id,
            email=email,
            message="Session started successfully"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start session: {str(e)}")


@router.get("/history/{session_id}", response_model=HistoryResponse)
def get_history(session_id: int):
    try:
        messages = get_conversation_history(session_id, limit=50)
        
        return HistoryResponse(
            session_id=session_id,
            messages=messages
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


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
        raise HTTPException(status_code=500, detail=f"Failed to delete session: {str(e)}")


@router.get("/user/{user_id}", response_model=UserResponse)
def get_user_info(user_id: str):
    try:
        user = get_user_by_id(user_id)
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return UserResponse(
            user_id=str(user['user_id']),
            email=user['email'],
            full_name=user.get('full_name'),
            created_at=user['created_at'].isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get user: {str(e)}")


@router.get("/health")
def auth_health_check():
    from app.core.database import check_database_connection
    
    db_ok = check_database_connection()
    
    return {
        "status": "healthy" if db_ok else "unhealthy",
        "database": "PostgreSQL",
        "auth_method": "email/password"
    }

