from fastapi import APIRouter,Query
from sqlalchemy import text
from app.core.database import engine
from app.core.config import settings

router=APIRouter(prefix='/kb',tags=['search'])

@router.get('/search')
def search(q:str=Query(...), k:int=5):
    from app.llm.embeddings import LocalEmbedder
    embedder=LocalEmbedder(dim=settings.vector_dim)
    qvec=embedder.embed(q)
    placeholders=','.join([str(v) for v in qvec])
    sql=text(f"""
        SELECT title, source_path, page_no, chunk_index, content,
               1 - (embedding <-> CAST(ARRAY[{placeholders}] AS vector)) AS score
        FROM clinical_kb
        ORDER BY embedding <-> CAST(ARRAY[{placeholders}] AS vector)
        LIMIT :k;
    """)
    with engine.begin() as conn:
        rows=conn.execute(sql, {'k':k}).mappings().all()
    return {'consulta':q,'k':k,'resultados':[dict(r) for r in rows]}
