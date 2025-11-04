from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

from app.core.database import (
    get_or_create_session,
    save_message,
    get_conversation_state,
    update_conversation_state,
    get_conversation_history,
)
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
    initialize_conversation_state
)
from app.schemas import (
    QuickReply as SchemaQuickReply,
    ConversationStateEnum
)


router = APIRouter(prefix="/chat", tags=["chat"])


class QuickReply(BaseModel):
    id: str
    text: str


class ChatRequest(BaseModel):
    session_id: int
    message: str
    language: Optional[str] = "pt"


class ChatResponse(BaseModel):
    session_id: int
    user_message: str
    bot_response: str
    conversation_state: Dict[str, Any]
    quick_replies: Optional[List[QuickReply]] = None


@router.post("/message", response_model=ChatResponse)
def send_message(request: ChatRequest):
    try:
        save_message(
            session_id=request.session_id, role="user", content=request.message
        )

        conversation_state = get_conversation_state(request.session_id)
        if not conversation_state or "current_state" not in conversation_state:
            conversation_state = initialize_conversation_state()
        
        orchestrator = ConversationOrchestrator(request.language)
        result = orchestrator.process_message(
            request.message,
            conversation_state
        )
        
        quick_replies = None
        if result.get("quick_replies"):
            quick_replies = [
                QuickReply(
                    id=qr.get("id", f"reply_{i}"),
                    text=qr.get("text", "")
                )
                for i, qr in enumerate(result["quick_replies"])
            ]
        
        save_message(
            session_id=request.session_id, 
            role="assistant", 
            content=result["response"]
        )

        updated_state = {
            "current_state": result.get("state"),
            "progress": result.get("progress", {}),
            "pain_profile": result.get("pain_profile"),
            "safety_alert": result.get("safety_alert"),
            "assessment_complete": result.get("assessment_complete", False)
        }
        update_conversation_state(request.session_id, updated_state)

        return ChatResponse(
            session_id=request.session_id,
            user_message=request.message,
            bot_response=result["response"],
            conversation_state=updated_state,
            quick_replies=quick_replies,
        )

    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        raise HTTPException(
            status_code=500, detail=f"Failed to process message: {str(e)}"
        )


@router.get("/history/{session_id}")
def get_chat_history(session_id: int, limit: int = 50):
    try:
        messages = get_conversation_history(session_id, limit=limit)

        return {"session_id": session_id, "messages": messages, "count": len(messages)}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


@router.get("/state/{session_id}")
def get_session_state(session_id: int):
    try:
        state = get_conversation_state(session_id)

        return {"session_id": session_id, "conversation_state": state}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get state: {str(e)}")


@router.get("/health")
def chat_health_check():
    from app.core.database import check_database_connection

    db_ok = check_database_connection()

    return {
        "status": "healthy" if db_ok else "unhealthy",
        "database": "PostgreSQL",
        "ai_model": "gpt-4o-mini",
    }
