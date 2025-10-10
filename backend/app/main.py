from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, metadata, ensure_vector_extension

from app.api.routes_health import router as health_router
from app.api.routes_auth import router as auth_router
from app.api.routes_kb import router as kb_router
from app.api.routes_search import router as search_router
from app.api.routes_chat import router as chat_router
from app.api.routes_reports import router as reports_router

app = FastAPI(title=settings.app_name)

# Enhanced CORS configuration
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
    # Ensure vector extension and database tables are created
    ensure_vector_extension(engine)
    metadata.create_all(bind=engine)

# Include routers with enhanced organization
app.include_router(health_router, prefix="", tags=["health"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(kb_router, prefix="/kb", tags=["knowledge-base"])
app.include_router(search_router, prefix="/search", tags=["search"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(reports_router, prefix="/reports", tags=["reports"])
