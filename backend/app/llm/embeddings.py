"""
Embeddings generation utility
Generates vector embeddings using OpenAI API with retries and timeouts
"""
from typing import List
import time
from openai import OpenAI
from openai import APIConnectionError, RateLimitError, APITimeoutError, APIError
from app.core.config import settings


def get_openai_client() -> OpenAI:
    """
    Get OpenAI client instance.
    
    Returns:
        OpenAI client
    """
    if not settings.openai_api_key:
        raise ValueError("OpenAI API key not configured. Set OPENAI_API_KEY in .env")
    
    # Add a sane default timeout (seconds)
    return OpenAI(api_key=settings.openai_api_key, timeout=60.0)


def embed_text(text: str, model: str = None) -> List[float]:
    """
    Generate embedding for a single text.
    
    Args:
        text: Text to embed
        model: Embedding model to use (default: from settings)
        
    Returns:
        Embedding vector as list of floats
    """
    if not text or not text.strip():
        raise ValueError("Text cannot be empty")
    
    client = get_openai_client()
    model = model or settings.openai_embed_model
    
    response = client.embeddings.create(
        input=text,
        model=model
    )
    
    return response.data[0].embedding


def embed_texts(
    texts: List[str],
    model: str = None,
    batch_size: int = 32,
    max_retries: int = 5,
    base_delay_seconds: float = 1.0,
) -> List[List[float]]:
    """
    Generate embeddings for multiple texts.
    
    Args:
        texts: List of texts to embed
        model: Embedding model to use (default: from settings)
        batch_size: Number of texts to embed per API call
        
    Returns:
        List of embedding vectors
    """
    if not texts:
        return []
    
    # Filter out empty texts
    texts = [t.strip() for t in texts if t and t.strip()]
    
    if not texts:
        return []
    
    client = get_openai_client()
    model = model or settings.openai_embed_model

    all_embeddings: List[List[float]] = []

    # Process in batches
    for i in range(0, len(texts), int(max(1, batch_size))):
        batch = texts[i:i + batch_size]

        attempt = 0
        while True:
            try:
                response = client.embeddings.create(input=batch, model=model)
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                # Small pacing delay to avoid rate limits on large corpora
                time.sleep(0.2)
                break
            except (RateLimitError, APITimeoutError, APIConnectionError, APIError, Exception) as e:
                attempt += 1
                print(f"    Retry {attempt}/{max_retries}: {type(e).__name__}: {e}")
                if attempt >= max_retries:
                    raise RuntimeError(f"Embedding batch failed after {max_retries} retries: {e}")
                # Exponential backoff with jitter
                delay = base_delay_seconds * (2 ** (attempt - 1)) + (attempt * 0.5)
                print(f"    Waiting {delay:.1f}s before retry...")
                time.sleep(delay)
    
    return all_embeddings


def get_embedding_dimension(model: str = None) -> int:
    """
    Get the dimension of embeddings for a given model.
    
    Args:
        model: Embedding model name
        
    Returns:
        Embedding dimension
    """
    model = model or settings.openai_embed_model
    
    # OpenAI embedding dimensions
    dimensions = {
        "text-embedding-3-small": 1536,
        "text-embedding-3-large": 3072,
        "text-embedding-ada-002": 1536,
    }
    
    return dimensions.get(model, 1536)


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Calculate cosine similarity between two vectors.
    
    Args:
        vec1: First vector
        vec2: Second vector
        
    Returns:
        Cosine similarity score (0 to 1)
    """
    if len(vec1) != len(vec2):
        raise ValueError("Vectors must have same dimension")
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = sum(a * a for a in vec1) ** 0.5
    magnitude2 = sum(b * b for b in vec2) ** 0.5
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    return dot_product / (magnitude1 * magnitude2)

