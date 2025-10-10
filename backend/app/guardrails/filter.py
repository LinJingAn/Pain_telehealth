from typing import Tuple
from app.core.config import settings

def violates_negative_keywords(text:str)->Tuple[bool,str]:
    lowered=text.lower()
    for kw in settings.negative_keywords_list:
        if kw and kw in lowered:
            return True, kw
    return False, ''

def append_disclaimer(text:str)->str:
    disc=settings.DISCLAIMER.strip()
    if not disc:
        return text
    if disc.lower() in text.lower():
        return text
    return text.rstrip()+"\n\n"+disc+"\n"
