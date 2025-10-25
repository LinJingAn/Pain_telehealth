from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

from app.core.database import (
    get_or_create_session,
    save_message,
    get_conversation_state,
    update_conversation_state,
    get_conversation_history
)
from app.services.conversation_orchestrator import process_user_message


router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: int
    message: str
    language: Optional[str] = "pt"


class ChatResponse(BaseModel):
    session_id: int
    user_message: str
    bot_response: str
    conversation_state: Dict[str, Any]


@router.post("/message", response_model=ChatResponse)
def send_message(request: ChatRequest):
    try:
        print(f"\n{'='*80}")
        print(f"🔵 INCOMING REQUEST")
        print(f"{'='*80}")
        print(f"Method: POST")
        print(f"URL: /chat/message")
        print(f"Query Params: {{}}")
        print(f"Client: 127.0.0.1")
        print(f"Body: {{")
        print(f'  "session_id": {request.session_id},')
        print(f'  "message": "{request.message}",')
        print(f'  "language": "{request.language}"')
        print(f"}}")
        
        save_message(
            session_id=request.session_id,
            role="user",
            content=request.message
        )

        conversation_state = get_conversation_state(request.session_id)
        
        history = get_conversation_history(request.session_id, limit=10)
        
        bot_response, updated_state = process_user_message(
            user_message=request.message,
            conversation_state=conversation_state,
            conversation_history=history,
            language=request.language
        )
        
        save_message(
            session_id=request.session_id,
            role="assistant",
            content=bot_response
        )
        
        update_conversation_state(request.session_id, updated_state)
        
        print(f"\n{'='*80}")
        print(f"🟢 RESPONSE")
        print(f"{'='*80}")
        print(f"Status: 200")
        print(f"{'='*80}\n")
        
        return ChatResponse(
            session_id=request.session_id,
            user_message=request.message,
            bot_response=bot_response,
            conversation_state=updated_state
        )
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")
        raise HTTPException(status_code=500, detail=f"Failed to process message: {str(e)}")


@router.get("/history/{session_id}")
def get_chat_history(session_id: int, limit: int = 50):
    try:
        messages = get_conversation_history(session_id, limit=limit)
        
        return {
            "session_id": session_id,
            "messages": messages,
            "count": len(messages)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


@router.get("/state/{session_id}")
def get_session_state(session_id: int):
    try:
        state = get_conversation_state(session_id)
        
        return {
            "session_id": session_id,
            "conversation_state": state
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get state: {str(e)}")


@router.get("/health")
def chat_health_check():
    from app.core.database import check_database_connection
    
    db_ok = check_database_connection()
    
    return {
        "status": "healthy" if db_ok else "unhealthy",
        "database": "PostgreSQL",
        "ai_model": "gpt-4o-mini"
    }

