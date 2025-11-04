from typing import Dict, Any, Optional, Tuple


def detect_pain_intent(text: str) -> bool:
    """Detect if user message mentions pain-related keywords"""
    text_lower = text.lower()
    
    pain_keywords = [
        "pain", "hurt", "hurting", "ache", "aching", "sore", "suffering",
        "discomfort", "uncomfortable", "throbbing", "burning", "sharp",
        "pulsing", "can't stand", "unbearable", "terrible", "medicine",
        "medication", "painkiller",
    ]
    
    return any(keyword in text_lower for keyword in pain_keywords)


def detect_pain_location(text: str) -> Optional[str]:
    """Detect body location mentioned in user message"""
    text_lower = text.lower()

    locations = {
        "head": ["head", "skull", "forehead", "migraine", "temple", "neck"],
        "back": ["back", "spine", "lumbar", "cervical", "thoracic", "shoulder"],
        "abdomen": ["abdomen", "stomach", "intestine", "belly"],
        "joints": ["knee", "elbow", "joint", "wrist", "ankle", "hip"],
    }

    for location, keywords in locations.items():
        if any(keyword in text_lower for keyword in keywords):
            return location

    return "general"


def detect_pain_quality(text: str) -> list[str]:
    """Detect pain quality descriptors (sharp, burning, etc.)"""
    text_lower = text.lower()

    qualities = {
        "sharp": ["sharp", "stabbing"],
        "burning": ["burning"],
        "throbbing": ["throbbing", "pulsing"],
        "pressing": ["pressure", "heavy", "tight"],
        "radiating": ["radiating", "spreading"],
    }

    return [quality for quality, keywords in qualities.items() if any(kw in text_lower for kw in keywords)]


def get_empathy_response(language: str = "pt") -> str:
    """Generate empathetic response to pain mention"""
    return "I understand. I'm sorry that you're in pain. Let me help you now."


def get_location_question(language: str = "pt") -> str:
    """Ask about pain location"""
    return "Where exactly do you feel the pain?"


def get_quality_question(language: str = "pt") -> str:
    """Ask about pain quality/characteristics"""
    return "How would you describe this pain — is it sharp, pressing, burning, or heavy?"


def get_associated_symptoms_question(pain_type: str, language: str = "pt") -> str:
    """Ask about associated symptoms based on pain location"""
    questions = {
        "head": "Do you also feel nausea, dizziness, or sensitivity to light?",
        "back": "Does the pain radiate to your legs or do you feel tingling?",
        "abdomen": "Do you have nausea, vomiting, or changes in bowel movements?",
        "general": "Do you feel other symptoms along with the pain?",
    }
    return questions.get(pain_type, questions["general"])


def get_helpful_response(pain_type: str, pain_qualities: list[str], language: str = "pt") -> str:
    """Generate helpful response based on pain type (NOT USED - kept for compatibility)"""
    responses = {
        "head": "It sounds like a tension headache. Try to relax your neck and shoulders, stay hydrated, and get some rest.",
        "back": "Back pain can be relieved with gentle stretching and proper posture. Avoid staying in the same position for too long and consider applying warm compresses.",
        "abdomen": "Abdominal pain can have many causes. It's important to note if there's a fever, vomiting, or blood in the stool.",
        "joints": "Joint pain can improve with gentle movements and alternating rest. Avoid excessive strain and consider applying ice if there's swelling.",
        "general": "The pain you're feeling can have different origins. Let's better understand your situation so I can help you appropriately.",
    }
    return responses.get(pain_type, responses["general"])


def get_pain_type_clarification_question(language: str = "pt") -> str:
    """Ask if pain is new or ongoing"""
    return "Is this pain new or have you been living with it for some time?"


def get_duration_question(language: str = "pt") -> str:
    """Ask about pain duration"""
    return "How long have you been experiencing this pain?"


def process_module_1(
    user_message: str, conversation_state: Dict[str, Any], language: str = "pt"
) -> Tuple[str, Dict[str, Any]]:
    """Process Module 1: Initial empathy and pain detection (NOT USED - AI handles this now)"""
    has_pain = detect_pain_intent(user_message)

    if not has_pain:
        greeting = "Hello! I'm here to help you understand and manage your pain. How are you feeling today?"
        return greeting, conversation_state

    response_parts = []
    if not conversation_state.get("empathy_shown"):
        response_parts.append(get_empathy_response(language))
        conversation_state["empathy_shown"] = True

    pain_location = detect_pain_location(user_message)
    conversation_state["pain_type"] = pain_location

    pain_type_q = get_pain_type_clarification_question(language)
    response_parts.append(pain_type_q)
    conversation_state["last_question"] = "pain_type_clarification"

    return "\n\n".join(response_parts), conversation_state
