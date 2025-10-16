from fastapi import APIRouter,HTTPException
from pydantic import BaseModel
from app.core.config import settings
from app.core.security import create_access_token

router=APIRouter(prefix='/auth',tags=['auth'])

class Login(BaseModel):
    username:str
    password:str
    
@router.post('/token')
def token(body:Login):
    if body.username==settings.AUTH_DEMO_USER and body.password==settings.AUTH_DEMO_PASS:
        return {'access_token':create_access_token(sub=body.username),'token_type':'bearer'}
    raise HTTPException(401,'Credenciais inválidas')
