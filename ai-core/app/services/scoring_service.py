from typing import Dict

def rules_scoring(answers: Dict) -> Dict:
    total = 0.0
    details = {}
    signals = {
        "duration_gt_3m": 1.0 if answers.get("duration_months", 0) >= 3 else 0.0,
        "intensity_high": 1.0 if answers.get("intensity", 0) >= 7 else 0.0,
    }
    for k, v in signals.items():
        details[k] = v
        total += v
    details["total"] = total
    return details