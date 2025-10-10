import requests
from typing import List
from sklearn.feature_extraction.text import HashingVectorizer
from app.core.config import settings

class LocalEmbedder:
    def __init__(self, dim: int = 1024):
        self.dim = dim
        self.vec = HashingVectorizer(n_features=dim, alternate_sign=False, norm='l2')
    
    def embed(self, text: str):
        X = self.vec.transform([text])
        return X.toarray()[0].astype(float).tolist()

# Google Gemini embeddings
EMBD_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_embed_model}:embedContent?key={settings.google_api_key}"

def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed texts using Google Gemini API"""
    if not settings.google_api_key:
        # Fallback to local embeddings if no API key
        embedder = LocalEmbedder(dim=settings.vector_dim)
        return [embedder.embed(text) for text in texts]
    
    headers = {"Content-Type": "application/json"}
    vectors = []
    for t in texts:
        payload = {"content": {"parts": [{"text": t}]}}
        try:
            r = requests.post(EMBD_URL, headers=headers, json=payload, timeout=30)
            r.raise_for_status()
            data = r.json()
            vectors.append(data["embedding"]["value"])
        except Exception:
            # Fallback to local embedding on error
            embedder = LocalEmbedder(dim=settings.vector_dim)
            vectors.append(embedder.embed(t))
    return vectors

def embed_text(text: str) -> List[float]:
    """Embed a single text"""
    return embed_texts([text])[0]
