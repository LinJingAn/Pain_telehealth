import fitz
from typing import BinaryIO, List, Tuple

def extract_pdf_pages(buf:BinaryIO)->List[Tuple[int,str]]:
    data=buf.read()
    doc=fitz.open(stream=data,filetype='pdf')
    pages=[]
    for i,page in enumerate(doc,start=1):
        pages.append((i,page.get_text('text')))
    return pages
