"""
Pain Telehealth - Module 2: Duration & Conversion to Pain Profile

Client Requirements:
1. Determine pain duration
2. Ask chronicity filter question (>3 months + interferes with daily life?)
3. Chronic path (YES): Validate, explain, propose Pain Profile
4. Acute path (NO): Reassure, brief advice, suggest doctor
5. NO dead ends - always end with contextual follow-up
"""
import re
from typing import Dict, Any, Optional, Tuple


# ============================================================================
# Duration Extraction
# ============================================================================

def extract_duration_months(text: str) -> Optional[int]:
    """
    Extract duration in months from user text.
    
    Examples:
        "3 month" -> 3
        "6 meses" -> 6
        "2 years" -> 24
        "1 ano" -> 12
        "three months" -> 3
        
    Returns:
        Duration in months, or None if not found
    """
    if not text:
        return None
    
    text_lower = text.lower()
    
    # Numeric months: "3 month", "6 meses"
    match = re.search(r'\b(\d+)\s*(month|months|mes|meses)\b', text_lower, re.I)
    if match:
        return int(match.group(1))
    
    # Numeric years: "2 year", "1 ano" (convert to months)
    match = re.search(r'\b(\d+)\s*(year|years|ano|anos)\b', text_lower, re.I)
    if match:
        return int(match.group(1)) * 12
    
    # Word numbers
    word_numbers = {
        'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
        'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'twelve': 12,
        'um': 1, 'dois': 2, 'três': 3, 'quatro': 4, 'cinco': 5, 'seis': 6,
        'sete': 7, 'oito': 8, 'nove': 9, 'dez': 10, 'doze': 12
    }
    
    for word, num in word_numbers.items():
        # "three months", "três meses"
        if re.search(rf'\b{word}\s*(month|months|mes|meses)\b', text_lower, re.I):
            return num
        # "two years", "dois anos"
        if re.search(rf'\b{word}\s*(year|years|ano|anos)\b', text_lower, re.I):
            return num * 12
    
    return None


def is_chronic_duration(duration_months: Optional[int]) -> bool:
    """
    Check if duration indicates chronic pain (>= 3 months).
    
    Args:
        duration_months: Duration in months
        
    Returns:
        True if chronic (>= 3 months)
    """
    return duration_months is not None and duration_months >= 3


# ============================================================================
# Pain Type Detection (New/Acute vs Ongoing/Chronic)
# ============================================================================

def indicates_new_pain(text: str) -> bool:
    """
    Detect if user indicates pain is NEW/RECENT (acute).
    
    Examples:
        "nova", "new", "recente", "recent", "começou agora", "just started"
        "desde ontem", "since yesterday", "alguns dias", "few days"
    """
    if not text:
        return False
    
    text_lower = text.lower().strip()
    
    # Direct new/recent indicators
    new_keywords = [
        'nova', 'novo', 'new', 'recente', 'recent', 'recém',
        'começou', 'started', 'surgiu', 'apareceu',
        'desde ontem', 'yesterday', 'hoje', 'today',
        'alguns dias', 'few days', 'dias atrás', 'days ago',
        'semana passada', 'last week', 'essa semana', 'this week'
    ]
    
    return any(keyword in text_lower for keyword in new_keywords)


def indicates_ongoing_pain(text: str) -> bool:
    """
    Detect if user indicates pain is ONGOING/LONG-TERM (potentially chronic).
    
    Examples:
        "há algum tempo", "for a while", "já faz tempo", "long time"
        "sempre", "sempre tenho", "crônica", "chronic"
    """
    if not text:
        return False
    
    text_lower = text.lower().strip()
    
    # Direct ongoing/chronic indicators
    ongoing_keywords = [
        'algum tempo', 'tempo', 'while', 'faz tempo', 'long',
        'sempre', 'sempre tenho', 'always',
        'crônica', 'crônico', 'chronic',
        'persiste', 'persistente', 'persistent',
        'convivo', 'vivo com', 'living with',
        'já', 'há', 'meses', 'months', 'anos', 'years'
    ]
    
    return any(keyword in text_lower for keyword in ongoing_keywords)


