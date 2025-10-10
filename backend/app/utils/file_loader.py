import os
from typing import Tuple
from pdfminer.high_level import extract_text
import fitz  # PyMuPDF for fallback
from typing import BinaryIO, List

def load_pdf_pdfminer(path: str) -> str:
    """Load PDF using pdfminer"""
    try:
        return extract_text(path) or ""
    except Exception:
        return ""

def load_pdf_pymupdf(path: str) -> str:
    """Load PDF using PyMuPDF as fallback"""
    try:
        doc = fitz.open(path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception:
        return ""

def load_pdf(path: str) -> str:
    """Load PDF with fallback options"""
    # Try pdfminer first, fallback to PyMuPDF
    text = load_pdf_pdfminer(path)
    if not text.strip():
        text = load_pdf_pymupdf(path)
    return text

def load_txt(path: str) -> str:
    """Load text file"""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception:
        return ""

def load_any(path: str) -> Tuple[str, str]:
    """Load any supported file type"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return "pdf", load_pdf(path)
    if ext in (".txt",):
        return "txt", load_txt(path)
    raise ValueError(f"Unsupported file type: {ext}")

# Legacy functions for backward compatibility
def extract_pdf_pages(buf: BinaryIO) -> List[Tuple[int, str]]:
    """Extract PDF pages from buffer (legacy function)"""
    try:
        data = buf.read()
        doc = fitz.open(stream=data, filetype='pdf')
        pages = []
        for i, page in enumerate(doc, start=1):
            pages.append((i, page.get_text('text')))
        doc.close()
        return pages
    except Exception:
        return []
