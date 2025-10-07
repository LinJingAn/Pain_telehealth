from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import ConversationChunk

# Simple keyword 'search' for local demo (replace with pgvector similarity)
async def semantic_search(session: AsyncSession, query: str, k: int = 5) -> List[ConversationChunk]:
    result = await session.execute(select(ConversationChunk).limit(k))
    return list(result.scalars())

async def rerank(query: str, passages: List[ConversationChunk]) -> List[Tuple[ConversationChunk, float]]:
    return [(p, 0.5) for p in passages]  # stub score

async def retrieve(query: str, session: AsyncSession, k: int = 5, min_score: float = 0.45):
    cands = await semantic_search(session, query, k)
    ranked = await rerank(query, cands)
    ranked = [r for r in ranked if r[1] >= min_score]
    if not ranked:
        return [], True
    return ranked, False