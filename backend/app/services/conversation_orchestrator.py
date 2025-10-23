"""
Pain Telehealth - Main Conversation Orchestrator

Orchestrates the flow between modules:
- Module 1: Pain Recognition & Empathy
- Module 2: Duration & Conversion (Chronicity Filter)
- Module 3: Engagement & Follow-up
- Safety Filter (all modules)
- RAG System (supplementary)
"""
from typing import Dict, Any, Tuple, Optional

from app.services.module_1_empathy import process_module_1
from app.services.module_2_conversion import process_module_2
from app.services.safety_filter import apply_safety_pipeline, check_red_flags
from app.knowledge.rag_engine import query_rag_system


# ============================================================================
# Main Orchestration Logic
# ============================================================================

def orchestrate_conversation(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt"
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    """
    Main conversation orchestrator.
    Routes through modules based on conversation state.
    
    Flow:
    1. Safety check (red flags)
    2. Module 1 (if first/early messages) → Empathy + pain exploration
    3. Module 2 (if duration/chronicity context) → Conversion
    4. Module 3 (if engaged) → Follow-ups
    5. RAG (if educational question)
    
    Args:
        user_message: User's message
        conversation_state: Current conversation state
        language: Response language ('pt' or 'en')
        
    Returns:
        (bot_response, updated_state, action)
        action: None, "open_pain_profile", "show_acute_tips", etc.
    """
    
    # ===== STEP 1: Safety Check (Priority) =====
    red_flags = check_red_flags(user_message)
    
    if red_flags["has_red_flags"] and red_flags["severity"] == "high":
        # Emergency - override all other logic
        from app.services.safety_filter import get_red_flag_emergency_response
        emergency_response = get_red_flag_emergency_response(language)
        
        # Don't update state in emergency
        return emergency_response, conversation_state, "emergency"
    
    # ===== STEP 2: Determine Current Module =====
    current_module = conversation_state.get("module", 1)
    
    bot_response = ""
    action = None
    
    # ===== STEP 3: Route to Appropriate Module =====
    
    if current_module == 1:
        # Module 1: Pain Recognition & Empathy
        bot_response, conversation_state = process_module_1(
            user_message,
            conversation_state,
            language
        )
        
        # Check if should transition to Module 2
        if conversation_state.get("last_question") == "duration":
            conversation_state["module"] = 2
    
    elif current_module == 2:
        # Module 2: Duration & Conversion (Chronicity Filter)
        bot_response, conversation_state, action = process_module_2(
            user_message,
            conversation_state,
            language
        )
        
        # Module 2 handles its own state transitions
    
    elif current_module == 3:
        # Module 3: Engagement & Follow-up
        # For now, use RAG for educational questions
        pain_type = conversation_state.get("pain_type")
        bot_response = query_rag_system(user_message, pain_type, language)
    
    else:
        # Fallback (shouldn't happen)
        bot_response, conversation_state = process_module_1(
            user_message,
            conversation_state,
            language
        )
    
    # ===== STEP 4: Apply Safety Pipeline =====
    safety_result = apply_safety_pipeline(user_message, bot_response, language)
    
    final_response = safety_result["safe_response"]
    
    # If safety detected emergency, override action
    if safety_result["is_emergency"]:
        action = "emergency"
    
    return final_response, conversation_state, action


# ============================================================================
# Conversation State Helpers
# ============================================================================

def initialize_conversation_state() -> Dict[str, Any]:
    """
    Initialize default conversation state for new sessions.
    
    Returns:
        Default conversation state dict
    """
    return {
        "module": 1,
        "empathy_shown": False,
        "pain_type": None,
        "chronicity_asked": False,
        "chronicity_answer": "unknown",
        "last_question": None,
        "message_count": 0
    }


def should_use_rag(conversation_state: Dict[str, Any], user_message: str) -> bool:
    """
    Determine if should use RAG system for educational content.
    
    Args:
        conversation_state: Current state
        user_message: User's message
        
    Returns:
        True if should query RAG
    """
    # Use RAG in Module 3 (engagement)
    if conversation_state.get("module") == 3:
        return True
    
    # Use RAG for educational questions
    educational_keywords = [
        'como', 'porque', 'o que', 'qual', 'quando',  # PT
        'how', 'why', 'what', 'which', 'when',  # EN
        'explicar', 'entender', 'saber',  # PT
        'explain', 'understand', 'know'  # EN
    ]
    
    text_lower = user_message.lower()
    return any(keyword in text_lower for keyword in educational_keywords)


# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    # Test conversation flow
    state = initialize_conversation_state()
    
    # Test 1: First message with pain
    msg1 = "Estou com dor de cabeça há dias"
    response1, state, action1 = orchestrate_conversation(msg1, state, "pt")
    print(f"\nUser: {msg1}")
    print(f"Bot: {response1}")
    print(f"State: module={state['module']}, empathy={state['empathy_shown']}")
    
    # Test 2: Duration answer
    msg2 = "3 meses"
    response2, state, action2 = orchestrate_conversation(msg2, state, "pt")
    print(f"\nUser: {msg2}")
    print(f"Bot: {response2}")
    print(f"Action: {action2}")
    
    # Test 3: Chronic confirmation
    msg3 = "sim"
    response3, state, action3 = orchestrate_conversation(msg3, state, "pt")
    print(f"\nUser: {msg3}")
    print(f"Bot: {response3}")
    print(f"Action: {action3}")

