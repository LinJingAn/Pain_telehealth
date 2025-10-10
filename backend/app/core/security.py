from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt
from app.core.config import settings
ALGO='HS256'

def create_access_token(sub:str, expires_minutes:Optional[int]=None)->str:
    expire=datetime.now(timezone.utc)+timedelta(minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES)
    payload={'sub':sub,'exp':expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGO)
