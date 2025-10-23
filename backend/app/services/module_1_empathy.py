"""
Pain Telehealth - Module 1: Pain Recognition & Empathic Response

Client Requirements:
1. Detect pain/distress from first message
2. Show empathy ONCE per conversation
3. Ask tailored questions to understand pain type
4. Provide direct, helpful response (2-3 sentences max)
5. Always end with a follow-up question
"""
import re
from typing import Dict, Any, Optional, Tuple


# ============================================================================
# Pain Detection
# ============================================================================

def detect_pain_intent(text: str) -> bool:
    """
    Detect if user is expressing pain or distress.
    
    Args:
        text: User message
        
    Returns:
        True if pain detected
    """
    text_lower = text.lower()
    
    # Portuguese pain keywords
    pt_pain = [
        'dor', 'doendo', 'dolorido', 'dolorida', 'machuca', 'machucado',
        'sofrendo', 'sofrer', 'incomoda', 'incomodando',
        'latejando', 'queimando', 'ardendo', 'pulsando',
        'não aguento', 'não suporto', 'insuportável',
        'remédio', 'medicamento', 'analgésico'
    ]
    
    # English pain keywords
    en_pain = [
        'pain', 'hurt', 'hurting', 'ache', 'aching', 'sore',
        'suffering', 'discomfort', 'uncomfortable',
        'throbbing', 'burning', 'sharp', 'pulsing',
        'can\'t stand', 'unbearable', 'terrible',
        'medicine', 'medication', 'painkiller'
    ]
    
    all_keywords = pt_pain + en_pain
    
    return any(keyword in text_lower for keyword in all_keywords)


def detect_pain_location(text: str) -> Optional[str]:
    """
    Detect pain location from user message.
    
    Args:
        text: User message
        
    Returns:
        Pain location: 'head', 'back', 'abdomen', 'joints', 'general', or None
    """
    text_lower = text.lower()
    
    # Location patterns (PT + EN)
    locations = {
        'head': [
            'cabeça', 'head', 'crânio', 'testa', 'enxaqueca', 'migraine',
            'têmpora', 'temple', 'nuca', 'neck'
        ],
        'back': [
            'costas', 'back', 'coluna', 'spine', 'lombar', 'lumbar',
            'cervical', 'torácica', 'thoracic', 'ombro', 'shoulder'
        ],
        'abdomen': [
            'barriga', 'abdômen', 'abdomen', 'estômago', 'stomach',
            'intestino', 'intestine', 'ventre', 'belly'
        ],
        'joints': [
            'joelho', 'knee', 'cotovelo', 'elbow', 'articulação', 'joint',
            'pulso', 'wrist', 'tornozelo', 'ankle', 'quadril', 'hip'
        ],
    }
    
    for location, keywords in locations.items():
        if any(keyword in text_lower for keyword in keywords):
            return location
    
    return 'general'


def detect_pain_quality(text: str) -> list[str]:
    """
    Detect pain quality descriptors.
    
    Returns:
        List of qualities: ['sharp', 'burning', 'throbbing', etc.]
    """
    text_lower = text.lower()
    
    qualities = {
        'sharp': ['aguda', 'sharp', 'pontada', 'stabbing', 'picada'],
        'burning': ['queimando', 'burning', 'ardendo', 'ardor', 'queimação'],
        'throbbing': ['latejando', 'throbbing', 'pulsando', 'pulsante'],
        'pressing': ['pressão', 'pressure', 'peso', 'heavy', 'aperto', 'tight'],
        'radiating': ['irradia', 'radiating', 'espalha', 'spreading'],
    }
    
    detected = []
    for quality, keywords in qualities.items():
        if any(keyword in text_lower for keyword in keywords):
            detected.append(quality)
    
    return detected


# ============================================================================
# Empathy Responses (Portuguese First)
# ============================================================================

def get_empathy_response(language: str = "pt") -> str:
    """
    Get empathy response (only shown ONCE per conversation).
    
    Args:
        language: 'pt' or 'en'
        
    Returns:
        Empathy message
    """
    responses = {
        "pt": "Entendo. Sinto muito que você esteja com dor. Vou te ajudar agora.",
        "en": "I understand. I'm sorry that you're in pain. Let me help you now."
    }
    
    return responses.get(language, responses["pt"])


# ============================================================================
# Pain Type Exploration Questions
# ============================================================================

def get_location_question(language: str = "pt") -> str:
    """Get question about pain location"""
    questions = {
        "pt": "Onde exatamente você sente a dor?",
        "en": "Where exactly do you feel the pain?"
    }
    return questions.get(language, questions["pt"])


def get_quality_question(language: str = "pt") -> str:
    """Get question about pain quality"""
    questions = {
        "pt": "Como você descreveria essa dor — é aguda, em pressão, queimando ou pesada?",
        "en": "How would you describe this pain — is it sharp, pressing, burning, or heavy?"
    }
    return questions.get(language, questions["pt"])


