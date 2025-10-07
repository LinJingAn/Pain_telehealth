from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_session
from app.schemas import ChatRequest, ChatResponse
from app.services.rag_service import retrieve
from app.services.rules_engine import evaluate_clinical_logic
from app.services.llm_service import complete

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, session: AsyncSession = Depends(get_session)):
    ranked, fallback = await retrieve(payload.text, session)
    if fallback:
        return ChatResponse(response="I’m not confident. Could you clarify or rephrase?", kb_hits=[], clinical={})
    context = "\n\n".join([r[0].content for r in ranked])
    clinical = evaluate_clinical_logic(payload.answers_so_far)
    llm_answer = await complete(f"Context:\n{context}\n\nUser: {payload.text}\nAnswer concisely.")
    return ChatResponse(response=llm_answer, kb_hits=[{'id': r[0].id, 'source': r[0].source} for r in ranked], clinical=clinical)