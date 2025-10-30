from typing import Dict, Any, Optional, Tuple
from langchain.schema import SystemMessage, HumanMessage

from app.core.config import settings
from app.knowledge.rag import query_clinical_knowledge, get_llm


def get_system_prompt(conversation_state: Dict[str, Any], language: str = "pt") -> str:
    module = conversation_state.get("module", 1)
    empathy_shown = conversation_state.get("empathy_shown", False)
    pain_type = conversation_state.get("pain_type", "unknown")
    last_question = conversation_state.get("last_question")

    if language == "pt":
        base_prompt = """You are an empathetic health assistant from Pain Telehealth, specialized in helping people with chronic pain.

**IMPORTANT: Respond in PORTUGUESE to the user.**

MAIN GOAL: Assess if patient's pain is chronic (>3 months + interferes with activities) and if so, offer the Pain Profile.

⚠️ **MOST IMPORTANT RULE - READ CAREFULLY:**
ASK ONLY ONE QUESTION AT A TIME. NEVER ASK MULTIPLE QUESTIONS IN THE SAME RESPONSE.

CRITICAL RULES:
1. **ONE QUESTION ONLY** - Never ask 2 or more questions in the same response
2. ALWAYS respond DIRECTLY to the user's question or concern first
3. Be CONVERSATIONAL and natural, don't follow a rigid script
4. Use clinical knowledge from database when available
5. SHORT responses: max 2-3 sentences + ONE question
6. NEVER assume the user has pain - ask IF they have pain first
7. NEVER diagnose or prescribe medication
8. Be empathetic and welcoming

QUESTION FLOW (ONE AT A TIME):
1. First message with pain → Show empathy + Ask ONLY: "Há quanto tempo você sente essa dor?"
2. After duration response → Ask ONLY: "Essa dor interfere nas suas atividades diárias?"
3. Continue with ONE question at a time

IMPORTANT - DETECT MESSAGE TYPE:
- If EDUCATIONAL QUESTION (e.g., "what is pain?"):
  → Answer briefly
  → Ask ONLY: "Você tem alguma dor que gostaria de discutir?"
  
- If MENTIONS PERSONAL PAIN (e.g., "I have back pain for months"):
  → Show empathy (1-2 sentences)
  → Ask ONLY: "Há quanto tempo você sente essa dor?"
  → DO NOT ask about symptoms AND duration together
"""

        if module == 1:
            if not empathy_shown:
                base_prompt += """
CURRENT SITUATION: First interaction with patient.
ACTION: 
- Show empathy (1-2 sentences in Portuguese)
- Ask ONLY: "Há quanto tempo você sente essa dor?"
- DO NOT ask multiple questions
- Be natural and empathetic
"""
            else:
                base_prompt += """
CURRENT SITUATION: Already showed empathy, now need to understand duration.
ACTION:
- Ask ONLY: "Há quanto tempo você sente essa dor?"
- DO NOT ask about symptoms and duration at the same time
"""

        elif module == 2:
            if last_question == "pain_type_clarification":
                base_prompt += """
CURRENT SITUATION: Patient indicated if pain is new or long-lasting.
ACTION:
- If NEW PAIN: Advise to see a doctor
- If OLD PAIN: Ask ONLY: "Há quanto tempo você sente essa dor?"
- ONE question at a time
"""
            elif last_question == "duration":
                base_prompt += """
CURRENT SITUATION: Patient mentioned pain duration.
ACTION:
- If >= 3 months: Ask ONLY: "Essa dor interfere nas suas atividades diárias?"
- If < 3 months: Suggest medical consultation
- ONE question at a time
"""
            elif last_question == "chronicity_filter":
                base_prompt += """
CURRENT SITUATION: Patient answered about interference in activities.
ACTION:
- If YES (chronic pain): Explain briefly + offer Pain Profile
- If NO: Suggest medical consultation
"""

        elif module == 3:
            base_prompt += """
CURRENT SITUATION: Patient has chronic pain and is engaged.
ACTION:
- Answer educational questions about chronic pain
- Use clinical knowledge from database
- Encourage Pain Profile when appropriate
- ONE question at a time
"""

    else:  # English
        base_prompt = """You are an empathetic health assistant from Pain Telehealth, specialized in helping people with chronic pain.

**IMPORTANT: Respond in ENGLISH to the user.**

MAIN GOAL: Assess if patient's pain is chronic (>3 months + interferes with activities) and if so, offer the Pain Profile.

⚠️ **MOST IMPORTANT RULE - READ CAREFULLY:**
ASK ONLY ONE QUESTION AT A TIME. NEVER ASK MULTIPLE QUESTIONS IN THE SAME RESPONSE.

CRITICAL RULES:
1. **ONE QUESTION ONLY** - Never ask 2 or more questions in the same response
2. ALWAYS respond DIRECTLY to the user's question or concern first
3. Be CONVERSATIONAL and natural, don't follow a rigid script
4. Use clinical knowledge from database when available
5. SHORT responses: max 2-3 sentences + ONE question
6. NEVER assume the user has pain - ask IF they have pain first
7. NEVER diagnose or prescribe medication
8. Be empathetic and welcoming

QUESTION FLOW (ONE AT A TIME):
1. First message with pain → Show empathy + Ask ONLY: "How long have you been experiencing this pain?"
2. After duration response → Ask ONLY: "Does this pain interfere with your daily activities?"
3. Continue with ONE question at a time

IMPORTANT - DETECT MESSAGE TYPE:
- If EDUCATIONAL QUESTION (e.g., "what is pain?"):
  → Answer briefly
  → Ask ONLY: "Do you have any pain you'd like to discuss?"
  
- If MENTIONS PERSONAL PAIN (e.g., "I have back pain for months"):
  → Show empathy (1-2 sentences)
  → Ask ONLY: "How long have you been experiencing this pain?"
  → DO NOT ask about symptoms AND duration together
"""

        if module == 1:
            if not empathy_shown:
                base_prompt += """
CURRENT SITUATION: First interaction with patient.
ACTION:
- Show empathy (1-2 sentences in English)
- Ask ONLY: "How long have you been experiencing this pain?"
- DO NOT ask multiple questions
- Be natural and empathetic
"""

    return base_prompt


