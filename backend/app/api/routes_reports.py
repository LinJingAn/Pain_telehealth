from fastapi import APIRouter
from app.reports.generator import generate_preconsulta_pdf, generate_diario_pdf

router=APIRouter(prefix='/reports',tags=['reports'])

@router.post('/preconsulta/{session_id}')
def preconsulta(session_id:int):
    path=generate_preconsulta_pdf(session_id)
    return {'status':'ok','file':path}

@router.post('/diario/{session_id}')
def diario(session_id:int):
    path=generate_diario_pdf(session_id)
    return {'status':'ok','file':path}
