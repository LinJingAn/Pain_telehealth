from fastapi import APIRouter,UploadFile,File,HTTPException,Depends
from sqlalchemy import insert
from sqlalchemy.orm import Session
from typing import List
import io
import tempfile
import os
from app.core.database import SessionLocal, clinical_kb
from app.utils.treatment_cards_loader import load_treatment_cards_from_csv
from app.utils.pdf_loader import extract_pdf_pages
from app.utils.chunker import chunk_text
from app.llm.embeddings import LocalEmbedder
from app.core.config import settings

router=APIRouter(prefix='/kb',tags=['knowledge-base'])

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post('/ingest/treatment-cards')
async def ingest_treatment_cards(file:UploadFile=File(...)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(400,'Por favor, envie um arquivo CSV.')
    
    # Save uploaded file temporarily
    content = await file.read()
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.csv', delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    
    try:
        # Use direct file loading
        count = load_treatment_cards_from_csv(tmp_path)
        return {'status':'sucesso','inseridos':count}
    except Exception as e:
        raise HTTPException(400, f'Erro ao analisar CSV: {e}')
    finally:
        # Clean up temp file
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

@router.post('/ingest/clinical')
async def ingest_clinical(files:List[UploadFile]=File(...), db:Session=Depends(get_db)):
    embedder=LocalEmbedder(dim=settings.vector_dim)
    total_chunks=0
    with db.begin():
        for f in files:
            if not f.filename.lower().endswith('.pdf'):
                raise HTTPException(400,f'Apenas PDF suportado no momento. Arquivo: {f.filename}')
            data=await f.read()
            pages=extract_pdf_pages(io.BytesIO(data))
            for page_no, text in pages:
                chunks=chunk_text(text, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
                for idx,ch in enumerate(chunks):
                    vec=embedder.embed(ch)
                    db.execute(insert(clinical_kb).values(
                        title=f.filename,
                        source_path=f.filename,
                        page_no=page_no,
                        chunk_index=idx,
                        content=ch,
                        embedding=vec,
                        meta={'source':f.filename,'page_no':page_no}
                    ))
                    total_chunks+=1
    return {'status':'sucesso','chunks_inseridos':total_chunks}
