from typing import Dict, Any, Tuple, Optional

from app.services.ai_responder import generate_ai_response, detect_action_from_state
from app.services.safety_filter import apply_safety_pipeline, check_red_flags
from app.core.config import settings


def orchestrate_conversation(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt"
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    
    red_flags = check_red_flags(user_message)
    
    if red_flags["has_red_flags"] and red_flags["severity"] == "high":
        from app.services.safety_filter import get_red_flag_emergency_response
        emergency_response = get_red_flag_emergency_response(language)
        
        return emergency_response, conversation_state, "emergency"
    
    bot_response, updated_state = generate_ai_response(
        user_message,
        conversation_state,
        language
    )
    
    safety_result = apply_safety_pipeline(user_message, bot_response, language)
    
    final_response = safety_result["safe_response"]
    
    action = detect_action_from_state(updated_state)
    
    if safety_result["is_emergency"]:
        action = "emergency"
    
    return final_response, updated_state, action


def initialize_conversation_state() -> Dict[str, Any]:
    return {
        "module": 1,
        "empathy_shown": False,
        "pain_type": None,
        "chronicity_asked": False,
        "chronicity_answer": "unknown",
        "last_question": None,
        "message_count": 0
    }


def process_user_message(
    user_message: str,
    conversation_state: Dict[str, Any],
    conversation_history: list = None,
    language: str = "pt"
) -> Tuple[str, Dict[str, Any]]:
    bot_response, updated_state, action = orchestrate_conversation(
        user_message,
        conversation_state,
        language
    )
    
    if action:
        updated_state["last_action"] = action
    
    return bot_response, updated_state


if __name__ == "__main__":
    state = initialize_conversation_state()
    
    msg1 = "Estou com dor de cabeça há dias"
    response1, state, action1 = orchestrate_conversation(msg1, state, "pt")
    print(f"\nUser: {msg1}")
    print(f"Bot: {response1}")
    print(f"State: module={state['module']}, empathy={state['empathy_shown']}")
    
    msg2 = "3 meses"
    response2, state, action2 = orchestrate_conversation(msg2, state, "pt")
    print(f"\nUser: {msg2}")
    print(f"Bot: {response2}")
    print(f"Action: {action2}")
    
    msg3 = "sim"
    response3, state, action3 = orchestrate_conversation(msg3, state, "pt")
    print(f"\nUser: {msg3}")
    print(f"Bot: {response3}")
    print(f"Action: {action3}")

