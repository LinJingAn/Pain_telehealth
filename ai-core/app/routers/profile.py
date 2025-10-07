from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_session
from app.schemas import ProfileRequest, ProfileResponse
from app.services.rules_engine import evaluate_clinical_logic
from app.services.profile_builder import render_profile_html, calc_version_hash
from app.services.pdf_service import html_to_pdf_bytes
import binascii

router = APIRouter(prefix="/profile", tags=["profile"])

@router.post("/generate", response_model=ProfileResponse)
async def generate_profile(payload: ProfileRequest, session: AsyncSession = Depends(get_session)):
    clinical = evaluate_clinical_logic(payload.answers)
    profile = {
        "user_id": payload.user_id,
        "collected_data": payload.answers,
        "scores": clinical["scores"],
        "red_flags": clinical["red_flags"],
    }
    profile["version_hash"] = calc_version_hash(profile)
    html = render_profile_html(profile)
    pdf_bytes = html_to_pdf_bytes(html)
    return ProfileResponse(html=html, version_hash=profile["version_hash"], red_flags=clinical["red_flags"], pdf_b64=binascii.b2a_base64(pdf_bytes).decode())