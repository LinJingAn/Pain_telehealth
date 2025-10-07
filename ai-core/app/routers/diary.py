from fastapi import APIRouter

router = APIRouter(prefix="/diary", tags=["diary"])

@router.get("/{user_id}")
async def get_diary(user_id: str):
    return {"user_id": user_id, "entries": []}

@router.post("/{user_id}")
async def add_entry(user_id: str, entry: dict):
    return {"ok": True, "user_id": user_id, "entry": entry}