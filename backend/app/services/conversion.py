import re
from typing import Dict, Any, Optional, Tuple


def extract_duration_months(text: str) -> Optional[int]:
    """Extract pain duration in months from user message"""
    if not text:
        return None

    text_lower = text.lower()

    # Check for numeric months/years
    match = re.search(r"\b(\d+)\s*(month|months|mes|meses)\b", text_lower, re.I)
    if match:
        return int(match.group(1))

    match = re.search(r"\b(\d+)\s*(year|years|ano|anos)\b", text_lower, re.I)
    if match:
        return int(match.group(1)) * 12

    # Check for word numbers
    word_numbers = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
        "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12,
        "um": 1, "dois": 2, "três": 3, "quatro": 4, "cinco": 5, "seis": 6,
        "sete": 7, "oito": 8, "nove": 9, "dez": 10, "doze": 12,
    }

    for word, num in word_numbers.items():
        if re.search(rf"\b{word}\s*(month|months|mes|meses)\b", text_lower, re.I):
            return num
        if re.search(rf"\b{word}\s*(year|years|ano|anos)\b", text_lower, re.I):
            return num * 12

    return None


def is_chronic_duration(duration_months: Optional[int]) -> bool:
    """Check if duration qualifies as chronic (>= 3 months)"""
    return duration_months is not None and duration_months >= 3


def indicates_new_pain(text: str) -> bool:
    """Check if user indicates pain is new/recent"""
    if not text:
        return False

    new_keywords = [
        "nova", "novo", "new", "recente", "recent", "recém", "começou", "started",
        "surgiu", "apareceu", "desde ontem", "yesterday", "hoje", "today",
        "alguns dias", "few days", "dias atrás", "days ago", "semana passada",
        "last week", "essa semana", "this week",
    ]
    return any(keyword in text.lower() for keyword in new_keywords)


def indicates_ongoing_pain(text: str) -> bool:
    """Check if user indicates pain is ongoing/chronic"""
    if not text:
        return False

    ongoing_keywords = [
        "algum tempo", "tempo", "while", "faz tempo", "long", "sempre", "sempre tenho",
        "always", "crônica", "crônico", "chronic", "persiste", "persistente", "persistent",
        "convivo", "vivo com", "living with", "já", "há", "meses", "months", "anos", "years",
    ]
    return any(keyword in text.lower() for keyword in ongoing_keywords)


def said_yes(text: str) -> bool:
    """Detect affirmative response"""
    if not text:
        return False

    text_lower = text.lower().strip()
    
    if text_lower in ["sim", "yes", "yeah", "yep", "yup", "ok", "okay", "s", "y"]:
        return True

    affirmative_keywords = [
        "sim", "yes", "claro", "certamente", "com certeza", "definitivamente",
        "definitely", "absolutely", "sure", "interfere", "atrapalha", "impede",
    ]
    return any(keyword in text_lower for keyword in affirmative_keywords)


def said_no(text: str) -> bool:
    """Detect negative response"""
    if not text:
        return False

    text_lower = text.lower().strip()
    
    if text_lower in ["não", "nao", "no", "nope", "nah", "n"]:
        return True

    if text_lower.startswith(("não", "nao", "no ")):
        return True

    negative_keywords = [
        "não", "nao", "no", "nope", "negativo", "negative", "não interfere",
        "não atrapalha", "doesn't interfere", "nao interfere", "nao atrapalha",
    ]
    return any(keyword in text_lower for keyword in negative_keywords)


def get_chronicity_filter_question(language: str = "pt") -> str:
    """Ask if pain interferes with daily activities"""
    return {
        "pt": "Essa dor dura há mais de 3 meses e atrapalha suas atividades diárias? Responda SIM ou NÃO.",
        "en": "Has this pain lasted for more than 3 months and interfered with your daily activities? Answer YES or NO.",
    }.get(language, "Essa dor dura há mais de 3 meses e atrapalha suas atividades diárias? Responda SIM ou NÃO.")


def get_chronic_confirmation_response(language: str = "pt") -> str:
    """Generate response confirming chronic pain and offering Pain Profile"""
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
        ),
    }
    return responses.get(language, responses["pt"])


def get_acute_pain_referral(language: str = "pt") -> str:
    """Generate response for acute pain with doctor referral"""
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
        ),
    }
    return responses.get(language, responses["pt"])


def get_acute_guidance_response(language: str = "pt") -> str:
    """Generate response for non-interfering pain"""
    return {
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
        ),
    }.get(language, "Ok, parece que sua dor é mais recente — provavelmente aguda.")


def get_duration_acknowledgment(duration_months: int, language: str = "pt") -> str:
    """Acknowledge duration mentioned by user"""
    if duration_months >= 3:
        return {
            "pt": f"Entendo. {duration_months} {'mes' if duration_months == 1 else 'meses'} é um tempo significativo.",
            "en": f"I understand. {duration_months} {'month' if duration_months == 1 else 'months'} is a significant time.",
        }.get(language, f"Entendo. {duration_months} meses é um tempo significativo.")
    else:
        return {
            "pt": f"Entendo. {duration_months} {'mes' if duration_months == 1 else 'meses'} é relativamente recente.",
            "en": f"I understand. {duration_months} {'month' if duration_months == 1 else 'months'} is relatively recent.",
        }.get(language, f"Entendo. {duration_months} meses é relativamente recente.")


def process_module_2(
    user_message: str, conversation_state: Dict[str, Any], language: str = "pt"
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    """Process Module 2: Chronicity assessment logic"""
    response_parts = []
    action = None

    if conversation_state.get("last_question") == "pain_type_clarification":
        if indicates_new_pain(user_message):
            conversation_state["chronicity_answer"] = "acute"
            response = get_acute_pain_referral(language)
            action = "acute_referral"
            return response, conversation_state, action

        elif indicates_ongoing_pain(user_message):
            from app.services.empathy import get_duration_question
            response = get_duration_question(language)
            conversation_state["last_question"] = "duration"
            return response, conversation_state, None

    if conversation_state.get("chronicity_asked"):
        if said_no(user_message):
            conversation_state["chronicity_answer"] = "no"

            response = get_acute_guidance_response(language)
            action = "show_acute_tips"

            return response, conversation_state, action

        elif said_yes(user_message):
            conversation_state["chronicity_answer"] = "yes"
            conversation_state["module"] = 3

            response = get_chronic_confirmation_response(language)
            action = "open_pain_profile"

            return response, conversation_state, action

    duration = extract_duration_months(user_message)

    if duration:
        acknowledgment = get_duration_acknowledgment(duration, language)
        response_parts.append(acknowledgment)

    should_ask_filter = False

    if not conversation_state.get("chronicity_asked"):
        if duration and duration >= 3:
            should_ask_filter = True
        elif conversation_state.get("last_question") == "duration":
            should_ask_filter = True

    if should_ask_filter:
        filter_question = get_chronicity_filter_question(language)
        response_parts.append(filter_question)

        conversation_state["chronicity_asked"] = True
        conversation_state["last_question"] = "chronicity_filter"
    else:
        followup = {
            "pt": "Pode me contar mais sobre como essa dor está afetando você?",
            "en": "Can you tell me more about how this pain is affecting you?",
        }
        response_parts.append(followup.get(language, followup["pt"]))

    final_response = "\n\n".join(response_parts)
    return final_response, conversation_state, action
