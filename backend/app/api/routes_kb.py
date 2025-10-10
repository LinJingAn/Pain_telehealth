from fastapi import APIRouter,UploadFile,File,HTTPException,Depends
from sqlalchemy import insert
from sqlalchemy.orm import Session
from typing import List
import io
from app.core.database import SessionLocal, treatment_cards, clinical_kb
from app.utils.csv_loader import load_treatment_cards_csv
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
async def ingest_treatment_cards(file:UploadFile=File(...), db:Session=Depends(get_db)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(400,'Please upload a CSV file.')
    content=await file.read()
    try:
        rows=load_treatment_cards_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400,f'CSV parse error: {e}')
    inserted=0
    with db.begin():
        for r in rows:
            db.execute(insert(treatment_cards).values(**r))
            inserted+=1
    return {'status':'success','inserted':inserted}

@router.post('/ingest/clinical')
async def ingest_clinical(files:List[UploadFile]=File(...), db:Session=Depends(get_db)):
    embedder=LocalEmbedder(dim=settings.VECTOR_DIM)
    total_chunks=0
    with db.begin():
        for f in files:
            if not f.filename.lower().endswith('.pdf'):
                raise HTTPException(400,f'Only PDF supported for now. File: {f.filename}')
            data=await f.read()
            pages=extract_pdf_pages(io.BytesIO(data))
            for page_no, text in pages:
                chunks=chunk_text(text, chunk_size=settings.CHUNK_SIZE, overlap=settings.CHUNK_OVERLAP)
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
    return {'status':'success','chunks_inserted':total_chunks}
