from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from app.core.database import SessionLocal, upsert_user_by_email, get_or_create_session_for_user, chat_messages, chat_sessions, users

router = APIRouter(prefix="/session", tags=["session"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/start")
def start_session(payload: dict, db=Depends(get_db)):
    email = (payload.get("email") or "").strip()
    if not email:
        raise HTTPException(400, "email required")
    user_id = upsert_user_by_email(db, email)
    session_id = get_or_create_session_for_user(db, user_id)
    return {"user_id": user_id, "session_id": session_id}

@router.get("/history")
def get_history(email: str, db=Depends(get_db)):
    email_n = email.strip().lower()
    u = db.execute(text("SELECT user_id FROM users WHERE email=:e"), {"e": email_n}).mappings().first()
    if not u:
        return {"session_id": None, "messages": []}
    s = db.execute(text("""
        SELECT id FROM chat_sessions WHERE user_id=:u ORDER BY created_at DESC LIMIT 1
    """), {"u": u["user_id"]}).mappings().first()
    if not s:
        return {"session_id": None, "messages": []}
    rows = db.execute(
        select(chat_messages)
        .where(chat_messages.c.session_id == s["id"])
        .order_by(chat_messages.c.created_at.asc())
    ).mappings().all()
    
    # Use 'content' column but return as 'text' in response
    msgs = [
        {
            "role": r["role"],
            "text": r["content"],  # chat_messages uses 'content' column
            "created_at": r["created_at"].isoformat() if r.get("created_at") else r["ts"].isoformat()
        }
        for r in rows
    ]
    return {"session_id": s["id"], "messages": msgs}

