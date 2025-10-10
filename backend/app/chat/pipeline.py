from typing import Dict, Any
from sqlalchemy import text
from app.core.database import engine
from app.core.config import settings
from app.llm.embeddings import LocalEmbedder, embed_text

def retrieve_rag(query: str, k: int = 4):
    """Legacy retrieval function using local embeddings"""
    embedder = LocalEmbedder(dim=settings.vector_dim)
    qvec = embedder.embed(query)
    placeholders = ','.join([str(v) for v in qvec])
    sql = text(f"""
        SELECT title, source_path, page_no, chunk_index, content,
               1 - (embedding <-> CAST(ARRAY[{placeholders}] AS vector)) AS score
        FROM clinical_kb
        ORDER BY embedding <-> CAST(ARRAY[{placeholders}] AS vector)
        LIMIT :k;
    """)
    with engine.begin() as conn:
        rows = conn.execute(sql, {'k': k}).mappings().all()
    return [dict(r) for r in rows]

def compose_answer_with_rag(query: str, k: int = 4) -> Dict[str, Any]:
    """Enhanced RAG composition with better embeddings"""
    # Use enhanced embeddings if available, fallback to local
    try:
        qvec = embed_text(query)
        placeholders = ','.join([str(v) for v in qvec])
        sql = text(f"""
            SELECT title, source_path, page_no, chunk_index, content,
                   1 - (embedding <-> CAST(ARRAY[{placeholders}] AS vector)) AS score
            FROM clinical_kb
            ORDER BY embedding <-> CAST(ARRAY[{placeholders}] AS vector)
            LIMIT :k;
        """)
        with engine.begin() as conn:
            rows = conn.execute(sql, {'k': k}).mappings().all()
        ctxs = [dict(r) for r in rows]
    except Exception:
        # Fallback to legacy method
        ctxs = retrieve_rag(query, k=k)
    
    return {'query': query, 'contexts': ctxs}
