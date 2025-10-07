import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.observability.metrics import instrument_app
from app.db import Base, engine
from app.routers import chat, profile, diary, management

app = FastAPI(title="PainBot AI Core", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

instrument_app(app)
app.include_router(chat.router)
app.include_router(profile.router)
app.include_router(diary.router)
app.include_router(management.router)

@app.on_event("startup")
async def on_startup():
    # Create tables for the demo (switch to Alembic in real DBs)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

if settings.sentry_dsn:
    sentry_sdk.init(dsn=settings.sentry_dsn, traces_sample_rate=1.0)