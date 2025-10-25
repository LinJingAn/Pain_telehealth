from typing import List


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
    separator: str = "\n"
) -> List[str]:
    try:
        chunk_size = int(chunk_size)
        overlap = int(overlap)
    except Exception:
        chunk_size = 500
        overlap = 50

    if not text or not text.strip():
        return []
    
    text = text.strip()
    
    if len(text) <= chunk_size:
        return [text]
    
    chunks: List[str] = []
    start = 0
    
    while start < len(text):
        end = min(start + chunk_size, len(text))
        
        if end < len(text):
            search_start = end - int(chunk_size * 0.2)
            search_end = end
            
            last_sep = text.rfind(separator, search_start, search_end)
            
            if last_sep != -1:
                end = last_sep + 1
        
        chunk = text[start:end].strip()
        
        if chunk:
            chunks.append(chunk)
        
        if end >= len(text):
            break

        start = max(end - overlap, 0)
        if start >= end:
            start = end
    
    return chunks


def chunk_by_sentences(
    text: str,
    max_chunk_size: int = 500,
    overlap_sentences: int = 1
) -> List[str]:
    try:
        max_chunk_size = int(max_chunk_size)
        overlap_sentences = int(overlap_sentences)
    except Exception:
        max_chunk_size = 500
        overlap_sentences = 1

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
        
        if current_size + sentence_size > max_chunk_size and current_chunk:
            chunks.append(' '.join(current_chunk))
            
            if overlap_sentences > 0:
                current_chunk = current_chunk[-overlap_sentences:]
                current_size = sum(len(s) for s in current_chunk)
            else:
                current_chunk = []
                current_size = 0
        
        current_chunk.append(sentence)
        current_size += sentence_size
    
    if current_chunk:
        chunks.append(' '.join(current_chunk))
    
    return chunks


def chunk_by_paragraphs(
    text: str,
    max_chunk_size: int = 1000,
    overlap: int = 100
) -> List[str]:
    try:
        max_chunk_size = int(max_chunk_size)
        overlap = int(overlap)
    except Exception:
        max_chunk_size = 1000
        overlap = 100

    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    
    if not paragraphs:
        return []
    
    chunks = []
    current_chunk = []
    current_size = 0
    
    for paragraph in paragraphs:
        para_size = len(paragraph)
        
        if para_size > max_chunk_size:
            if current_chunk:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = []
                current_size = 0
            
            para_chunks = chunk_text(paragraph, max_chunk_size, overlap)
            chunks.extend(para_chunks)
            continue
        
        if current_size + para_size > max_chunk_size and current_chunk:
            chunks.append('\n\n'.join(current_chunk))
            current_chunk = []
            current_size = 0
        
        current_chunk.append(paragraph)
        current_size += para_size
    
    if current_chunk:
        chunks.append('\n\n'.join(current_chunk))
    
    return chunks

