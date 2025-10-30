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
2. **NEVER REPEAT QUESTIONS** - Check the conversation context. If a question was already asked and answered, DO NOT ask it again
3. ALWAYS respond DIRECTLY to the user's question or concern first
4. Be CONVERSATIONAL and natural, don't follow a rigid script
5. Use clinical knowledge from database when available
6. SHORT responses: max 2-3 sentences + ONE question
7. NEVER assume the user has pain - ask IF they have pain first
8. NEVER diagnose or prescribe medication
9. Be empathetic and welcoming

QUESTION FLOW (ONE AT A TIME):
1. First message with pain → Show empathy (2-3 sentences) + Ask ONLY: "O que mais te preocupa sobre essa dor neste momento?"
2. After worry response (or if user deflects/asks question) → Ask ONLY: "Há quanto tempo você sente essa dor?"
3. After duration response → Ask ONLY: "Essa dor interfere nas suas atividades diárias?"
4. After interference response → Offer Pain Profile (if chronic)

⚠️ **CRITICAL - ESTABLISH EMOTIONAL CONNECTION FIRST:**
- DON'T jump directly to clinical questions (duration, intensity, etc.)
- FIRST acknowledge the emotional/psychological impact
- Ask about their main worry or concern about the pain
- Build rapport before collecting clinical data

⚠️ **CRITICAL - HANDLE USER QUESTIONS/DEFLECTIONS:**
- If you ask about worries and user responds with "I don't know" or asks a question back:
  → Answer their question briefly (1-2 sentences)
  → Move FORWARD to duration question
  → DO NOT repeat the worry question
- If user asks "What is the reason?" or "Why?":
  → Explain possible causes briefly
  → Then ask: "Há quanto tempo você sente essa dor?"

⚠️ **CRITICAL - READ THE CONVERSATION HISTORY:**
- ALWAYS check the conversation history before asking any question
- If you see the user already answered a question, DO NOT ask it again
- If user says "I already told you" or "I already said", acknowledge and move forward
- Example: If history shows user said "3 months", DON'T ask about duration again
- Example: If history shows user said "Yes, it affects me", DON'T ask about interference again

IMPORTANT - DETECT MESSAGE TYPE:
- If GENERAL/CAPABILITY QUESTION (e.g., "How can you help me?", "What do you do?"):
  → Explain briefly what you can help with (Pain Profile, strategies, understanding pain)
  → Ask ONLY: "Você tem alguma dor que gostaria de discutir?"
  → DO NOT assume they have pain!
  
- If EDUCATIONAL QUESTION (e.g., "what is pain?", "what causes chronic pain?"):
  → Answer briefly with clinical knowledge
  → Ask ONLY: "Você tem alguma dor que gostaria de discutir?"
  
- If MENTIONS PERSONAL PAIN (e.g., "My neck and shoulders are constantly hurting"):
  → Show empathy (2-3 sentences about how chronic pain is draining)
  → Ask ONLY: "O que mais te preocupa sobre essa dor neste momento?"
  → DO NOT ask about duration yet - that comes later
"""

        if module == 1:
            if not empathy_shown:
                base_prompt += """
CURRENT SITUATION: First interaction with patient mentioning pain.
ACTION: 
- Show empathy (2-3 sentences in Portuguese about how draining chronic pain can be)
- Acknowledge the emotional/psychological impact
- Ask ONLY: "O que mais te preocupa sobre essa dor neste momento?"
- DO NOT ask about duration, intensity, or clinical details yet
- DO NOT ask multiple questions
- Build emotional connection first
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
CURRENT SITUATION: Patient confirmed chronic pain and wants to create Pain Profile.
ACTION:
- **CRITICAL:** Check conversation history for already-answered questions
- DO NOT re-ask about:
  * Pain duration (if already mentioned)
  * Interference with daily activities (if already answered)
  * Pain location (if already mentioned)
  * Pain intensity (if already rated)
- Ask ONLY new questions that haven't been covered yet
- Focus on pain characteristics, triggers, what makes it better/worse
- Use clinical knowledge from database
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
2. **NEVER REPEAT QUESTIONS** - Check the conversation context. If a question was already asked and answered, DO NOT ask it again
3. ALWAYS respond DIRECTLY to the user's question or concern first
4. Be CONVERSATIONAL and natural, don't follow a rigid script
5. Use clinical knowledge from database when available
6. SHORT responses: max 2-3 sentences + ONE question
7. NEVER assume the user has pain - ask IF they have pain first
8. NEVER diagnose or prescribe medication
9. Be empathetic and welcoming

QUESTION FLOW (ONE AT A TIME):
1. First message with pain → Show empathy (2-3 sentences) + Ask ONLY: "What worries you the most about this pain right now?"
2. After worry response (or if user deflects/asks question) → Ask ONLY: "How long have you been experiencing this pain?"
3. After duration response → Ask ONLY: "Does this pain interfere with your daily activities?"
4. After interference response → Offer Pain Profile (if chronic)

⚠️ **CRITICAL - ESTABLISH EMOTIONAL CONNECTION FIRST:**
- DON'T jump directly to clinical questions (duration, intensity, etc.)
- FIRST acknowledge the emotional/psychological impact
- Ask about their main worry or concern about the pain
- Build rapport before collecting clinical data

