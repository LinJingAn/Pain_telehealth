import re

RED_PATTERNS = [
    r"perda de controle intestinal|incontinência|incontinencia fecal|perda de controle da bexiga",
    r"fraqueza progressiva|paralisia|perda de força nas pernas|formigamento intenso",
    r"febre alta persistente|febre acima de 38|febre que não passa",
    r"dor intensa após trauma recente|dor após queda|dor após acidente",
    r"dor no peito com falta de ar|dor torácica|aperto no peito",
    r"perda de peso inexplicada|emagrecimento rápido|perda de apetite severa",
    r"dormência na região genital|dormência em sela|anestesia em sela",
    # English patterns for fallback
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
