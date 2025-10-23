"""
PDF text extraction utility
Extracts text from PDF files page by page
"""
import io
from typing import List, Tuple

try:
    import PyPDF2
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False


def extract_pdf_pages(pdf_file) -> List[Tuple[int, str]]:
    """
    Extract text from PDF file, page by page.
    
    Args:
        pdf_file: File object or bytes of PDF
        
    Returns:
        List of tuples: (page_number, text_content)
    """
    pages = []
    
    # Try PyMuPDF first (better text extraction)
    if HAS_PYMUPDF:
        try:
            if isinstance(pdf_file, bytes):
                doc = fitz.open(stream=pdf_file, filetype="pdf")
            elif hasattr(pdf_file, 'read'):
                doc = fitz.open(stream=pdf_file.read(), filetype="pdf")
            else:
                doc = fitz.open(pdf_file)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                pages.append((page_num + 1, text))
            
            doc.close()
            return pages
        except Exception as e:
            print(f"PyMuPDF extraction failed: {e}")
    
    # Fallback to PyPDF2
    if HAS_PYPDF2:
        try:
            if isinstance(pdf_file, bytes):
                pdf_file = io.BytesIO(pdf_file)
            
            reader = PyPDF2.PdfReader(pdf_file)
            for page_num in range(len(reader.pages)):
                page = reader.pages[page_num]
                text = page.extract_text()
                pages.append((page_num + 1, text))
            
            return pages
        except Exception as e:
            print(f"PyPDF2 extraction failed: {e}")
    
    # No PDF library available
    raise ImportError(
        "No PDF extraction library available. "
        "Install PyMuPDF: pip install pymupdf  OR  "
        "Install PyPDF2: pip install PyPDF2"
    )


def extract_pdf_text(pdf_file) -> str:
    """
    Extract all text from PDF as a single string.
    
    Args:
        pdf_file: File object or bytes of PDF
        
    Returns:
        Full text content
    """
    pages = extract_pdf_pages(pdf_file)
    return "\n\n".join(text for _, text in pages)