# ============================================================================
# Yes/No Detection (for chronicity filter question)
# ============================================================================

def said_yes(text: str) -> bool:
    """
    Detect affirmative response (YES).
    
    Examples:
        "sim", "yes", "sim, interfere", "yeah", "yep"
    """
    if not text:
        return False
    
    text_lower = text.lower().strip()
    
    # Short affirmative
    if text_lower in ['sim', 'yes', 'yeah', 'yep', 'yup', 'ok', 'okay', 's', 'y']:
        return True
    
    # Contained affirmative (in longer sentences)
    affirmative_keywords = [
        'sim', 'yes', 'claro', 'certamente', 'com certeza',
        'definitivamente', 'definitely', 'absolutely', 'sure',
        'interfere', 'atrapalha', 'impede'
    ]
    
    return any(keyword in text_lower for keyword in affirmative_keywords)


def said_no(text: str) -> bool:
    """
    Detect negative response (NO).
    
    Examples:
        "não", "no", "nao", "nope", "não interfere", "não atrapalha muito"
    """
    if not text:
        return False
    
    text_lower = text.lower().strip()
    
    # Short negative
    if text_lower in ['não', 'nao', 'no', 'nope', 'nah', 'n']:
        return True
    
    # Check if starts with negative words
    if text_lower.startswith('não') or text_lower.startswith('nao') or text_lower.startswith('no '):
        return True
    
    # Contained negative (in longer sentences)
    negative_keywords = [
        'não', 'nao', 'no', 'nope', 'negativo', 'negative',
        'não interfere', 'não atrapalha', 'doesn\'t interfere',
        'nao interfere', 'nao atrapalha'
    ]
    
    return any(keyword in text_lower for keyword in negative_keywords)


# ============================================================================
# Chronicity Filter Question
# ============================================================================

def get_chronicity_filter_question(language: str = "pt") -> str:
    """
    Get the chronicity filter question.
    As per client: "Has this pain lasted for more than 3 months and interfered with daily activities?"
    
    Args:
        language: 'pt' or 'en'
        
    Returns:
        Chronicity filter question
    """
    questions = {
        "pt": "Essa dor dura há mais de 3 meses e atrapalha suas atividades diárias? Responda SIM ou NÃO.",
        "en": "Has this pain lasted for more than 3 months and interfered with your daily activities? Answer YES or NO."
    }
    return questions.get(language, questions["pt"])


# ============================================================================
# Chronic Pain Path (YES Response)
# ============================================================================

def get_chronic_confirmation_response(language: str = "pt") -> str:
    """
    Response for chronic pain confirmation (when user says YES).
    
    Client requirements:
    - Validate user's experience empathetically
    - Explain it's chronic
    - Propose Pain Profile as solution
    - Make it compelling and clear benefit
    
    Args:
        language: 'pt' or 'en'
    """
    responses = {
        "pt": (
            "Entendo. Dor que persiste por mais de 3 meses e interfere nas suas atividades é considerada crônica.\n\n"
            "A boa notícia é que existe um processo estruturado para entender as causas e aprender a controlá-la. "
            "O **Perfil da Dor** é o primeiro passo — um questionário rápido que vai mapear os fatores que mantêm sua dor e criar um plano personalizado de autogestão.\n\n"
            "Gostaria de começar seu Perfil da Dor agora? Leva apenas alguns minutos e pode fazer muita diferença."
        ),
        "en": (
            "I understand. Pain that persists for more than 3 months and interferes with your activities is considered chronic.\n\n"
            "The good news is there's a structured process to understand the causes and learn to control it. "
            "The **Pain Profile** is the first step — a quick questionnaire that will map the factors maintaining your pain and create a personalized self-management plan.\n\n"
            "Would you like to start your Pain Profile now? It only takes a few minutes and can make a big difference."
        )
    }
    return responses.get(language, responses["pt"])