def get_associated_symptoms_question(pain_type: str, language: str = "pt") -> str:
    """
    Get question about associated symptoms based on pain type.
    
    Args:
        pain_type: 'head', 'back', 'abdomen', etc.
        language: 'pt' or 'en'
    """
    questions = {
        "head": {
            "pt": "Você também sente náusea, tontura ou sensibilidade à luz?",
            "en": "Do you also feel nausea, dizziness, or sensitivity to light?"
        },
        "back": {
            "pt": "A dor irradia para as pernas ou você sente formigamento?",
            "en": "Does the pain radiate to your legs or do you feel tingling?"
        },
        "abdomen": {
            "pt": "Você tem náusea, vômito ou mudanças no intestino?",
            "en": "Do you have nausea, vomiting, or changes in bowel movements?"
        },
        "general": {
            "pt": "Você sente outros sintomas junto com a dor?",
            "en": "Do you feel other symptoms along with the pain?"
        }
    }
    
    return questions.get(pain_type, questions["general"]).get(language, questions[pain_type]["pt"])


# ============================================================================
# Direct Helpful Responses (2-3 sentences max, as per client)
# ============================================================================

def get_helpful_response(pain_type: str, pain_qualities: list[str], language: str = "pt") -> str:
    """
    Get concise, helpful response based on pain type and quality.
    Max 2-3 sentences as per client requirements.
    
    Args:
        pain_type: 'head', 'back', 'abdomen', etc.
        pain_qualities: List of detected qualities
        language: 'pt' or 'en'
    """
    responses = {
        "head": {
            "pt": "Parece ser uma dor de cabeça tensional. Tente relaxar o pescoço e os ombros, mantenha-se hidratado e descanse um pouco.",
            "en": "It sounds like a tension headache. Try to relax your neck and shoulders, stay hydrated, and get some rest."
        },
        "back": {
            "pt": "Dor nas costas pode ser aliviada com alongamentos suaves e postura adequada. Evite ficar na mesma posição por muito tempo e considere aplicar compressas mornas.",
            "en": "Back pain can be relieved with gentle stretching and proper posture. Avoid staying in the same position for too long and consider applying warm compresses."
        },
        "abdomen": {
            "pt": "Dor abdominal pode ter várias causas. É importante observar se há febre, vômito ou sangue nas fezes.",
            "en": "Abdominal pain can have many causes. It's important to note if there's a fever, vomiting, or blood in the stool."
        },
        "joints": {
            "pt": "Dor nas articulações pode melhorar com movimentos suaves e descanso alternado. Evite esforços excessivos e considere aplicar gelo se houver inchaço.",
            "en": "Joint pain can improve with gentle movements and alternating rest. Avoid excessive strain and consider applying ice if there's swelling."
        },
        "general": {
            "pt": "A dor que você está sentindo pode ter diferentes origens. Vamos entender melhor sua situação para que eu possa te ajudar adequadamente.",
            "en": "The pain you're feeling can have different origins. Let's better understand your situation so I can help you appropriately."
        }
    }
    
    return responses.get(pain_type, responses["general"]).get(language, responses[pain_type]["pt"])


# ============================================================================
# Pain Type Clarification (Acute vs Chronic - FIRST QUESTION)
# ============================================================================

def get_pain_type_clarification_question(language: str = "pt") -> str:
    """
    Get question to clarify if pain is new/acute or ongoing/chronic.
    This should be asked BEFORE duration question.
    
    Args:
        language: 'pt' or 'en'
    """
    questions = {
        "pt": "Essa dor é nova ou você já convive com ela há algum tempo?",
        "en": "Is this pain new or have you been living with it for some time?"
    }
    return questions.get(language, questions["pt"])


def get_duration_question(language: str = "pt") -> str:
    """
    Get question about pain duration (smooth transition to Module 2).
    Only asked if user indicates pain is ongoing.
    
    Args:
        language: 'pt' or 'en'
    """
    questions = {
        "pt": "Há quanto tempo você sente essa dor?",
        "en": "How long have you been experiencing this pain?"
    }
    return questions.get(language, questions["pt"])


# ============================================================================
# Module 1 Main Function
# ============================================================================

def process_module_1(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt"
) -> Tuple[str, Dict[str, Any]]:
    """
    Process Module 1: Pain Recognition & Empathy.
    
    Client Requirements:
    - Detect pain/distress
    - Show empathy ONCE
    - Ask tailored questions (FIRST: is pain new or ongoing?)
    - Give 2-3 sentence helpful response
    - Always end with follow-up question
    
    Args:
        user_message: User's message
        conversation_state: Current conversation state
        language: Response language
        
    Returns:
        (bot_response, updated_state)
    """
    has_pain = detect_pain_intent(user_message)
    
    if not has_pain:
        # Not pain-related, give general greeting
        greeting = {
            "pt": "Olá! Estou aqui para te ajudar a entender e gerenciar sua dor. Como você está se sentindo hoje?",
            "en": "Hello! I'm here to help you understand and manage your pain. How are you feeling today?"
        }
        return greeting.get(language, greeting["pt"]), conversation_state
    
    # Build response parts
    response_parts = []
    
    # 1. Empathy (only once)
    if not conversation_state.get("empathy_shown"):
        response_parts.append(get_empathy_response(language))
        conversation_state["empathy_shown"] = True
    
    # 2. Detect pain location and quality
    pain_location = detect_pain_location(user_message)
    pain_qualities = detect_pain_quality(user_message)
    
    # Save to state
    conversation_state["pain_type"] = pain_location
    
    # 3. IMPORTANT: First ask if pain is new or ongoing (not duration yet!)
    # This is critical for chronic vs acute filtering
    pain_type_q = get_pain_type_clarification_question(language)
    response_parts.append(pain_type_q)
    
    # Save last question
    conversation_state["last_question"] = "pain_type_clarification"
    
    # Join with line breaks
    final_response = "\n\n".join(response_parts)
    
    return final_response, conversation_state

