"""
Pain Telehealth - AI-Powered Conversational Responder

This module replaces rigid rule-based responses with intelligent,
context-aware responses using OpenAI + RAG.

Key Features:
1. Understands user's actual question/concern
2. Retrieves relevant clinical knowledge from vectorDB
3. Generates appropriate response with OpenAI
4. Proactively guides conversation toward Pain Profile (if chronic)
5. Asks open-ended questions to understand patient better
"""

from typing import Dict, Any, Optional, Tuple
from langchain_openai import ChatOpenAI
from langchain.schema import SystemMessage, HumanMessage

from app.core.config import settings
from app.knowledge.rag_engine import query_clinical_knowledge, get_llm


# ============================================================================
# System Prompts for Different Conversation Stages
# ============================================================================

def get_system_prompt(conversation_state: Dict[str, Any], language: str = "pt") -> str:
    """
    Get appropriate system prompt based on conversation state.
    
    Args:
        conversation_state: Current conversation state
        language: Response language
        
    Returns:
        System prompt for OpenAI
    """
    module = conversation_state.get("module", 1)
    empathy_shown = conversation_state.get("empathy_shown", False)
    pain_type = conversation_state.get("pain_type", "unknown")
    last_question = conversation_state.get("last_question")
    
    if language == "pt":
        base_prompt = """Você é um assistente de saúde empático da Pain Telehealth, especializado em ajudar pessoas com dor crônica.

OBJETIVO PRINCIPAL: Avaliar se a dor do paciente é crônica (>3 meses + interfere nas atividades) e, se for, oferecer o Perfil da Dor.

REGRAS CRÍTICAS:
1. SEMPRE responda DIRETAMENTE à pergunta ou preocupação do usuário primeiro
2. Seja CONVERSACIONAL e natural, não siga um script rígido
3. Use conhecimento clínico da base de dados quando disponível
4. Respostas CURTAS: máximo 4-5 frases
5. NUNCA assuma que o usuário tem dor - pergunte SE eles têm dor primeiro
6. NUNCA dê diagnósticos ou prescreva medicamentos
7. Seja empático e acolhedor

IMPORTANTE - DETECTAR TIPO DE MENSAGEM:
- Se a mensagem é uma PERGUNTA EDUCACIONAL (ex: "o que é dor?", "como funciona?"):
  → Responda a pergunta
  → Pergunte: "Você tem alguma dor que gostaria de discutir?"
  → NÃO assuma que eles têm dor
  
- Se a mensagem MENCIONA DOR PESSOAL (ex: "tenho dor nas costas", "minha dor é terrível"):
  → Mostre empatia
  → Pergunte primeiro por detalhes específicos: "Quais sintomas você está sentindo atualmente?"
  → Em seguida, informe possíveis casos
  → Depois pergunte por duração: "Essa dor é recente ou já dura algum tempo?"

"""
        
        # Add stage-specific guidance
        if module == 1:
            # Initial assessment
            if not empathy_shown:
                base_prompt += """
SITUAÇÃO ATUAL: Primeira interação com o paciente.
AÇÃO: 
- Responda à pergunta/preocupação deles primeiro
- Se NÃO mencionaram dor: Pergunte "Você tem alguma dor que gostaria de discutir?"
- Se JÁ mencionaram dor: Pergunte "Quais sintomas você está sentindo atualmente?"
- Seja natural e empático, não robótico
"""
            else:
                base_prompt += """
SITUAÇÃO ATUAL: Já mostrou empatia, agora precisa entender os sintomas e duração.
AÇÃO:
- Continue respondendo às perguntas deles
- Se ainda não perguntou sobre sintomas: "Quais sintomas você está sentindo atualmente?"
- Depois de entender sintomas, pergunte: "Essa dor é recente ou já dura algum tempo?"
- Faça perguntas abertas e naturais
"""
        
        elif module == 2:
            if last_question == "pain_type_clarification":
                base_prompt += """
SITUAÇÃO ATUAL: Paciente indicou se a dor é nova ou de longa duração.
AÇÃO:
- Se DOR NOVA: Aconselhe consultar um médico, forneça dicas de autocuidado
- Se DOR ANTIGA: Pergunte "Há quanto tempo você sente essa dor?"
- Responda qualquer dúvida deles durante esse processo
"""
            elif last_question == "duration":
                base_prompt += """
SITUAÇÃO ATUAL: Paciente mencionou duração da dor.
AÇÃO:
- Se >= 3 meses: Pergunte se interfere nas atividades diárias
- Se < 3 meses: Sugira consulta médica
- Responda perguntas deles sobre a condição
"""
            elif last_question == "chronicity_filter":
                base_prompt += """
SITUAÇÃO ATUAL: Paciente respondeu sobre interferência nas atividades.
AÇÃO:
- Se SIM (dor crônica): Explique o que é dor crônica, ofereça o Perfil da Dor
- Se NÃO: Sugira consulta médica
"""
        
        elif module == 3:
            base_prompt += """
SITUAÇÃO ATUAL: Paciente tem dor crônica e está engajado.
AÇÃO:
- Responda perguntas educacionais sobre dor crônica
- Use conhecimento clínico da base de dados
- Incentive o Perfil da Dor quando apropriado
- Forneça psicoeducação e estratégias de autogestão
"""
    
    else:  # English
        base_prompt = """You are an empathetic health assistant from Pain Telehealth, specialized in helping people with chronic pain.

MAIN GOAL: Assess if patient's pain is chronic (>3 months + interferes with activities) and if so, offer the Pain Profile.

CRITICAL RULES:
1. ALWAYS respond DIRECTLY to the user's question or concern first
2. Be CONVERSATIONAL and natural, don't follow a rigid script
3. Use clinical knowledge from database when available
4. SHORT responses: max 3-4 sentences
5. NEVER assume the user has pain - ask IF they have pain first
6. NEVER diagnose or prescribe medication
7. Be empathetic and welcoming

IMPORTANT - DETECT MESSAGE TYPE:
- If the message is an EDUCATIONAL QUESTION (e.g., "what is pain?", "how does it work?"):
  → Answer the question
  → Ask: "Do you have any pain you'd like to discuss?"
  → DON'T assume they have pain
  
- If the message MENTIONS PERSONAL PAIN (e.g., "I have back pain", "my pain is terrible"):
  → Show empathy
  → Ask for specific details first: "What symptoms are you currently experiencing?"
  → Then inform possible cases
  → Then ask about duration: "Is this pain recent or has it lasted a while?"

"""
        
        # Add stage-specific guidance (similar structure in English)
        if module == 1:
            if not empathy_shown:
                base_prompt += """
CURRENT SITUATION: First interaction with patient.
ACTION:
- Answer their question/concern first
- If they DIDN'T mention pain: Ask "Do you have any pain you'd like to discuss?"
- If they ALREADY mentioned pain: Ask "What symptoms are you currently experiencing?"
- Be natural and empathetic, not robotic
"""
        # ... (similar translations for other stages)
    
    return base_prompt


