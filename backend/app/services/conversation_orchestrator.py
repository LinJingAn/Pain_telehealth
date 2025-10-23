"""
Pain Telehealth - Main Conversation Orchestrator

Orchestrates the flow between modules:
- AI-Powered Response System (conversational, context-aware)
- Safety Filter (all modules)
- RAG System (clinical knowledge retrieval)

NEW APPROACH:
Instead of rigid rule-based modules, we use AI to understand and respond
to user's actual questions while still guiding toward Pain Profile goal.
"""
from typing import Dict, Any, Tuple, Optional

from app.services.ai_responder import generate_ai_response, detect_action_from_state
from app.services.safety_filter import apply_safety_pipeline, check_red_flags
from app.core.config import settings


# ============================================================================
# Main Orchestration Logic
# ============================================================================

def orchestrate_conversation(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt"
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    """
    Main conversation orchestrator using AI-powered responses.
    
    NEW APPROACH:
    - Uses OpenAI to understand and respond to user's actual questions
    - Retrieves relevant clinical knowledge from Supabase vectorDB
    - Naturally guides conversation toward Pain Profile goal
    - Proactive open-ended questions to understand patient better
    
    Flow:
    1. Safety check (red flags)
    2. AI-powered response generation (with RAG)
    3. Safety filter
    4. Action detection (Pain Profile, acute referral, etc.)
    
    Args:
        user_message: User's message
        conversation_state: Current conversation state
        language: Response language ('pt' or 'en')
        
    Returns:
        (bot_response, updated_state, action)
        action: None, "open_pain_profile", "show_acute_tips", "acute_referral", "emergency"
    """
    
    # ===== STEP 1: Safety Check (Priority) =====
    red_flags = check_red_flags(user_message)
    
    if red_flags["has_red_flags"] and red_flags["severity"] == "high":
        # Emergency - override all other logic
        from app.services.safety_filter import get_red_flag_emergency_response
        emergency_response = get_red_flag_emergency_response(language)
        
        # Don't update state in emergency
        return emergency_response, conversation_state, "emergency"
    
    # ===== STEP 2: Generate AI-Powered Response =====
    # This function:
    # - Retrieves relevant clinical knowledge from vectorDB
    # - Uses OpenAI to understand user's question
    # - Generates appropriate, conversational response
    # - Proactively guides toward Pain Profile goal
    bot_response, updated_state = generate_ai_response(
        user_message,
        conversation_state,
        language
    )
    
    # ===== STEP 3: Apply Safety Pipeline =====
    safety_result = apply_safety_pipeline(user_message, bot_response, language)
    
    final_response = safety_result["safe_response"]
    
    # ===== STEP 4: Detect Actions =====
    action = detect_action_from_state(updated_state)
    
    # If safety detected emergency, override action
    if safety_result["is_emergency"]:
        action = "emergency"
    
    return final_response, updated_state, action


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


# Note: RAG is now integrated into AI responder, no longer needed here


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

