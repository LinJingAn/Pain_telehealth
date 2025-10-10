import re

RED_PATTERNS = [
    r"loss of bowel control|incontinence",
    r"progressive weakness|paralysis",
    r"persistent high fever",
    r"intense pain after recent trauma",
    r"chest pain with shortness of breath",
]

def detect_red_flags(text: str):
    """Detect red flags in text input"""
    flags = []
    for pat in RED_PATTERNS:
        if re.search(pat, text, re.I):
            flags.append(pat)
    return {"has_red_flags": bool(flags), "matches": flags}