# ============================================================================
# Acute Pain Path (NO Response / New Pain Indicated)
# ============================================================================

def get_acute_pain_referral(pain_type: str, language: str = "pt") -> str:
    """
    Response for ACUTE PAIN - immediate referral to doctor.
    Used when user indicates pain is NEW/RECENT.
    
    Client requirements:
    - Be empathetic but clear
    - Recommend doctor visit
    - Explain why (acute needs different treatment)
    - Provide brief self-care tips while waiting
    
    Args:
        pain_type: Type of pain detected ('head', 'back', 'abdomen', etc.)
        language: 'pt' or 'en'
    """
    # Generic response for all pain types
    responses = {
        "pt": (
            "Entendo. Como essa dor é recente, o ideal é consultar um médico para avaliar a causa e receber o tratamento adequado.\n\n"
            "Enquanto você não consegue agendar uma consulta, algumas dicas podem ajudar: "
            "descanse, evite esforços excessivos e, se necessário, aplique compressas na área afetada.\n\n"
            "Espero que você se sinta melhor em breve! Se a dor piorar ou surgirem outros sintomas, procure atendimento médico urgente."
        ),
        "en": (
            "I understand. Since this pain is recent, it's best to see a doctor to assess the cause and receive proper treatment.\n\n"
            "While you can't schedule an appointment yet, some tips may help: "
            "rest, avoid excessive strain, and if needed, apply compresses to the affected area.\n\n"
            "I hope you feel better soon! If the pain worsens or other symptoms appear, seek urgent medical care."
        )
    }
    
    return responses.get(language, responses["pt"])


def get_acute_guidance_response(language: str = "pt") -> str:
    """
    Response for acute pain (when user says NO to chronicity filter).
    
    Client requirements:
    - Reassure
    - Brief practical advice
    - Suggest doctor visit for faster treatment
    - Offer tips while waiting
    
    Args:
        language: 'pt' or 'en'
    """
    responses = {
        "pt": (
            "Ok, parece que sua dor é mais recente — provavelmente aguda.\n\n"
            "Nesse caso, uma consulta médica deve ajudar a resolver o problema mais rapidamente. "
            "Enquanto isso, algumas dicas podem aliviar: descanse a área afetada, evite esforços excessivos e aplique compressas (quentes ou frias, dependendo do tipo de dor).\n\n"
            "Gostaria que eu te mostrasse algumas orientações que podem ajudar enquanto você agenda uma consulta?"
        ),
        "en": (
            "Okay, it sounds like your pain is more recent — probably acute.\n\n"
            "In this case, a medical appointment should help solve the issue more quickly. "
            "Meanwhile, some tips can help: rest the affected area, avoid excessive strain, and apply compresses (hot or cold, depending on the type of pain).\n\n"
            "Would you like me to show you some guidance that can help while you schedule an appointment?"
        )
    }
    return responses.get(language, responses["pt"])


# ============================================================================
# Duration Acknowledgment (when user mentions duration)
# ============================================================================

def get_duration_acknowledgment(duration_months: int, language: str = "pt") -> str:
    """
    Acknowledge the duration user mentioned.
    
    Args:
        duration_months: Duration in months
        language: 'pt' or 'en'
    """
    if duration_months >= 3:
        # Chronic indication
        responses = {
            "pt": f"Entendo. {duration_months} {'mes' if duration_months == 1 else 'meses'} é um tempo significativo.",
            "en": f"I understand. {duration_months} {'month' if duration_months == 1 else 'months'} is a significant time."
        }
    else:
        # Acute
        responses = {
            "pt": f"Entendo. {duration_months} {'mes' if duration_months == 1 else 'meses'} é relativamente recente.",
            "en": f"I understand. {duration_months} {'month' if duration_months == 1 else 'months'} is relatively recent."
        }
    
    return responses.get(language, responses["pt"])


