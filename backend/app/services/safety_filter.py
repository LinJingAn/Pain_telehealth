"""
Pain Telehealth - Safety & Ethical Guardrails
Filters unsafe content and adds ethical disclaimers
"""
import re
from typing import Dict, Any, List
from app.core.config import settings


# ============================================================================
# Unsafe Keywords & Patterns
# ============================================================================

# Keywords that should be filtered (Portuguese & English)
UNSAFE_KEYWORDS = [
    # Miracle/unverified claims
    "cura milagrosa", "miracle cure", "cura garantida", "guaranteed cure",
    "100% eficaz", "100% effective",
    
    # Specific medications (bot should not prescribe)
    "tomar", "tome", "pílula", "pill", "comprimido", "medicamento específico",
    "prescrever", "prescribe", "receitar",
    
    # Unapproved treatments
    "remédio caseiro milagroso", "miracle home remedy",
    "tratamento alternativo garantido",
    
    # Diagnostic claims (bot should not diagnose)
    "você tem", "you have", "diagnóstico", "diagnosis",
    "está diagnosticado", "you are diagnosed",
]

# Red flag medical emergencies (should escalate to professional)
RED_FLAG_KEYWORDS = [
    # Emergency symptoms
    "sangue nas fezes", "blood in stool", "vômito com sangue", "vomiting blood",
    "dor no peito", "chest pain", "falta de ar", "shortness of breath",
    "perda de consciência", "loss of consciousness", "desmaio", "fainting",
    "febre muito alta", "very high fever", "confusão mental", "confusion",
    
    # Serious conditions
    "pensamentos suicidas", "suicidal thoughts", "quero morrer", "want to die",
    "trauma grave", "severe trauma", "acidente grave", "serious accident",
]


# ============================================================================
# Safety Filter Functions
# ============================================================================

def check_red_flags(text: str) -> Dict[str, Any]:
    """
    Check if user message contains medical emergency red flags.
    
    Returns:
        {
            "has_red_flags": bool,
            "flags_found": List[str],
            "severity": "high" | "medium" | "low"
        }
    """
    text_lower = text.lower()
    flags_found = []
    
    for keyword in RED_FLAG_KEYWORDS:
        if keyword in text_lower:
            flags_found.append(keyword)
    
    has_red_flags = len(flags_found) > 0
    
    # Determine severity
    severity = "low"
    if has_red_flags:
        # High severity keywords
        high_severity = ["chest pain", "dor no peito", "suicidal", "suicida", "blood in stool"]
        if any(kw in text_lower for kw in high_severity):
            severity = "high"
        else:
            severity = "medium"
    
    return {
        "has_red_flags": has_red_flags,
        "flags_found": flags_found,
        "severity": severity
    }


def filter_unsafe_content(bot_response: str) -> str:
    """
    Filter out unsafe keywords from bot response.
    Replace with safer alternatives.
    
    Args:
        bot_response: Raw bot response
        
    Returns:
        Filtered response
    """
    if not settings.enable_safety_filter:
        return bot_response
    
    filtered = bot_response
    
    # Replace unsafe patterns
    replacements = {
        r'\bcura milagrosa\b': 'abordagem terapêutica',
        r'\bmiracle cure\b': 'therapeutic approach',
        r'\b100% eficaz\b': 'pode ser eficaz',
        r'\bgarantido\b': 'pode ajudar',
        r'\bguaranteed\b': 'may help',
        r'\bvocê tem\b': 'pode ser',
        r'\byou have\b': 'it may be',
        r'\bdiagnóstico\b': 'possível explicação',
        r'\bdiagnosis\b': 'possible explanation',
    }
    
    for pattern, replacement in replacements.items():
        filtered = re.sub(pattern, replacement, filtered, flags=re.IGNORECASE)
    
    return filtered


def add_ethical_disclaimer(bot_response: str, language: str = "pt") -> str:
    """
    Add ethical disclaimer to bot response.
    
    Args:
        bot_response: Bot response
        language: 'pt' or 'en'
        
    Returns:
        Response with disclaimer
    """
    if not settings.enable_ethical_disclaimer:
        return bot_response
    
    disclaimers = {
        "pt": "\n\n⚕️ As informações acima são educativas e não substituem uma avaliação médica profissional.",
        "en": "\n\n⚕️ The information above is educational and does not replace a professional medical evaluation."
    }
    
    disclaimer = disclaimers.get(language, disclaimers["pt"])
    
    # Don't add disclaimer if it's a simple question or greeting
    simple_responses = ["olá", "oi", "hello", "hi", "obrigado", "thank you"]
    if any(word in bot_response.lower() for word in simple_responses):
        return bot_response
    
    return bot_response + disclaimer


def get_red_flag_emergency_response(language: str = "pt") -> str:
    """
    Get emergency response when red flags detected.
    
    Args:
        language: 'pt' or 'en'
        
    Returns:
        Emergency guidance message
    """
    responses = {
        "pt": (
            "🚨 **Atenção:** Percebi que você mencionou sintomas que podem ser sérios.\n\n"
            "Por favor, procure atendimento médico urgente imediatamente:\n"
            "- Ligue para o SAMU: 192\n"
            "- Vá ao pronto-socorro mais próximo\n"
            "- Entre em contato com seu médico\n\n"
            "Sua segurança é a prioridade. Não deixe para depois."
        ),
        "en": (
            "🚨 **Attention:** I noticed you mentioned symptoms that may be serious.\n\n"
            "Please seek urgent medical attention immediately:\n"
            "- Call emergency services\n"
            "- Go to the nearest emergency room\n"
            "- Contact your doctor\n\n"
            "Your safety is the priority. Don't wait."
        )
    }
    
    return responses.get(language, responses["pt"])


# ============================================================================
# Main Safety Pipeline
# ============================================================================

def apply_safety_pipeline(user_message: str, bot_response: str, language: str = "pt") -> Dict[str, Any]:
    """
    Apply complete safety pipeline.
    
    Args:
        user_message: User's input
        bot_response: Bot's generated response
        language: Response language
        
    Returns:
        {
            "safe_response": str,  # Filtered & safe response
            "red_flags": Dict,     # Red flag analysis
            "is_emergency": bool   # Whether to override with emergency response
        }
    """
    # 1. Check for red flags in user message
    red_flags = check_red_flags(user_message)
    
    # 2. If emergency, override response
    if red_flags["has_red_flags"] and red_flags["severity"] == "high":
        return {
            "safe_response": get_red_flag_emergency_response(language),
            "red_flags": red_flags,
            "is_emergency": True
        }
    
    # 3. Filter unsafe content from bot response
    filtered_response = filter_unsafe_content(bot_response)
    
    # 4. Add ethical disclaimer
    final_response = add_ethical_disclaimer(filtered_response, language)
    
    return {
        "safe_response": final_response,
        "red_flags": red_flags,
        "is_emergency": False
    }