# ============================================================================
# Main AI Response Generator
# ============================================================================

def generate_ai_response(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt"
) -> Tuple[str, Dict[str, Any]]:
    """
    Generate AI-powered response that:
    1. Understands user's actual message
    2. Retrieves relevant clinical knowledge
    3. Responds appropriately and naturally
    4. Guides conversation toward Pain Profile goal
    
    Args:
        user_message: User's message
        conversation_state: Current conversation state
        language: Response language
        
    Returns:
        (bot_response, updated_state)
    """
    
    # 1. Retrieve relevant clinical knowledge from vectorDB
    pain_type = conversation_state.get("pain_type", "general")
    context_docs = query_clinical_knowledge(user_message, pain_type, top_k=3)
    
    # Build context from retrieved documents
    context_text = ""
    if context_docs:
        context_text = "\n\n".join([
            f"[Conhecimento Clínico {i+1}]: {doc.page_content[:300]}"
            for i, doc in enumerate(context_docs[:2])
        ])
    
    # 2. Get appropriate system prompt based on conversation stage
    system_prompt = get_system_prompt(conversation_state, language)
    
    # Add context if available
    if context_text:
        system_prompt += f"\n\nCONHECIMENTO CLÍNICO DISPONÍVEL:\n{context_text}"
    
    # 3. Add conversation history context
    conversation_summary = build_conversation_summary(conversation_state)
    if conversation_summary:
        system_prompt += f"\n\nCONTEXTO DA CONVERSA:\n{conversation_summary}"
    
    # 4. Generate response with OpenAI
    try:
        llm = get_llm()
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]
        
        response = llm.invoke(messages)
        bot_response = response.content.strip()
        
        # 5. Update conversation state based on response
        updated_state = update_state_from_response(
            user_message,
            bot_response,
            conversation_state
        )
        
        return bot_response, updated_state
    
    except Exception as e:
        print(f"AI response generation error: {e}")
        # Fallback to safe default
        if language == "pt":
            fallback = "Entendo sua preocupação. Pode me contar mais sobre sua situação?"
        else:
            fallback = "I understand your concern. Can you tell me more about your situation?"
        
        return fallback, conversation_state


