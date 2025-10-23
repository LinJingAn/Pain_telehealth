"""
Pain Telehealth - Chat Routes (Clean Architecture)

Main conversation endpoint using orchestrator
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import (
    get_db,
    get_conversation_state,
    update_conversation_state,
    save_message
)
from app.services.conversation_orchestrator import orchestrate_conversation


router = APIRouter(prefix="/chat", tags=["chat"])


# ============================================================================
# Request/Response Models
# ============================================================================

class ChatRequest(BaseModel):
    """Chat message request"""
    session_id: int
    message: str
    language: str = "pt"  # Default Portuguese


class ChatResponse(BaseModel):
    """Chat message response"""
    response: str
    session_id: int
    action: Optional[str] = None  # "open_pain_profile", "show_acute_tips", "emergency", etc.


# ============================================================================
# Main Chat Endpoint
# ============================================================================

@router.post("/message", response_model=ChatResponse)
def send_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Main chat endpoint - orchestrates conversation flow.
    
    Flow:
    1. Load conversation state
    2. Save user message
    3. Orchestrate response (modules + safety + RAG)
    4. Save bot response
    5. Update conversation state
    6. Return response + action
    
    Args:
        request: Chat request with session_id and message
        db: Database session
        
    Returns:
        Bot response with optional action
    """
    try:
        session_id = request.session_id
        user_message = request.message.strip()
        language = request.language
        
        if not user_message:
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # ===== STEP 1: Load conversation state =====
        conversation_state = get_conversation_state(db, session_id)
        
        # Increment message count
        conversation_state["message_count"] = conversation_state.get("message_count", 0) + 1
        
        # ===== STEP 2: Save user message =====
        save_message(
            db,
            session_id=session_id,
            role="user",
            content=user_message
        )
        
        # ===== STEP 3: Orchestrate conversation =====
        bot_response, updated_state, action = orchestrate_conversation(
            user_message,
            conversation_state,
            language
        )
        
        # ===== STEP 4: Save bot response =====
        save_message(
            db,
            session_id=session_id,
            role="assistant",
            content=bot_response,
            metadata={"action": action} if action else None
        )
        
        # ===== STEP 5: Update conversation state =====
        update_conversation_state(db, session_id, updated_state)
        
        # ===== STEP 6: Return response =====
        return ChatResponse(
            response=bot_response,
            session_id=session_id,
            action=action
        )
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


# ============================================================================
# Additional Endpoints
# ============================================================================

@router.get("/session/{session_id}/state")
def get_session_state(
    session_id: int,
    db: Session = Depends(get_db)
):
    """
    Get current conversation state for debugging/monitoring.
    
    Args:
        session_id: Session ID
        db: Database session
        
    Returns:
        Current conversation state
    """
    try:
        state = get_conversation_state(db, session_id)
        return {"session_id": session_id, "state": state}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting state: {str(e)}")


@router.post("/session/{session_id}/reset")
def reset_session(
    session_id: int,
    db: Session = Depends(get_db)
):
    """
    Reset conversation state for a session.
    Useful for starting over.
    
    Args:
        session_id: Session ID
        db: Database session
        
    Returns:
        Success message
    """
    try:
        from app.services.conversation_orchestrator import initialize_conversation_state
        
        new_state = initialize_conversation_state()
        update_conversation_state(db, session_id, new_state)
        
        return {"message": "Session reset successfully", "session_id": session_id}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error resetting session: {str(e)}")


# ============================================================================
# Health Check
# ============================================================================

@router.get("/health")
def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy", "service": "Pain Telehealth Chat"}

