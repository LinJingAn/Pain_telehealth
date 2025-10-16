import requests
from typing import List, Dict
from app.core.config import settings

GEN_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent?key={settings.google_api_key}"

DENY_LIST = ["milagre", "cura garantida", "cirurgia sem avaliação", "opioide sem receita", "miracle", "guaranteed cure", "surgery without evaluation", "opioid without prescription"]

def violates_guardrails(text: str) -> bool:
    """Check if text violates content guardrails"""
    lowered = text.lower()
    return any(bad in lowered for bad in DENY_LIST)

def generate_answer(prompt: str, context: List[Dict]) -> str:
    """Generate answer using Google Gemini API with context"""
    if not settings.google_api_key:
        # Fallback response when no API key is available
        return "Posso ajudar com informações sobre dor crônica. Configure a API do Google Gemini para respostas mais detalhadas."
    
    headers = {"Content-Type": "application/json"}
    
    # Build context if available, otherwise use just the prompt
    if context:
        context_text = "\n\n".join([
            f"[Source: {c.get('title','?')} page {c.get('page_no','?')}]\n{c.get('content','')}" 
            for c in context
        ])
        user_text = f"{prompt}\n\nContext:\n{context_text}"
    else:
        # Use Gemini even without context for better responses
        user_text = prompt
    
    payload = {
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": {"temperature": 0.3, "topK": 32, "topP": 0.95}
    }
    
    try:
        r = requests.post(GEN_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        data = r.json()
        txt = data["candidates"][0]["content"]["parts"][0]["text"]
        
        if violates_guardrails(txt):
            txt = "Desculpe, não posso fornecer orientações clínicas específicas. Posso ajudar com informações gerais."
        
        return txt
    except Exception as e:
        # Log the error for debugging
        print(f"Gemini API Error: {e}")
        # Fallback response on API error
        return "Erro ao gerar resposta. Posso ajudar com informações gerais sobre dor crônica."
