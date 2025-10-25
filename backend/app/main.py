"""
Pain Telehealth - Main Application (Clean Architecture)

FastAPI app with:
- Email-based authentication
- LangChain RAG with OpenAI
- Module-based conversation flow
- Safety & ethical guardrails
- Portuguese-first responses
"""
import time
import json
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes_auth import router as auth_router
from app.api.routes_chat import router as chat_router
from app.api.routes_assessment import router as assessment_router


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered clinical chatbot for chronic pain self-management",
    debug=settings.debug
)


# ============================================================================
# HTTP Request Logging Middleware
# ============================================================================

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests and responses safely"""
    start_time = time.time()

    print(f"\n{'='*80}")
    print(f"🔵 INCOMING REQUEST")
    print(f"{'='*80}")
    print(f"Method: {request.method}")
    print(f"URL: {request.url.path}")
    print(f"Query Params: {dict(request.query_params)}")
    print(f"Client: {request.client.host if request.client else 'Unknown'}")

    body = b""
    if request.method in ["POST", "PUT", "PATCH"]:
        try:
            body = await request.body()
            if body:
                try:
                    body_json = json.loads(body)
                    # Hide sensitive data
                    if "password" in body_json:
                        body_json["password"] = "***"
                    if "api_key" in body_json:
                        body_json["api_key"] = "***"
                    print(f"Body: {json.dumps(body_json, indent=2)}")
                except Exception:
                    print(f"Body: {body.decode()[:200]}...")
            # Rebuild the request with a new receive stream (ASGI safe)
            async def receive():
                return {"type": "http.request", "body": body, "more_body": False}
            request = Request(request.scope, receive)
        except Exception as e:
            print(f"⚠️ Failed to read request body: {e}")

    # Proceed
    response = await call_next(request)

    duration = time.time() - start_time
    print(f"\n{'='*80}")
    print(f"🟢 RESPONSE")
    print(f"{'='*80}")
    print(f"Status: {response.status_code}")
    print(f"Duration: {duration:.3f}s")
    print(f"{'='*80}\n")

    return response


# ============================================================================
# CORS Middleware (handled by FastAPI)
# ============================================================================

# Allow only trusted frontend origins
origins = [
    "https://pain-telehealth.vercel.app",
    "https://pain-telehealth-chat.duckdns.org",
    "http://localhost:3000",
    "http://localhost:3001",
]

# TEMPORARY: Allow all origins for debugging (REMOVE IN PRODUCTION!)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Allow all origins temporarily
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Routers
# ============================================================================

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(assessment_router)


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/")
def root():
    """Root endpoint - API info"""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "environment": settings.environment,
        "endpoints": {
            "auth": "/auth/session, /auth/history",
            "chat": "/chat/message",
            "assessment": "/assessment/*",
            "docs": "/docs"
        }
    }


@app.get("/health")
def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version
    }


# ============================================================================
# Startup/Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Application startup"""
    print(f"\n{'='*60}")
    print(f"  {settings.app_name} v{settings.app_version}")
    print(f"  Environment: {settings.environment}")
    print(f"  OpenAI Model: {settings.openai_model}")
    print(f"  Embeddings: {settings.openai_embed_model}")
    print(f"  Language: {settings.response_language}")
    print(f"{'='*60}\n")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown"""
    print(f"\n{settings.app_name} shutting down...\n")


# ============================================================================
# Run Application
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    
    # Add parent directory to path so 'app' module can be found
    backend_dir = Path(__file__).parent.parent
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