# ============================================================================
# Module 2 Main Function
# ============================================================================

def process_module_2(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt"
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    """
    Process Module 2: Duration & Conversion to Pain Profile.
    
    Client Requirements:
    - FIRST: Handle pain type clarification (new vs ongoing)
    - Extract duration from user message
    - If duration >= 3 months detected, ask chronicity filter
    - If YES: Propose Pain Profile (compelling)
    - If NO: Acute guidance
    - NO dead ends - always contextual follow-up
    
    Args:
        user_message: User's message
        conversation_state: Current conversation state
        language: Response language
        
    Returns:
        (bot_response, updated_state, action)
        action can be: None, "open_pain_profile", "show_acute_tips", "acute_referral"
    """
    response_parts = []
    action = None
    
    # ===== STEP 0: Check if user answered pain type clarification =====
    if conversation_state.get("last_question") == "pain_type_clarification":
        # User just answered if pain is new or ongoing
        
        if indicates_new_pain(user_message):
            # ACUTE PAIN - Refer to doctor immediately
            conversation_state["chronicity_answer"] = "acute"
            pain_type = conversation_state.get("pain_type", "general")
            
            response = get_acute_pain_referral(pain_type, language)
            action = "acute_referral"
            
            return response, conversation_state, action
        
        elif indicates_ongoing_pain(user_message):
            # ONGOING PAIN - Ask for duration
            from app.services.module_1_empathy import get_duration_question
            
            response = get_duration_question(language)
            conversation_state["last_question"] = "duration"
            
            return response, conversation_state, None
    
    # ===== STEP 1: Check if user answered chronicity filter (YES/NO) =====
    if conversation_state.get("chronicity_asked"):
        # IMPORTANT: Check NO first, because NO responses may contain affirmative keywords
        # e.g., "Não, não atrapalha" contains "atrapalha" which is an affirmative keyword
        if said_no(user_message):
            # ACUTE PATH (NO)
            conversation_state["chronicity_answer"] = "no"
            
            response = get_acute_guidance_response(language)
            action = "show_acute_tips"
            
            return response, conversation_state, action
        
        elif said_yes(user_message):
            # CHRONIC PATH (YES)
            conversation_state["chronicity_answer"] = "yes"
            conversation_state["module"] = 3  # Move to engagement module
            
            response = get_chronic_confirmation_response(language)
            action = "open_pain_profile"  # Signal to frontend to open Pain Profile UI
            
            return response, conversation_state, action
    
    # ===== STEP 2: Extract duration from user message =====
    duration = extract_duration_months(user_message)
    
    if duration:
        # User mentioned a duration
        # Acknowledge it
        acknowledgment = get_duration_acknowledgment(duration, language)
        response_parts.append(acknowledgment)
    
    # ===== STEP 3: Decide if should ask chronicity filter =====
    should_ask_filter = False
    
    if not conversation_state.get("chronicity_asked"):
        # Haven't asked yet
        if duration and duration >= 3:
            # User mentioned >= 3 months
            should_ask_filter = True
        elif conversation_state.get("last_question") == "duration":
            # We just asked about duration, so ask filter next
            should_ask_filter = True
    
    if should_ask_filter:
        # Ask chronicity filter
        filter_question = get_chronicity_filter_question(language)
        response_parts.append(filter_question)
        
        conversation_state["chronicity_asked"] = True
        conversation_state["last_question"] = "chronicity_filter"
    else:
        # Generic follow-up (shouldn't normally reach here)
        followup = {
            "pt": "Pode me contar mais sobre como essa dor está afetando você?",
            "en": "Can you tell me more about how this pain is affecting you?"
        }
        response_parts.append(followup.get(language, followup["pt"]))
    
    final_response = "\n\n".join(response_parts)
    return final_response, conversation_state, action

