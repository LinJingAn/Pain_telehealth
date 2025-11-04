from typing import Dict, Any, Tuple, Optional, List
import uuid
from datetime import datetime

from app.services.conversation_state_machine import (
    ConversationState,
    ConversationStateMachine,
    QuickReplyGenerator,
    get_state_machine,
    reset_state_machine
)
from app.services.response_framework import (
    ResponseFramework,
    SafetyResponseGenerator
)
from app.services.ai_data_extractor import AIDataExtractor
from app.services.pain_profile_analyzer import PainProfileAnalyzer
from app.schemas import (
    PainProfile,
    Message,
    SafetyEvent,
    ConversationStateEnum,
    MessageRole,
    QuickReply
)


class ConversationOrchestrator:
    """
    Main orchestrator for conversation flow following the implementation document.
    Manages state transitions, safety checks, and response generation.
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.state_machine = get_state_machine(language)
        self.response_framework = ResponseFramework(language)
        self.data_extractor = AIDataExtractor(language)
        self.profile_analyzer = PainProfileAnalyzer(language)
        self.conversation_id = str(uuid.uuid4())
        self.conversation_history = []
    
    def process_message(
        self, 
        user_message: str, 
        session_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Process a user message and generate appropriate response.
        Returns complete response with state, quick replies, and any alerts.
        """
        
        # Add to conversation history
        if user_message:
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })
        
        # Pass conversation history to response framework for context
        self.response_framework.set_conversation_history(self.conversation_history)
        
        # Step 1: Safety check
        safety_event = self.state_machine.check_safety_triggers(user_message)
        if safety_event:
            return self._handle_safety_event(safety_event, user_message)
        
        # Step 2: Process based on current state
        current_state = self.state_machine.current_state
        
        if current_state == ConversationState.GREETING:
            return self._handle_greeting(user_message)
        elif current_state == ConversationState.SEQ1_CAUSE_SPREAD:
            return self._handle_sequence_1(user_message)
        elif current_state == ConversationState.SEQ2_HYPERSENSITIVITY:
            return self._handle_sequence_2(user_message)
        elif current_state == ConversationState.SEQ3_MODULATION:
            return self._handle_sequence_3(user_message)
        elif current_state == ConversationState.REPORT_READY:
            return self._handle_report_generation(user_message)
        elif current_state == ConversationState.EDUCATION_CONSENT:
            return self._handle_education_consent(user_message)
        elif current_state == ConversationState.SAFETY_INTERRUPT:
            return self._handle_safety_return(user_message)
        else:
            return self._handle_default(user_message)
    
    def _handle_safety_event(
        self, 
        safety_event: Dict[str, Any], 
        user_message: str
    ) -> Dict[str, Any]:
        """Handle safety event detection"""
        
        # Transition to safety interrupt state
        previous_state = self.state_machine.current_state
        self.state_machine.transition(ConversationState.SAFETY_INTERRUPT)
        
        # Generate safety response
        response_text, quick_replies = SafetyResponseGenerator.generate_safety_response(
            safety_event, 
            self.language
        )
        
        # Log safety event
        self.state_machine.conversation_data["safety_flags"].append(safety_event)
        
        # Create and log message
        message = Message(
            conversation_id=self.conversation_id,
            role=MessageRole.BOT,
            text=response_text,
            quick_replies=[qr["text"] for qr in quick_replies],
            safety_flag=True,
            sequence_state=ConversationStateEnum.SAFETY_INTERRUPT,
            timestamp=datetime.now()
        )
        
        self.state_machine.conversation_data["messages"].append(message.dict())
        
        return {
            "response": response_text,
            "quick_replies": quick_replies,
            "state": ConversationStateEnum.SAFETY_INTERRUPT,
            "safety_alert": SafetyEvent(
                type=safety_event["type"],
                description=f"Safety trigger detected: {safety_event['trigger']}",
                trigger_phrase=safety_event["trigger"],
                urgency=safety_event["severity"],
                handled=True
            ).dict(),
            "previous_state": previous_state.value
        }
    
    def _handle_greeting(self, user_message: str) -> Dict[str, Any]:
        """Handle initial greeting and transition to Sequence 1"""
        
        # Transition to Sequence 1
        self.state_machine.transition(ConversationState.SEQ1_CAUSE_SPREAD)
        
        # Generate response asking for location
        response, quick_replies = self.response_framework.generate_response(
            ConversationState.SEQ1_CAUSE_SPREAD,
            user_message,
            self.state_machine.diagnostic.sequences,
            "location"
        )
        
        return {
            "response": response,
            "quick_replies": quick_replies,
            "state": ConversationStateEnum.SEQ1_CAUSE_SPREAD,
            "progress": self.state_machine.get_state_progress()
        }
    
    def _handle_sequence_1(self, user_message: str) -> Dict[str, Any]:
        """Handle Sequence 1: Cause & Spread data collection"""
        
        # Determine which field we're collecting
        next_field = self.state_machine.diagnostic.get_next_required_field("sequence_1")
        
        # Process and store the user's answer based on context
        self._process_user_answer("sequence_1", user_message)
        
        # Check if sequence is complete
        if self.state_machine.diagnostic.is_sequence_complete("sequence_1"):
            # Transition to Sequence 2
            self.state_machine.transition(ConversationState.SEQ2_HYPERSENSITIVITY)
            next_field = self.state_machine.diagnostic.get_next_required_field("sequence_2")
            next_state = ConversationState.SEQ2_HYPERSENSITIVITY
        else:
            # Get next field for Sequence 1
            next_field = self.state_machine.diagnostic.get_next_required_field("sequence_1")
            next_state = ConversationState.SEQ1_CAUSE_SPREAD
        
        # Generate response
        response, quick_replies = self.response_framework.generate_response(
            next_state,
            user_message,
            self.state_machine.diagnostic.sequences,
            next_field
        )
        
        return {
            "response": response,
            "quick_replies": quick_replies,
            "state": next_state.value,
            "progress": self.state_machine.get_state_progress()
        }
    
    def _handle_sequence_2(self, user_message: str) -> Dict[str, Any]:
        """Handle Sequence 2: Hypersensitivity data collection"""
        
        # Process user answer
        self._process_user_answer("sequence_2", user_message)
        
        # Check if sequence is complete
        if self.state_machine.diagnostic.is_sequence_complete("sequence_2"):
            # Transition to Sequence 3
            self.state_machine.transition(ConversationState.SEQ3_MODULATION)
            next_field = self.state_machine.diagnostic.get_next_required_field("sequence_3")
            next_state = ConversationState.SEQ3_MODULATION
        else:
            next_field = self.state_machine.diagnostic.get_next_required_field("sequence_2")
            next_state = ConversationState.SEQ2_HYPERSENSITIVITY
        
        # Generate response
        response, quick_replies = self.response_framework.generate_response(
            next_state,
            user_message,
            self.state_machine.diagnostic.sequences,
            next_field
        )
        
        return {
            "response": response,
            "quick_replies": quick_replies,
            "state": next_state.value,
            "progress": self.state_machine.get_state_progress()
        }
    
    def _handle_sequence_3(self, user_message: str) -> Dict[str, Any]:
        """Handle Sequence 3: Modulation factors data collection"""
        
        # Process user answer
        self._process_user_answer("sequence_3", user_message)
        
        # Check if all sequences are complete
        if self.state_machine.diagnostic.is_sequence_complete("sequence_3"):
            # Transition to Report Ready
            self.state_machine.transition(ConversationState.REPORT_READY)
            return self._handle_report_generation(user_message)
        else:
            next_field = self.state_machine.diagnostic.get_next_required_field("sequence_3")
            next_state = ConversationState.SEQ3_MODULATION
        
        # Generate response
        response, quick_replies = self.response_framework.generate_response(
            next_state,
            user_message,
            self.state_machine.diagnostic.sequences,
            next_field
        )
        
        return {
            "response": response,
            "quick_replies": quick_replies,
            "state": next_state.value,
            "progress": self.state_machine.get_state_progress()
        }
    
    def _handle_report_generation(self, user_message: str) -> Dict[str, Any]:
        """Generate and present the comprehensive pain profile report"""
        
        # Generate basic profile data
        basic_profile = self.state_machine.generate_pain_profile()
        
        # Generate comprehensive analysis and profile
        comprehensive_profile = self.profile_analyzer.generate_comprehensive_profile(
            collected_data=self.state_machine.diagnostic.sequences,
            conversation_history=self.conversation_history
        )
        
        # Add analysis data to basic profile
        analysis = self.profile_analyzer.analyze_pain_pattern(
            self.state_machine.diagnostic.sequences
        )
        
        enhanced_profile = {
            **basic_profile,
            "mechanism_analysis": analysis.get("mechanism"),
            "severity_indicators": analysis.get("severity_indicators"),
            "treatment_priorities": analysis.get("treatment_priorities"),
            "comprehensive_report": comprehensive_profile
        }
        
        # Use the comprehensive report as the response
        report_msg = comprehensive_profile
        
        # Transition to education consent
        self.state_machine.transition(ConversationState.EDUCATION_CONSENT)
        
        # Generate consent quick replies
        quick_replies = [
            {"id": "education_yes", "text": "Sim, quero aprender mais" if self.language == "pt" else "Yes, I want to learn more"},
            {"id": "save_profile", "text": "Salvar meu perfil" if self.language == "pt" else "Save my profile"},
            {"id": "share_doctor", "text": "Compartilhar com médico" if self.language == "pt" else "Share with doctor"},
            {"id": "education_later", "text": "Talvez mais tarde" if self.language == "pt" else "Maybe later"}
        ]
        
        return {
            "response": report_msg,
            "quick_replies": quick_replies,
            "state": ConversationStateEnum.EDUCATION_CONSENT,
            "pain_profile": enhanced_profile,
            "assessment_complete": True
        }
    
    def _handle_education_consent(self, user_message: str) -> Dict[str, Any]:
        """Handle education consent response"""
        
        user_msg_lower = user_message.lower()
        
        if any(word in user_msg_lower for word in ["sim", "yes", "quero", "want"]):
            self.state_machine.transition(ConversationState.EDUCATION)
            # Return educational content (simplified for now)
            response = "Great! Let me share some educational content about pain management..."
            state = ConversationStateEnum.EDUCATION
        else:
            self.state_machine.transition(ConversationState.COMPLETED)
            response = "Understood. Your pain profile has been saved. Feel free to return anytime."
            state = ConversationStateEnum.COMPLETED
        
        return {
            "response": response,
            "quick_replies": [],
            "state": state
        }
    
    def _handle_safety_return(self, user_message: str) -> Dict[str, Any]:
        """Handle return from safety interrupt"""
        
        # Check if user indicates they're safe to continue
        safe_keywords = ["ok", "melhor", "better", "continue", "continuar"]
        
        if any(keyword in user_message.lower() for keyword in safe_keywords):
            # Return to previous state (simplified - would need to track this)
            self.state_machine.transition(ConversationState.SEQ1_CAUSE_SPREAD)
            return self._handle_greeting(user_message)
        else:
            # Remain in safety state
            response = "Please take care of yourself first. I'll be here when you're ready to continue."
            return {
                "response": response,
                "quick_replies": [],
                "state": ConversationStateEnum.SAFETY_INTERRUPT
            }
    
    def _handle_default(self, user_message: str) -> Dict[str, Any]:
        """Default handler for unexpected states"""
        
        response = "I'm sorry, something went wrong. Let's start over."
        self.state_machine = reset_state_machine(self.language)
        
        return {
            "response": response,
            "quick_replies": [],
            "state": ConversationStateEnum.GREETING
        }
    
    def _process_user_answer(self, sequence_name: str, user_message: str):
        """Process and store user answer using AI extraction"""
        
        # Get the field we're currently collecting
        next_field = self.state_machine.diagnostic.get_next_required_field(sequence_name)
        
        if not next_field:
            return
        
        # Analyze user intent
        intent = self.data_extractor.analyze_message_intent(user_message, next_field)
        
        # Check if user wants other options
        if intent.get("wants_other_options"):
            # Track this for the response framework
            self.response_framework.ai_engine.other_count[next_field] = \
                self.response_framework.ai_engine.other_count.get(next_field, 0) + 1
        
        # Extract data for the specific field using AI
        extracted_value, confidence = self.data_extractor.extract_field_data(
            user_message=user_message,
            field_name=next_field,
            conversation_context=self._get_recent_context()
        )
        
        # Validate and store extracted data
        if extracted_value is not None and confidence > 0.5:
            if self.data_extractor.validate_extracted_data(next_field, extracted_value):
                self.state_machine.diagnostic.add_data(sequence_name, next_field, extracted_value)
                
                # Special processing for duration to set chronicity flag
                if next_field == "duration":
                    if isinstance(extracted_value, str):
                        if "month" in extracted_value or "year" in extracted_value:
                            # Extract number
                            parts = extracted_value.split("_")
                            if len(parts) > 0:
                                try:
                                    num = int(parts[0])
                                    if "month" in extracted_value and num >= 3:
                                        self.state_machine.diagnostic.add_data(sequence_name, "chronicity_flag", True)
                                    elif "year" in extracted_value:
                                        self.state_machine.diagnostic.add_data(sequence_name, "chronicity_flag", True)
                                except:
                                    pass
        else:
            # If extraction failed, store the raw message as fallback
            self.state_machine.diagnostic.add_data(sequence_name, next_field, user_message)
            
            # Also try to extract any additional relevant information
            if intent.get("additional_info"):
                self.state_machine.diagnostic.add_data(
                    sequence_name, 
                    f"{next_field}_notes", 
                    intent["additional_info"]
                )
    
    def _get_recent_context(self) -> str:
        """Get recent conversation context for AI extraction"""
        recent = self.conversation_history[-4:] if len(self.conversation_history) > 4 else self.conversation_history
        return "\n".join([f"{msg.get('role', 'user')}: {msg.get('content', '')}" for msg in recent])
    
    def _format_report_pt(self, profile: Dict[str, Any]) -> str:
        """Format pain profile report in Portuguese"""
        
        return f"""
✅ **SEU PERFIL DE DOR FOI GERADO!**

Aqui está um resumo do seu perfil:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**Padrão de Dor**
• Localização: {profile['pain_pattern']['location']}
• Duração: {profile['pain_pattern']['duration']}
• Propagação: {profile['pain_pattern']['spread']}
• Qualidade: {profile['pain_pattern']['quality']}

**Hipersensibilidade**
• Alodinia: {'Sim' if profile['sensitization']['allodynia'] else 'Não'}
• Hiperalgesia: {'Sim' if profile['sensitization']['hyperalgesia'] else 'Não'}

**Fatores Moduladores**
• Impacto do estresse: {'Sim' if profile['modulators']['stress_impact'] else 'Não'}
• Impacto do sono: {'Sim' if profile['modulators']['sleep_impact'] else 'Não'}

**Hipótese do Mecanismo da Dor**: {profile['pain_driver_hypothesis']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Gostaria de aprender mais sobre estratégias de manejo da dor baseadas no seu perfil?
        """.strip()
    
    def _format_report_en(self, profile: Dict[str, Any]) -> str:
        """Format pain profile report in English"""
        
        return f"""
✅ **YOUR PAIN PROFILE HAS BEEN GENERATED!**

Here is a summary of your profile:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**Pain Pattern**
• Location: {profile['pain_pattern']['location']}
• Duration: {profile['pain_pattern']['duration']}
• Spread: {profile['pain_pattern']['spread']}
• Quality: {profile['pain_pattern']['quality']}

**Hypersensitivity**
• Allodynia: {'Yes' if profile['sensitization']['allodynia'] else 'No'}
• Hyperalgesia: {'Yes' if profile['sensitization']['hyperalgesia'] else 'No'}

**Modulating Factors**
• Stress impact: {'Yes' if profile['modulators']['stress_impact'] else 'No'}
• Sleep impact: {'Yes' if profile['modulators']['sleep_impact'] else 'No'}

**Pain Driver Hypothesis**: {profile['pain_driver_hypothesis']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Would you like to learn more about pain management strategies based on your profile?
        """.strip()


