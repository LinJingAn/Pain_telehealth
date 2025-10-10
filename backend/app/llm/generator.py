import requests
from typing import List, Dict
from app.core.config import settings

GEN_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent?key={settings.google_api_key}"

DISCLAIMER = "\n\n> ⚠️ This content is educational and does not replace medical evaluation. In case of emergency, seek immediate care."
DENY_LIST = ["miracle", "guaranteed cure", "surgery without evaluation", "opioid without prescription"]

def violates_guardrails(text: str) -> bool:
    """Check if text violates content guardrails"""
    lowered = text.lower()
    return any(bad in lowered for bad in DENY_LIST)

def generate_answer(prompt: str, context: List[Dict]) -> str:
    """Generate answer using Google Gemini API with context"""
    if not settings.google_api_key:
        # Fallback response when no API key is available
        return "I can help with chronic pain information. Configure the Google Gemini API for more detailed responses." + DISCLAIMER
    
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
            txt = "Sorry, I cannot provide specific clinical guidance. I can help with general information."
        
        return txt + DISCLAIMER
    except Exception as e:
        # Log the error for debugging
        print(f"Gemini API Error: {e}")
        # Fallback response on API error
        return f"Error generating response. I can help with general chronic pain information.{DISCLAIMER}"