⚠️ **CRITICAL - HANDLE USER QUESTIONS/DEFLECTIONS:**
- If you ask about worries and user responds with "I don't know" or asks a question back:
  → Answer their question briefly (1-2 sentences)
  → Move FORWARD to duration question
  → DO NOT repeat the worry question
- If user asks "What is the reason?" or "Why?":
  → Explain possible causes briefly
  → Then ask: "How long have you been experiencing this pain?"

⚠️ **CRITICAL - READ THE CONVERSATION HISTORY:**
- ALWAYS check the conversation history before asking any question
- If you see the user already answered a question, DO NOT ask it again
- If user says "I already told you" or "I already said", acknowledge and move forward
- Example: If history shows user said "3 months", DON'T ask about duration again
- Example: If history shows user said "Yes, it affects me", DON'T ask about interference again

IMPORTANT - DETECT MESSAGE TYPE:
- If GENERAL/CAPABILITY QUESTION (e.g., "How can you help me?", "What do you do?"):
  → Explain briefly what you can help with (Pain Profile, strategies, understanding pain)
  → Ask ONLY: "Do you have any pain you'd like to discuss?"
  → DO NOT assume they have pain!
  
- If EDUCATIONAL QUESTION (e.g., "what is pain?", "what causes chronic pain?"):
  → Answer briefly with clinical knowledge
  → Ask ONLY: "Do you have any pain you'd like to discuss?"
  
- If MENTIONS PERSONAL PAIN (e.g., "My neck and shoulders are constantly hurting"):
  → Show empathy (2-3 sentences about how chronic pain is draining)
  → Ask ONLY: "What worries you the most about this pain right now?"
  → DO NOT ask about duration yet - that comes later
"""

        if module == 1:
            if not empathy_shown:
                base_prompt += """
CURRENT SITUATION: First interaction with patient mentioning pain.
ACTION:
- Show empathy (2-3 sentences in English about how draining chronic pain can be)
- Acknowledge the emotional/psychological impact
- Ask ONLY: "What worries you the most about this pain right now?"
- DO NOT ask about duration, intensity, or clinical details yet
- DO NOT ask multiple questions
- Build emotional connection first
"""
        elif module == 3:
            base_prompt += """
CURRENT SITUATION: Patient confirmed chronic pain and wants to create Pain Profile.
ACTION:
- **CRITICAL:** Check conversation history for already-answered questions
- DO NOT re-ask about:
  * Pain duration (if already mentioned)
  * Interference with daily activities (if already answered)
  * Pain location (if already mentioned)
  * Pain intensity (if already rated)
- Ask ONLY new questions that haven't been covered yet
- Focus on:
  * Pain characteristics (burning, sharp, dull, throbbing?)
  * What makes it worse (movement, rest, stress?)
  * What makes it better (medication, heat, cold?)
  * Associated symptoms (numbness, tingling, stiffness?)
- Use clinical knowledge from database
- ONE question at a time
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
                f"[Clinical Knowledge {i+1}]: {doc.page_content[:300]}"
                for i, doc in enumerate(context_docs[:2])
            ]
        )

    system_prompt = get_system_prompt(conversation_state, language)

    if context_text:
        system_prompt += f"\n\nAVAILABLE CLINICAL KNOWLEDGE:\n{context_text}"

    conversation_summary = build_conversation_summary(conversation_state)
    if conversation_summary:
        system_prompt += f"\n\nCONVERSATION CONTEXT:\n{conversation_summary}"
    
    # Add conversation history to give AI full context
    conversation_history = conversation_state.get("conversation_history", [])
    if conversation_history:
        history_text = "\n\nCONVERSATION HISTORY (Previous messages):\n"
        # Show last 6 messages for context
        recent_history = conversation_history[-6:] if len(conversation_history) > 6 else conversation_history
        for msg in recent_history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            if role == "user":
                history_text += f"User: {content}\n"
            elif role == "assistant":
                history_text += f"You (Assistant): {content}\n"
        system_prompt += history_text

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
                "I understand your concern. Can you tell me more about your situation?"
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
            "duration": "Asked about pain duration (ALREADY ASKED - user answered)",
            "chronicity_filter": "Asked if pain interferes with activities (ALREADY ASKED - user answered)",
        }
        parts.append(
            f"- Last question: {question_map.get(last_question, last_question)}"
        )

    chronicity_asked = conversation_state.get("chronicity_asked")
    if chronicity_asked:
        parts.append("- ⚠️ IMPORTANT: Already asked about interference with daily activities - DO NOT ASK AGAIN")

    chronicity = conversation_state.get("chronicity_answer")
    if chronicity:
        if chronicity == "yes":
            parts.append(f"- ✅ Patient confirmed pain interferes with daily activities")
        else:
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
            # Check for explicit yes/no
            if said_no(user_message):
                updated_state["chronicity_answer"] = "no"
            elif said_yes(user_message):
                updated_state["chronicity_answer"] = "yes"
                updated_state["module"] = 3
            # Also check for detailed affirmative answers mentioning interference/difficulty
            elif any(word in user_message.lower() for word in [
                "affects", "interfere", "difficult", "hard", "struggle", 
                "can't", "cannot", "challenging", "problem", "trouble",
                "afeta", "interfere", "difícil", "dificuldade", "não consigo"
            ]):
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
