import re

def mvi_score_for_message(text: str) -> int:
    """Calculate MVI (Medical Validity Index) score for a message"""
    score = 0
    # Portuguese patterns
    if re.search(r"\b(dor|doendo|dolorido|machucado)\b", text, re.I):
        score += 2
    if re.search(r"\b(aguda|intensa|intenso|severa|severo|forte)\b", text, re.I):
        score += 2
    if re.search(r"\b(crônica|crônico|persistente|constante)\b", text, re.I):
        score += 3
    # English patterns (fallback)
    if re.search(r"\b(pain|ache|hurt)\b", text, re.I):
        score += 2
    if re.search(r"\b(acute|intense|severe)\b", text, re.I):
        score += 2
    if re.search(r"\b(chronic|persistent)\b", text, re.I):
        score += 3
    return min(score, 10)
