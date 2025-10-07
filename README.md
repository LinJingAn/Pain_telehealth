# PainBot Monorepo (No Deployment Files)

This monorepo contains:
- **ai-core/**: FastAPI service with RAG, rules, profile generation (stub LLM).
- **api-gateway/**: NestJS service proxying to AI Core.
- **web-frontend/**: Next.js app with chat + profile demo pages.

## Quick Start

### 1) AI Core
```
cd ai-core
python -m venv .venv && source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload --port 8000
```

### 2) API Gateway
```
cd api-gateway
npm install
npm run start:dev
```

### 3) Web Frontend
```
cd web-frontend
npm install
npm run dev
```

Open http://localhost:3000 and chat. The API gateway forwards to FastAPI.