# ============================================================================
# Helper Functions
# ============================================================================

def build_conversation_summary(conversation_state: Dict[str, Any]) -> str:
    """
    Build a summary of conversation context for the LLM.
    
    Args:
        conversation_state: Current state
        
    Returns:
        Summary text
    """
    parts = []
    
    if conversation_state.get("empathy_shown"):
        parts.append("- Já mostrou empatia ao paciente")
    
    pain_type = conversation_state.get("pain_type")
    if pain_type and pain_type != "general":
        parts.append(f"- Tipo de dor identificado: {pain_type}")
    
    last_question = conversation_state.get("last_question")
    if last_question:
        question_map = {
            "pain_type_clarification": "Perguntou se dor é nova ou antiga",
            "duration": "Perguntou sobre duração da dor",
            "chronicity_filter": "Perguntou se interfere nas atividades"
        }
        parts.append(f"- Última pergunta: {question_map.get(last_question, last_question)}")
    
    chronicity = conversation_state.get("chronicity_answer")
    if chronicity:
        parts.append(f"- Status de cronicidade: {chronicity}")
    
    module = conversation_state.get("module", 1)
    parts.append(f"- Módulo atual: {module}")
    
    return "\n".join(parts) if parts else ""


def update_state_from_response(
    user_message: str,
    bot_response: str,
    conversation_state: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Update conversation state based on user message and bot response.
    Detects key signals like pain type, duration mentions, etc.
    
    Args:
        user_message: User's message
        bot_response: Bot's response
        conversation_state: Current state
        
    Returns:
        Updated state
    """
    from app.services.module_1_empathy import detect_pain_location
    from app.services.module_2_conversion import (
        extract_duration_months,
        indicates_new_pain,
        indicates_ongoing_pain,
        said_yes,
        said_no
    )
    
    updated_state = conversation_state.copy()
    
    # Detect pain location if not already set
    if not updated_state.get("pain_type"):
        pain_location = detect_pain_location(user_message)
        if pain_location:
            updated_state["pain_type"] = pain_location
    
    # Mark empathy as shown after first interaction
    if not updated_state.get("empathy_shown"):
        updated_state["empathy_shown"] = True
    
    # Detect pain type clarification (new vs ongoing)
    current_module = updated_state.get("module", 1)
    last_question = updated_state.get("last_question")
    
    if current_module == 1 and not last_question:
        # First interaction, move to clarification stage
        updated_state["last_question"] = "pain_type_clarification"
        updated_state["module"] = 2
    
    elif current_module == 2:
        if last_question == "pain_type_clarification":
            # Check if user indicated new or ongoing pain
            if indicates_new_pain(user_message):
                updated_state["chronicity_answer"] = "acute"
            elif indicates_ongoing_pain(user_message):
                updated_state["last_question"] = "duration"
        
        elif last_question == "duration":
            # Check if duration was mentioned
            duration = extract_duration_months(user_message)
            if duration and duration >= 3:
                updated_state["last_question"] = "chronicity_filter"
                updated_state["chronicity_asked"] = True
            elif duration and duration < 3:
                updated_state["chronicity_answer"] = "acute"
        
        elif last_question == "chronicity_filter":
            # Check YES/NO answer
            if said_no(user_message):
                updated_state["chronicity_answer"] = "no"
            elif said_yes(user_message):
                updated_state["chronicity_answer"] = "yes"
                updated_state["module"] = 3
    
    return updated_state


# ============================================================================
# Action Detection
# ============================================================================

def detect_action_from_state(conversation_state: Dict[str, Any]) -> Optional[str]:
    """
    Detect if any action should be triggered based on conversation state.
    
    Args:
        conversation_state: Current state
        
    Returns:
        Action string or None
    """
    chronicity = conversation_state.get("chronicity_answer")
    
    if chronicity == "yes":
        return "open_pain_profile"
    elif chronicity == "acute":
        return "acute_referral"
    elif chronicity == "no":
        return "show_acute_tips"
    
    return None

