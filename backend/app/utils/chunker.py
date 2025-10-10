from typing import List

def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
    """Chunk text with improved overlap handling"""
    text = ' '.join(text.split())  # Normalize whitespace
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks

# Enhanced chunking with character limit
def chunk_text_enhanced(text: str, max_chars: int = 1800, overlap: int = 200) -> List[str]:
    """Enhanced chunking with configurable character limits"""
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_chars, n)
        chunks.append(text[start:end])
        if end == n:
            break
        start = max(0, end - overlap)
    return chunks
