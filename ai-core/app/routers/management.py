from fastapi import APIRouter

router = APIRouter(prefix="/management", tags=["plan"])

@router.post("/generate")
async def generate_plan(payload: dict):
    return {"plan": {"goals": [], "recommendations": []}, "inputs": payload}