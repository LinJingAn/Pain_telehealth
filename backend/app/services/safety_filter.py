import re
from typing import Dict, Any
from app.core.config import settings

RED_FLAG_KEYWORDS = [
    "blood in stool",
    "vomiting blood",
    "chest pain",
    "shortness of breath",
    "loss of consciousness",
    "fainting",
    "very high fever",
    "confusion",
    "suicidal thoughts",
    "want to die",
    "severe trauma",
    "serious accident",
]


def check_red_flags(text: str) -> Dict[str, Any]:
    text_lower = text.lower()
    flags_found = []

    for keyword in RED_FLAG_KEYWORDS:
        if keyword in text_lower:
            flags_found.append(keyword)

    has_red_flags = len(flags_found) > 0

    severity = "low"
    if has_red_flags:
        high_severity = [
            "chest pain",
            "suicidal",
            "blood in stool",
        ]
        if any(kw in text_lower for kw in high_severity):
            severity = "high"
        else:
            severity = "medium"

    return {
        "has_red_flags": has_red_flags,
        "flags_found": flags_found,
        "severity": severity,
    }


def filter_unsafe_content(bot_response: str) -> str:
    if not settings.enable_safety_filter:
        return bot_response

    filtered = bot_response

    replacements = {
        r"\bmiracle cure\b": "therapeutic approach",
        r"\bguaranteed\b": "may help",
        r"\byou have\b": "it may be",
        r"\bdiagnosis\b": "possible explanation",
    }

    for pattern, replacement in replacements.items():
        filtered = re.sub(pattern, replacement, filtered, flags=re.IGNORECASE)

    return filtered


def add_ethical_disclaimer(bot_response: str, language: str = "pt") -> str:
    if not settings.enable_ethical_disclaimer:
        return bot_response

    disclaimer = "\n\n⚕️ The information above is educational and does not replace a professional medical evaluation."

    simple_responses = ["hello", "hi", "thank you"]
    if any(word in bot_response.lower() for word in simple_responses):
        return bot_response

    return bot_response


def get_red_flag_emergency_response(language: str = "pt") -> str:
    return (
        "🚨 **Attention:** I noticed you mentioned symptoms that may be serious.\n\n"
        "Please seek urgent medical attention immediately:\n"
        "- Call emergency services\n"
        "- Go to the nearest emergency room\n"
        "- Contact your doctor\n\n"
        "Your safety is the priority. Don't wait."
    )


def apply_safety_pipeline(
    user_message: str, bot_response: str, language: str = "pt"
) -> Dict[str, Any]:
    red_flags = check_red_flags(user_message)

    if red_flags["has_red_flags"] and red_flags["severity"] == "high":
        return {
            "safe_response": get_red_flag_emergency_response(language),
            "red_flags": red_flags,
            "is_emergency": True,
        }

    filtered_response = filter_unsafe_content(bot_response)

    final_response = add_ethical_disclaimer(filtered_response, language)

    return {
        "safe_response": final_response,
        "red_flags": red_flags,
        "is_emergency": False,
    }
