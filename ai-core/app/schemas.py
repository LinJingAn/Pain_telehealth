from pydantic import BaseModel, Field
from typing import Any, Dict, List

class ChatRequest(BaseModel):
    text: str = Field("", description="User message")
    answers_so_far: Dict[str, Any] = {}

class ChatResponse(BaseModel):
    response: str
    kb_hits: List[dict] = []
    clinical: Dict[str, Any] = {}

class ProfileRequest(BaseModel):
    user_id: str
    answers: Dict[str, Any]

class ProfileResponse(BaseModel):
    html: str
    version_hash: str
    red_flags: Dict[str, Any]
    pdf_b64: str | None = None