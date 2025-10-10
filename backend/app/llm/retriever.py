from typing import List, Dict
from sqlalchemy import text as sqltext
from sqlalchemy.orm import Session
from app.llm.embeddings import embed_text

def search_docs(db: Session, query: str, top_k: int = 5) -> List[Dict]:
    """Search documents using vector similarity"""
    qvec = embed_text(query)
    sql = sqltext("""
        SELECT id, title, source_path, page_no, chunk_index, content,
               1 - (embedding <=> :qvec) AS score
        FROM clinical_kb
        ORDER BY embedding <=> :qvec
        LIMIT :k
    """)
    rows = db.execute(sql, {"qvec": qvec, "k": top_k}).mappings().all()
    return [dict(r) for r in rows]
