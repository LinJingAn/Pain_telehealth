from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from sqlalchemy import insert, select, func
from app.core.database import SessionLocal, chat_sessions, chat_messages
from app.rules.engine import detect_red_flags, analyze_message_content
from app.chat.pipeline import compose_answer_with_rag
from app.llm.pipeline import run_chat_rag
from app.guardrails.filter import violates_negative_keywords

router = APIRouter(tags=['chat'])

class StartSession(BaseModel):
    patient_name: Optional[str] = None

class ChatMessage(BaseModel):
    session_id: int
    text: str
    signals: Optional[Dict[str, Any]] = None

def is_first_user_message(db, session_id: int) -> bool:
    """Check if this is the first user message in the session"""
    count = db.execute(
        select(func.count(chat_messages.c.id))
        .where(chat_messages.c.session_id == session_id)
        .where(chat_messages.c.role == 'user')
    ).scalar()
    return count == 0

def get_simple_welcome_message() -> str:
    """Return a simple, friendly welcome message"""
    return ("Hello! I'm here to help with chronic pain questions and provide general guidance. "
            "What would you like to know about?")

def get_simple_response(user_text: str, sources: list = None) -> str:
    """Generate a simple, conversational response without technical details"""
    # Try to get Gemini response first
    try:
        from app.llm.generator import generate_answer
        prompt = f"""You are a helpful assistant for chronic pain patients. The user said: "{user_text}"

Please provide a helpful, empathetic response about chronic pain management. Be supportive and suggest practical approaches. Keep it conversational, brief, and friendly. Avoid technical jargon."""
        
        response = generate_answer(prompt, sources[:2] if sources else [])
        if response and not response.startswith("I can help with chronic pain information. Configure"):
            return response
    except Exception:
        pass
    
    # Fallback response based on content
    if sources:
        # Use top source content but make it conversational
        top_source = sources[0]
        content = top_source.get('content', '')[:300]
        return f"Based on the information I have: {content}... Would you like me to explain more about any specific aspect?"
    
    # Basic helpful response
    pain_keywords = ['pain', 'hurt', 'ache', 'chronic', 'sleep', 'exercise', 'medication']
    if any(keyword in user_text.lower() for keyword in pain_keywords):
        return ("I understand you're dealing with pain-related concerns. There are several approaches that can help "
                "with chronic pain management, including gentle exercise, stress management, and working with healthcare "
                "providers. What specific aspect would you like to discuss?")
    
    return ("Thank you for your question. I can help with chronic pain information and general guidance. "
            "Could you tell me more about what you'd like to know?")

# Enhanced start session endpoint
@router.post('/start_session')
def start_session(body: StartSession):
    with SessionLocal.begin() as db:
        sid = db.execute(
            insert(chat_sessions)
            .values(patient_name=body.patient_name or "Guest")
            .returning(chat_sessions.c.id)
        ).scalar_one()
    return {'session_id': sid, 'message': 'Session started successfully'}

# Simplified message endpoint - much cleaner and less verbose
@router.post('/message')
def message(body: ChatMessage):
    with SessionLocal.begin() as db:
        # Verify session exists
        exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == body.session_id)
        ).scalar()
        if not exists:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if this is the first message
        first_message = is_first_user_message(db, body.session_id)
        
        # Save user message
        db.execute(
            insert(chat_messages).values(
                session_id=body.session_id, role='user', content=body.text
            )
        )
        
        # For first message, provide simple welcome
        if first_message:
            answer = get_simple_welcome_message()
        else:
            # Check for critical red flags only (keep safety)
            reds = detect_red_flags(body.signals or {})
            content_analysis = analyze_message_content(body.text)
            
            # Critical warning for red flags
            if reds.get('has_red_flags') or content_analysis.get('red_flags', {}).get('has_red_flags'):
                answer = "I notice some concerning symptoms in your message. Please seek immediate medical evaluation for proper assessment and care."
            else:
                # Try to get RAG sources for context
                sources = []
                try:
                    # Try enhanced RAG first
                    with SessionLocal() as rag_db:
                        reply, sources, meta = run_chat_rag(rag_db, body.text)
                    if reply:
                        answer = reply
                    else:
                        answer = get_simple_response(body.text, sources)
                except Exception:
                    # Fallback to legacy RAG
                    try:
                        rag = compose_answer_with_rag(query=body.text, k=3)
                        sources = rag.get('contexts', [])
                        answer = get_simple_response(body.text, sources)
                    except Exception:
                        # Final fallback - simple response without RAG
                        answer = get_simple_response(body.text)
        
        # Basic content filter (keep safety)
        bad, kw = violates_negative_keywords(answer)
        if bad:
            answer = "I need to be careful with certain topics. Let me help you with general chronic pain information instead. What specific aspect would you like to discuss?"
        
        # Save assistant response
        db.execute(
            insert(chat_messages).values(
                session_id=body.session_id, role='assistant', content=answer
            )
        )
    
    # Simple response format - no technical metadata
    return {
        'session_id': body.session_id,
        'assistant': answer
    }
