from typing import Dict
from app.services.scoring_service import rules_scoring
from app.services.red_flags import detect_red_flags

def mvi_gate(answers: Dict) -> bool:
    return all(k in answers for k in ("location", "intensity", "duration_months"))

def evaluate_clinical_logic(answers: Dict) -> Dict:
    return {
        "scores": rules_scoring(answers),
        "red_flags": detect_red_flags(answers),
        "mvi_ok": mvi_gate(answers)
    }