# Simplified wrapper functions for backward compatibility
def orchestrate_conversation(
    user_message: str, 
    conversation_state: Dict[str, Any], 
    language: str = "pt"
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    """Legacy wrapper for conversation orchestration"""
    
    orchestrator = ConversationOrchestrator(language)
    result = orchestrator.process_message(user_message, conversation_state)
    
    # Convert to legacy format
    updated_state = {
        "current_state": result.get("state"),
        "progress": result.get("progress", {}),
        "pain_profile": result.get("pain_profile"),
        "safety_alert": result.get("safety_alert")
    }
    
    action = None
    if result.get("safety_alert"):
        action = "emergency"
    elif result.get("assessment_complete"):
        action = "profile_complete"
    
    return result["response"], updated_state, action


def initialize_conversation_state() -> Dict[str, Any]:
    """Initialize a new conversation state"""
    
    state_machine = reset_state_machine("pt")
    return {
        "current_state": ConversationStateEnum.GREETING,
        "diagnostic_sequences": state_machine.diagnostic.sequences,
        "conversation_id": str(uuid.uuid4()),
        "messages": [],
        "timestamp_start": datetime.now().isoformat()
    }


def process_user_message(
    user_message: str,
    conversation_state: Dict[str, Any],
    language: str = "pt",
) -> Tuple[str, Dict[str, Any]]:
    """Process user message and return bot response with updated state"""
    bot_response, updated_state, action = orchestrate_conversation(
        user_message, conversation_state, language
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
