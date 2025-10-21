from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from sqlalchemy import insert, select, func
from app.core.database import SessionLocal, chat_sessions, chat_messages, mcr_mappings
from app.rules.engine import detect_red_flags, analyze_message_content, map_mcr_to_stable_ids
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
    return ("Olá! Estou aqui para ajudar com questões sobre dor crônica e fornecer orientações gerais. "
            "Sobre o que você gostaria de saber?")

def get_simple_response(user_text: str, sources: list = None) -> str:
    """Generate a simple, conversational response without technical details"""
    # Try to get Gemini response first
    try:
        from app.llm.generator import generate_answer
        prompt = f"""Você é um assistente útil para pacientes com dor crônica. O usuário disse: "{user_text}"

Por favor, forneça uma resposta útil e empática sobre o manejo da dor crônica. Seja solidário e sugira abordagens práticas. Mantenha a conversa breve e amigável. Evite jargão técnico. Responda sempre em português."""
        
        response = generate_answer(prompt, sources[:2] if sources else [])
        if response and not response.startswith("Posso ajudar com informações"):
            return response
    except Exception:
        pass
    
    # Fallback response based on content
    if sources:
        # Use top source content but make it conversational
        top_source = sources[0]
        content = top_source.get('content', '')[:300]
        return f"Com base nas informações que tenho: {content}... Gostaria que eu explicasse mais sobre algum aspecto específico?"
    
    # Basic helpful response
    pain_keywords = ['dor', 'doendo', 'dói', 'crônica', 'sono', 'exercício', 'medicação', 
                      'pain', 'hurt', 'ache', 'chronic', 'sleep', 'exercise', 'medication']
    if any(keyword in user_text.lower() for keyword in pain_keywords):
        return ("Entendo que você está lidando com preocupações relacionadas à dor. Existem várias abordagens que podem ajudar "
                "no manejo da dor crônica, incluindo exercícios leves, gerenciamento de estresse e trabalho com profissionais "
                "de saúde. Qual aspecto específico você gostaria de discutir?")
    
    return ("Obrigado pela sua pergunta. Posso ajudar com informações sobre dor crônica e orientações gerais. "
            "Poderia me dizer mais sobre o que você gostaria de saber?")

# Enhanced start session endpoint
@router.post('/start_session')
def start_session(body: StartSession):
    with SessionLocal.begin() as db:
        sid = db.execute(
            insert(chat_sessions)
            .values(patient_name=body.patient_name or "Visitante")
            .returning(chat_sessions.c.id)
        ).scalar_one()
    return {'session_id': sid, 'message': 'Sessão iniciada com sucesso'}

# Simplified message endpoint - much cleaner and less verbose
@router.post('/message')
def message(body: ChatMessage):
    with SessionLocal.begin() as db:
        # Verify session exists
        exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == body.session_id)
        ).scalar()
        if not exists:
            raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        # Check if this is the first message
        first_message = is_first_user_message(db, body.session_id)
        
        # Save user message
        msg_result = db.execute(
            insert(chat_messages).values(
                session_id=body.session_id, role='user', content=body.text
            ).returning(chat_messages.c.id)
        )
        message_id = msg_result.scalar_one()
        
        # For first message, provide simple welcome
        if first_message:
            answer = get_simple_welcome_message()
        else:
            # Check for critical red flags only (keep safety)
            reds = detect_red_flags(body.signals or {})
            content_analysis = analyze_message_content(body.text)
            
            # Map to stable narrative and treatment IDs
            mcr_mapping = map_mcr_to_stable_ids(body.text, body.signals)
            
            # Save MCR mapping to database if we have meaningful mappings
            if mcr_mapping.get('has_mappings'):
                db.execute(
                    insert(mcr_mappings).values(
                        session_id=body.session_id,
                        message_id=message_id,
                        narrative_id=mcr_mapping.get('primary_narrative'),
                        treatment_id=mcr_mapping.get('primary_treatment'),
                        confidence_score=max(
                            mcr_mapping.get('primary_narrative_confidence', 0),
                            mcr_mapping.get('primary_treatment_confidence', 0)
                        ),
                        extracted_signals=body.signals or {}
                    )
                )
            
            # Critical warning for red flags
            if reds.get('has_red_flags') or content_analysis.get('red_flags', {}).get('has_red_flags'):
                answer = "Percebi alguns sintomas preocupantes em sua mensagem. Por favor, procure avaliação médica imediata para uma avaliação e cuidado adequados."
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
            answer = "Preciso ter cuidado com certos tópicos. Deixe-me ajudá-lo com informações gerais sobre dor crônica. Qual aspecto específico você gostaria de discutir?"
        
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
