# AI Core (FastAPI)

This service contains the AI logic (RAG, rules, red flags, pain profile building, PDF generation).

Run locally:
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload --port 8000
```
Open docs: http://localhost:8000/docs