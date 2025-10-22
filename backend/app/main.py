from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, metadata, ensure_vector_extension

from app.api.routes_health import router as health_router
from app.api.routes_auth import router as auth_router
from app.api.routes_kb import router as kb_router
from app.api.routes_search import router as search_router
from app.api.routes_chat import router as chat_router
from app.api.routes_session import router as session_router
from app.api.routes_reports import router as reports_router
from app.api.routes_diary import router as diary_router
from app.api.routes_goals import router as goals_router

app = FastAPI(title=settings.app_name)

origins = [o.strip() for o in settings.cors_allowed_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    ensure_vector_extension(engine)
    metadata.create_all(bind=engine)

app.include_router(health_router, prefix="", tags=["health"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(kb_router, prefix="/kb", tags=["knowledge-base"])
app.include_router(search_router, prefix="", tags=["search"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(session_router)
app.include_router(reports_router, prefix="/reports", tags=["reports"])
app.include_router(diary_router, prefix="", tags=["diary"])
app.include_router(goals_router, prefix="", tags=["goals"])
