from typing import Dict

def detect_red_flags(answers: Dict) -> Dict:
    flags = []
    if answers.get("sudden_neurological_deficit"):
        flags.append("neurological_deficit")
    if answers.get("unexplained_weight_loss"):
        flags.append("weight_loss")
    return {
        "has_red_flags": bool(flags),
        "flags": flags,
        "message": "Urgent clinical evaluation recommended." if flags else ""
    }