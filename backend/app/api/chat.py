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
from app.services.conversation_orchestrator import process_user_message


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


def extract_ai_generated_quick_replies(bot_message: str) -> tuple[str, Optional[List[QuickReply]]]:
    """Extract AI-generated quick replies from bot message if present"""
    if "---QUICK_REPLIES---" in bot_message and "---END_QUICK_REPLIES---" in bot_message:
        parts = bot_message.split("---QUICK_REPLIES---")
        message_text = parts[0].strip()
        
        replies_part = parts[1].split("---END_QUICK_REPLIES---")[0].strip()
        reply_lines = [line.strip() for line in replies_part.split("\n") if line.strip()]
        
        quick_replies = [
            QuickReply(id=f"ai_reply_{i}", text=line)
            for i, line in enumerate(reply_lines)
        ]
        
        return message_text, quick_replies
    
    return bot_message, None


def generate_quick_replies_fallback(conversation_state: Dict[str, Any], language: str = "pt", bot_message: str = "", user_message: str = "") -> Optional[List[QuickReply]]:
    """Generate fallback quick reply options for interference and profile questions only"""
    module = conversation_state.get("module", 1)
    last_question = conversation_state.get("last_question")
    empathy_shown = conversation_state.get("empathy_shown", False)
    pain_type = conversation_state.get("pain_type", "general")
    
    # Don't generate fallback for worry questions - AI should handle those
    worry_keywords_pt = ["preocupa", "preocupação"]
    worry_keywords_en = ["worry", "worries", "concern"]
    is_asking_worries = any(kw in bot_message.lower() for kw in worry_keywords_pt + worry_keywords_en)
    
    # Skip worry questions - AI must generate those
    if is_asking_worries:
        return None  # AI should have generated these
    
    # Check if bot message is asking about interference
    interference_keywords_pt = ["interfere", "atrapalha", "atividades diárias"]
    interference_keywords_en = ["interfere", "daily activities", "affect your activities"]
    is_asking_interference = any(kw in bot_message.lower() for kw in interference_keywords_pt + interference_keywords_en)
    
    # After asking about interference (Module 2, chronicity_filter)
    if is_asking_interference and module == 2:
        if language == "pt":
            return [
                QuickReply(id="interference_yes", text="Sim, interfere muito"),
                QuickReply(id="interference_some", text="Às vezes interfere"),
                QuickReply(id="interference_no", text="Não interfere"),
            ]
        else:
            return [
                QuickReply(id="interference_yes", text="Yes, a lot"),
                QuickReply(id="interference_some", text="Sometimes"),
                QuickReply(id="interference_no", text="No, it doesn't"),
            ]
    
    # Check if bot is offering Pain Profile
    profile_keywords_pt = ["perfil da dor", "pain profile", "gostaria de começar", "would you like to start"]
    profile_keywords_en = ["pain profile", "would you like to start", "create your profile"]
    is_offering_profile = any(kw in bot_message.lower() for kw in profile_keywords_pt + profile_keywords_en)
    
    # After offering Pain Profile
    chronicity_answer = conversation_state.get("chronicity_answer")
    if is_offering_profile or (chronicity_answer == "yes" and module == 2):
        if language == "pt":
            return [
                QuickReply(id="profile_yes", text="Sim, quero criar o Perfil"),
                QuickReply(id="profile_later", text="Talvez mais tarde"),
                QuickReply(id="profile_info", text="Me conte mais sobre isso"),
            ]
        else:
            return [
                QuickReply(id="profile_yes", text="Yes, create my Profile"),
                QuickReply(id="profile_later", text="Maybe later"),
                QuickReply(id="profile_info", text="Tell me more about it"),
            ]
    
    return None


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
            session_id=request.session_id, role="user", content=request.message
        )

        conversation_state = get_conversation_state(request.session_id)
        
        # Load conversation history and add to state for AI context
        conversation_history = get_conversation_history(request.session_id, limit=20)
        conversation_state["conversation_history"] = conversation_history

        # Conversation history is now managed internally by the orchestrator
        bot_response, updated_state = process_user_message(
            user_message=request.message,
            conversation_state=conversation_state,
            language=request.language,
        )

        # Extract AI-generated quick replies if present
        clean_bot_response, ai_quick_replies = extract_ai_generated_quick_replies(bot_response)
        
        # If AI didn't generate quick replies, use fallback logic
        if ai_quick_replies is None:
            quick_replies = generate_quick_replies_fallback(updated_state, request.language, clean_bot_response, request.message)
        else:
            quick_replies = ai_quick_replies
        
        # Save the clean message (without quick reply markers)
        save_message(
            session_id=request.session_id, role="assistant", content=clean_bot_response
        )

        update_conversation_state(request.session_id, updated_state)

        print(f"\n{'='*80}")
        print(f"🟢 RESPONSE")
        print(f"{'='*80}")
        print(f"Status: 200")
        if quick_replies:
            print(f"Quick Replies: {len(quick_replies)} options")
        print(f"{'='*80}\n")

        return ChatResponse(
            session_id=request.session_id,
            user_message=request.message,
            bot_response=clean_bot_response,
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
