from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from sqlalchemy import insert, select
from app.core.database import SessionLocal, chat_sessions, chat_messages, treatment_cards
from app.rules.engine import evaluate_inputs, detect_red_flags, mvi_gate_ok, analyze_message_content
from app.chat.pipeline import compose_answer_with_rag
from app.llm.pipeline import run_chat_rag
from app.guardrails.filter import violates_negative_keywords, append_disclaimer

router = APIRouter(tags=['chat'])

class StartSession(BaseModel):
    patient_name: Optional[str] = None

class ChatMessage(BaseModel):
    session_id: int
    text: str
    signals: Optional[Dict[str, Any]] = None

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

# Enhanced message endpoint with dual pipeline support
@router.post('/message')
def message(body: ChatMessage):
    with SessionLocal.begin() as db:
        # Verify session exists
        exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == body.session_id)
        ).scalar()
        if not exists:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Save user message
        db.execute(
            insert(chat_messages).values(
                session_id=body.session_id, role='user', content=body.text
            )
        )
        
        # Enhanced analysis using both pipelines
        scoring = evaluate_inputs(body.signals or {})
        reds = detect_red_flags(body.signals or {})
        gate_ok = mvi_gate_ok(scoring)
        
        # Analyze message content for additional insights
        content_analysis = analyze_message_content(body.text)
        
        # Try enhanced RAG pipeline first, fallback to legacy
        try:
            with SessionLocal() as rag_db:
                reply, sources, meta = run_chat_rag(rag_db, body.text)
            # Merge enhanced RAG metadata with content analysis
            content_analysis.update(meta)
            used_enhanced_rag = True
        except Exception as e:
            # Fallback to legacy RAG
            try:
                rag = compose_answer_with_rag(query=body.text, k=4)
                sources = rag.get('contexts', [])
                reply = None
                used_enhanced_rag = False
            except Exception:
                # If both RAG systems fail, provide basic response
                sources = []
                reply = None
                used_enhanced_rag = False
        
        # Build response parts
        parts = []
        
        # Red flag warnings
        if reds.get('has_red_flags') or content_analysis.get('red_flags', {}).get('has_red_flags'):
            parts.append('⚠️ **Warning**: Alert signs detected. Seek immediate medical evaluation.')
        
        # Treatment card selection
        selected_card = None
        focus = scoring.get('focus')
        if focus:
            row = db.execute(
                select(treatment_cards)
                .where(treatment_cards.c.foco.ilike(f"%{focus}%"))
                .limit(1)
            ).mappings().first()
            if row:
                selected_card = dict(row)
                parts.append(f"**Card {selected_card.get('card_id','')}** — {selected_card.get('tratamento','')} (Focus: {selected_card.get('foco','')})")
                parts.append(f"- Instruction A: {selected_card.get('instrucao_a','')}\n- Guide Question A: {selected_card.get('pergunta_guia_a','')}")
                parts.append(f"- Instruction B: {selected_card.get('instrucao_b','')}\n- Guide Question B: {selected_card.get('pergunta_guia_b','')}")
                parts.append(f"- SMART Goals: {selected_card.get('metas_smart','')}")
        
        # Try to get Gemini response even without RAG context
        gemini_response = None
        try:
            from app.llm.generator import generate_answer
            # Create a simple prompt for Gemini
            simple_prompt = f"""You are a helpful assistant for chronic pain patients. The user said: "{body.text}"

Please provide a helpful, empathetic response about chronic pain management. Be supportive and suggest practical approaches. Keep it conversational and not too clinical."""
            
            gemini_response = generate_answer(simple_prompt, [])
            if gemini_response and not gemini_response.startswith("I can help with chronic pain information. Configure"):
                parts.append(gemini_response)
        except Exception as e:
            print(f"Gemini generation error: {e}")
        
        # RAG content (if available and Gemini didn't work)
        if not gemini_response or gemini_response.startswith("I can help with chronic pain information. Configure"):
            if used_enhanced_rag and reply:
                parts.append(reply)
            elif sources:
                parts.append('**Relevant Information (cited sources)**')
                for c in sources[:3]:  # Limit to top 3 sources
                    src = f"{c.get('title','')} — page {c.get('page_no','?')}"
                    content_preview = c.get('content', '')[:420]
                    score = c.get('score', 0)
                    parts.append(f"> {content_preview}... \nSource: {src} (relevance {score:.3f})")
            else:
                # Provide basic pain management guidance when no RAG sources available
                pain_keywords = ['pain', 'hurt', 'ache', 'chronic', 'acute', 'severe']
                if any(keyword in body.text.lower() for keyword in pain_keywords):
                    parts.append('**General Pain Management Guidance:**\n\n'
                               'For chronic pain management, consider these approaches:\n'
                               '• **Physical therapy** and gentle exercise\n'
                               '• **Stress management** techniques like meditation\n'
                               '• **Sleep hygiene** for better rest\n'
                               '• **Heat/cold therapy** for symptom relief\n'
                               '• **Regular medical follow-up** with your healthcare provider\n\n'
                               'Please consult with a healthcare professional for personalized treatment options.')
        
        # Default response if no content
        if not parts:
            # Provide a more contextual response based on the user's message
            if any(word in body.text.lower() for word in ['help', 'how', 'what', 'can you']):
                parts.append('I can help with chronic pain questions. I can provide information about pain management, symptoms, and general guidance. What specific aspect of chronic pain would you like to know about?')
            else:
                # Try to respond to the user's specific question even without RAG
                parts.append(f'Thank you for your question about "{body.text[:50]}...". I can provide general information about chronic pain management. Could you tell me more about your specific symptoms or concerns?')
        
        # Gate status - only show if no other meaningful content
        if not gate_ok and not content_analysis.get('gate_ok') and len(parts) == 1:
            parts.append('\nℹ️ For more personalized responses, please share more details about your pain intensity, duration, and how it affects your daily activities.')
        
        # Combine all parts
        answer = '\n\n'.join(parts)
        
        # Apply content filters
        bad, kw = violates_negative_keywords(answer)
        if bad:
            answer = f"⚠️ Potentially sensitive content detected (\"{kw}\"). This response has been adjusted for safety.\n\n" + answer
        
        # Add disclaimer for RAG responses
        if sources:
            answer = append_disclaimer(answer)
        
        # Save assistant response
        db.execute(
            insert(chat_messages).values(
                session_id=body.session_id, role='assistant', content=answer
            )
        )
    
    # Prepare response
    response_data = {
        'session_id': body.session_id,
        'assistant': answer,
        'scoring': scoring,
        'red_flags': reds,
        'gate_ok': gate_ok,
        'content_analysis': content_analysis,
        'sources': [
            {
                "title": s.get("title"),
                "page_no": s.get("page_no"),
                "score": float(s.get("score", 0)),
            }
            for s in sources[:5]
        ] if sources else [],
        'enhanced_rag_used': used_enhanced_rag
    }
    
    return response_data