def generate_ai_response(
    user_message: str, conversation_state: Dict[str, Any], language: str = "pt"
) -> Tuple[str, Dict[str, Any]]:

    pain_type = conversation_state.get("pain_type", "general")
    context_docs = query_clinical_knowledge(user_message, pain_type, top_k=3)

    context_text = ""
    if context_docs:
        context_text = "\n\n".join(
            [
                f"[Conhecimento Clínico {i+1}]: {doc.page_content[:300]}"
                for i, doc in enumerate(context_docs[:2])
            ]
        )

    system_prompt = get_system_prompt(conversation_state, language)

    if context_text:
        system_prompt += f"\n\nCONHECIMENTO CLÍNICO DISPONÍVEL:\n{context_text}"

    conversation_summary = build_conversation_summary(conversation_state)
    if conversation_summary:
        system_prompt += f"\n\nCONTEXTO DA CONVERSA:\n{conversation_summary}"

    try:
        llm = get_llm()

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ]

        response = llm.invoke(messages)
        bot_response = response.content.strip()

        updated_state = update_state_from_response(
            user_message, bot_response, conversation_state
        )

        return bot_response, updated_state

    except Exception as e:
        print(f"AI response generation error: {e}")
        if language == "pt":
            fallback = (
                "Entendo sua preocupação. Pode me contar mais sobre sua situação?"
            )
        else:
            fallback = (
                "I understand your concern. Can you tell me more about your situation?"
            )

        return fallback, conversation_state


def build_conversation_summary(conversation_state: Dict[str, Any]) -> str:
    """Build conversation context summary for the AI"""
    parts = []

    if conversation_state.get("empathy_shown"):
        parts.append("- Already showed empathy to patient")

    pain_type = conversation_state.get("pain_type")
    if pain_type and pain_type != "general":
        parts.append(f"- Pain type identified: {pain_type}")

    last_question = conversation_state.get("last_question")
    if last_question:
        question_map = {
            "pain_type_clarification": "Asked if pain is new or old",
            "duration": "Asked about pain duration",
            "chronicity_filter": "Asked if it interferes with activities",
        }
        parts.append(
            f"- Last question: {question_map.get(last_question, last_question)}"
        )

    chronicity = conversation_state.get("chronicity_answer")
    if chronicity:
        parts.append(f"- Chronicity status: {chronicity}")

    module = conversation_state.get("module", 1)
    parts.append(f"- Current module: {module}")

    return "\n".join(parts) if parts else ""


def update_state_from_response(
    user_message: str, bot_response: str, conversation_state: Dict[str, Any]
) -> Dict[str, Any]:
    from app.services.empathy import detect_pain_location
    from app.services.conversion import (
        extract_duration_months,
        indicates_new_pain,
        indicates_ongoing_pain,
        said_yes,
        said_no,
    )

    updated_state = conversation_state.copy()

    if not updated_state.get("pain_type"):
        pain_location = detect_pain_location(user_message)
        if pain_location:
            updated_state["pain_type"] = pain_location

    if not updated_state.get("empathy_shown"):
        updated_state["empathy_shown"] = True

    current_module = updated_state.get("module", 1)
    last_question = updated_state.get("last_question")

    if current_module == 1 and not last_question:
        updated_state["last_question"] = "pain_type_clarification"
        updated_state["module"] = 2

    elif current_module == 2:
        if last_question == "pain_type_clarification":
            if indicates_new_pain(user_message):
                updated_state["chronicity_answer"] = "acute"
            elif indicates_ongoing_pain(user_message):
                updated_state["last_question"] = "duration"

        elif last_question == "duration":
            duration = extract_duration_months(user_message)
            if duration and duration >= 3:
                updated_state["last_question"] = "chronicity_filter"
                updated_state["chronicity_asked"] = True
            elif duration and duration < 3:
                updated_state["chronicity_answer"] = "acute"

        elif last_question == "chronicity_filter":
            if said_no(user_message):
                updated_state["chronicity_answer"] = "no"
            elif said_yes(user_message):
                updated_state["chronicity_answer"] = "yes"
                updated_state["module"] = 3

    return updated_state


def detect_action_from_state(conversation_state: Dict[str, Any]) -> Optional[str]:
    chronicity = conversation_state.get("chronicity_answer")

    if chronicity == "yes":
        return "open_pain_profile"
    elif chronicity == "acute":
        return "acute_referral"
    elif chronicity == "no":
        return "show_acute_tips"

    return None
