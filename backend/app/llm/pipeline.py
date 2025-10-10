from typing import Dict, List, Tuple
from sqlalchemy.orm import Session
from app.llm.retriever import search_docs
from app.llm.generator import generate_answer
from app.llm.prompts import SYSTEM_PROMPT
from app.rules.scoring import mvi_score_for_message
from app.rules.red_flags import detect_red_flags

def run_chat_rag(db: Session, message: str) -> Tuple[str, List[Dict], Dict]:
    """Enhanced RAG pipeline with scoring and red flag detection"""
    mvi = mvi_score_for_message(message)
    flags = detect_red_flags(message)
    ctx = search_docs(db, message, top_k=5)
    
    prompt = f"""{SYSTEM_PROMPT}

User: {message}

Guideline: cite the source at the end when using context.
"""
    answer = generate_answer(prompt, ctx)
    return answer, ctx, {"mvi_score": mvi, "red_flags": flags}

# Legacy function for backward compatibility
def compose_answer_with_rag(query: str, k: int = 4) -> Dict[str, any]:
    """Legacy function - use run_chat_rag instead"""
    from app.core.database import SessionLocal
    with SessionLocal() as db:
        answer, contexts, meta = run_chat_rag(db, query)
        return {'query': query, 'contexts': contexts, 'answer': answer, 'meta': meta}
