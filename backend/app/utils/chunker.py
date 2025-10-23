"""
Text chunking utility
Splits text into overlapping chunks for embedding
"""
from typing import List


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
    separator: str = "\n"
) -> List[str]:
    """
    Split text into overlapping chunks.
    
    Args:
        text: Text to chunk
        chunk_size: Target size of each chunk (in characters)
        overlap: Number of characters to overlap between chunks
        separator: Separator to use for splitting (default: newline)
        
    Returns:
        List of text chunks
    """
    # Coerce types to avoid comparison errors when env provides strings
    try:
        chunk_size = int(chunk_size)
        overlap = int(overlap)
    except Exception:
        chunk_size = 500
        overlap = 50

    if not text or not text.strip():
        return []
    
    # Clean text
    text = text.strip()
    
    # If text is smaller than chunk size, return as single chunk
    if len(text) <= chunk_size:
        return [text]
    
    chunks: List[str] = []
    start = 0
    
    while start < len(text):
        # Calculate end position
        end = min(start + chunk_size, len(text))
        
        # If we're not at the end, try to break at a separator
        if end < len(text):
            # Look for separator within the last 20% of the chunk
            search_start = end - int(chunk_size * 0.2)
            search_end = end
            
            # Find the last separator in the search range
            last_sep = text.rfind(separator, search_start, search_end)
            
            if last_sep != -1:
                end = last_sep + 1  # Include the separator
        
        # Extract chunk
        chunk = text[start:end].strip()
        
        if chunk:
            chunks.append(chunk)
        
        # If we've reached the end, stop
        if end >= len(text):
            break

        # Move start position (with overlap)
        start = max(end - overlap, 0)
        if start >= end:
            start = end
    
    return chunks


def chunk_by_sentences(
    text: str,
    max_chunk_size: int = 500,
    overlap_sentences: int = 1
) -> List[str]:
    """
    Split text into chunks by sentences.
    
    Args:
        text: Text to chunk
        max_chunk_size: Maximum size of each chunk
        overlap_sentences: Number of sentences to overlap
        
    Returns:
        List of text chunks
    """
    # Coerce types
    try:
        max_chunk_size = int(max_chunk_size)
        overlap_sentences = int(overlap_sentences)
    except Exception:
        max_chunk_size = 500
        overlap_sentences = 1

    # Simple sentence splitting (can be improved with NLP library)
    sentences = []
    for delimiter in ['. ', '! ', '? ', '.\n', '!\n', '?\n']:
        text = text.replace(delimiter, delimiter + '|SENT|')
    
    raw_sentences = text.split('|SENT|')
    sentences = [s.strip() for s in raw_sentences if s.strip()]
    
    if not sentences:
        return []
    
    chunks = []
    current_chunk = []
    current_size = 0
    
    for i, sentence in enumerate(sentences):
        sentence_size = len(sentence)
        
        # If adding this sentence exceeds max size, save current chunk
        if current_size + sentence_size > max_chunk_size and current_chunk:
            chunks.append(' '.join(current_chunk))
            
            # Start new chunk with overlap
            if overlap_sentences > 0:
                current_chunk = current_chunk[-overlap_sentences:]
                current_size = sum(len(s) for s in current_chunk)
            else:
                current_chunk = []
                current_size = 0
        
        # Add sentence to current chunk
        current_chunk.append(sentence)
        current_size += sentence_size
    
    # Add final chunk
    if current_chunk:
        chunks.append(' '.join(current_chunk))
    
    return chunks


def chunk_by_paragraphs(
    text: str,
    max_chunk_size: int = 1000,
    overlap: int = 100
) -> List[str]:
    """
    Split text into chunks by paragraphs.
    
    Args:
        text: Text to chunk
        max_chunk_size: Maximum size of each chunk
        overlap: Number of characters to overlap
        
    Returns:
        List of text chunks
    """
    # Coerce types
    try:
        max_chunk_size = int(max_chunk_size)
        overlap = int(overlap)
    except Exception:
        max_chunk_size = 1000
        overlap = 100

    # Split by double newline (paragraphs)
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    if not paragraphs:
        return []
    
    chunks = []
    current_chunk = []
    current_size = 0
    
    for paragraph in paragraphs:
        para_size = len(paragraph)
        
        # If single paragraph exceeds max size, chunk it separately
        if para_size > max_chunk_size:
            # Save current chunk first
            if current_chunk:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = []
                current_size = 0
            
            # Chunk the large paragraph
            para_chunks = chunk_text(paragraph, max_chunk_size, overlap)
            chunks.extend(para_chunks)
            continue
        
        # If adding this paragraph exceeds max size, save current chunk
        if current_size + para_size > max_chunk_size and current_chunk:
            chunks.append('\n\n'.join(current_chunk))
            current_chunk = []
            current_size = 0
        
        # Add paragraph to current chunk
        current_chunk.append(paragraph)
        current_size += para_size
    
    # Add final chunk
    if current_chunk:
        chunks.append('\n\n'.join(current_chunk))
    
    return chunks

