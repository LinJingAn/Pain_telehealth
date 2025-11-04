"""
Response Framework for Pain Telehealth
Implements the required 3-step response structure using AI:
1. Validate & empathize
2. Provide context or insight  
3. Ask one relevant follow-up
"""

from typing import Dict, Any, Optional, List, Tuple
from app.services.conversation_state_machine import (
    ConversationState, 
    ConversationStateMachine,
    QuickReplyGenerator
)
from app.services.ai_conversation_engine import AIConversationEngine


class ResponseFramework:
    """
    Manages the structured response generation following the client requirements:
    🟣 Empathy → 🔵 Interpretation → 🟢 One data-driven question
    Now powered by AI for dynamic, contextual responses
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.ai_engine = AIConversationEngine(language)
        self.conversation_history = []
    
    def generate_response(
        self, 
        state: ConversationState, 
        user_input: str,
        collected_data: Dict[str, Any],
        next_field: str
    ) -> Tuple[str, List[Dict[str, str]]]:
        """
        Generate a complete response using AI following the 3-step framework
        Returns: (response_text, quick_replies)
        """
        # Add user input to conversation history
        if user_input:
            self.conversation_history.append({
                "role": "user",
                "content": user_input
            })
        
        # Generate AI response with quick replies
        response_text, quick_replies = self.ai_engine.generate_response(
            user_message=user_input,
            current_state=state,
            conversation_history=self.conversation_history,
            collected_data=collected_data,
            next_field=next_field
        )
        
        # Add bot response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": response_text
        })
        
        # Keep conversation history manageable
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]
        
        return response_text, quick_replies
    
    def set_conversation_history(self, history: List[Dict[str, str]]):
        """Set conversation history for context"""
        self.conversation_history = history[-20:] if history else []
    
    def reset_other_selections(self, field: str = None):
        """Reset the Other... selection counter for a field"""
        self.ai_engine.reset_other_count(field)
    
    # Legacy methods kept for compatibility but now use AI
    def _generate_empathy(self, state: ConversationState, user_input: str, collected_data: Dict[str, Any]) -> str:
        """Generate empathetic validation based on user input"""
        templates = self.empathy_templates[self.language]
        
        # Detect pain severity/impact from user input
        severe_keywords = {
            "pt": ["muito", "terrível", "insuportável", "não aguento", "demais"],
            "en": ["very", "terrible", "unbearable", "can't stand", "too much"]
        }
        
        is_severe = any(keyword in user_input.lower() for keyword in severe_keywords.get(self.language, []))
        
        if state == ConversationState.GREETING:
            return templates["greeting"]
        elif is_severe:
            return templates["severe_pain"]
        elif state == ConversationState.SEQ1_CAUSE_SPREAD:
            return templates["understanding"]
        elif state == ConversationState.SEQ2_HYPERSENSITIVITY:
            return templates["hypersensitivity"]
        elif state == ConversationState.SEQ3_MODULATION:
            return templates["modulation"]
        else:
            return templates["general"]
    
    def _generate_insight(self, state: ConversationState, collected_data: Dict[str, Any], next_field: str) -> Optional[str]:
        """Generate educational insight or context"""
        templates = self.insight_templates[self.language]
        
        # Provide insights based on what we're asking about next
        insights_map = {
            "spread_pattern": templates.get("spread"),
            "quality": templates.get("quality"),
            "allodynia": templates.get("sensitization"),
            "hyperalgesia": templates.get("sensitization"),
            "stress_impact": templates.get("stress_sleep"),
            "sleep_impact": templates.get("stress_sleep"),
            "duration": templates.get("chronicity")
        }
        
        return insights_map.get(next_field)
    
    def _generate_question(self, state: ConversationState, next_field: str) -> Tuple[str, str]:
        """
        Generate the next question based on required field
        Returns: (question_text, quick_reply_type)
        """
        questions = self.question_templates[self.language]
        
        question_map = {
            "location": (questions["location"], "location"),
            "onset": (questions["onset"], "onset"),
            "duration": (questions["duration"], "duration"),
            "spread_pattern": (questions["spread"], "spread"),
            "quality": (questions["quality"], "quality"),
            "allodynia": (questions["allodynia"], "hypersensitivity"),
            "hyperalgesia": (questions["hyperalgesia"], "hypersensitivity"),
            "sensory_symptoms": (questions["sensory"], "quality"),
            "stress_impact": (questions["stress"], "modulators"),
            "sleep_impact": (questions["sleep"], "modulators"),
            "triggers": (questions["triggers"], "modulators"),
            "relief_factors": (questions["relief"], "relief")
        }
        
        return question_map.get(next_field, (questions["general"], "general"))
    
    def _add_motivation_if_needed(self, state: ConversationState, collected_data: Dict[str, Any]) -> Optional[str]:
        """Add motivational phrase at appropriate points"""
        motivational = self.motivational_phrases[self.language]
        
        # Count how many fields have been collected
        total_collected = sum(len(seq_data.get("collected_data", {})) 
                             for seq_data in collected_data.values() 
                             if isinstance(seq_data, dict))
        
        if total_collected == 3:
            return motivational["early_progress"]
        elif total_collected == 6:
            return motivational["halfway"]
        elif total_collected == 9:
            return motivational["almost_done"]
        
        return None
    
    def _load_empathy_templates(self) -> Dict[str, Dict[str, str]]:
        """Load empathy response templates"""
        return {
            "pt": {
                "greeting": "Olá! Estou aqui para apoiar você a entender sua dor. Você não está sozinho nisso.",
                "severe_pain": "Obrigado por compartilhar isso — entendo que deve ser muito difícil.",
                "understanding": "Obrigado por me contar — você está me ajudando a entender sua experiência muito bem.",
                "hypersensitivity": "Isso deve ser exaustivo — seu sistema está tentando muito proteger você.",
                "modulation": "É muito comum que esses fatores afetem a dor — você está sendo muito perspicaz.",
                "general": "Agradeço você compartilhar isso comigo."
            },
            "en": {
                "greeting": "Hi! I'm here to support you in understanding your pain. You're not alone in this.",
                "severe_pain": "Thank you for sharing that — I understand this must be very difficult.",
                "understanding": "Thank you for telling me — you're helping me understand your experience really well.",
                "hypersensitivity": "That must be exhausting — your system is trying very hard to protect you.",
                "modulation": "It's very common for these factors to affect pain — you're being very insightful.",
                "general": "Thank you for sharing this with me."
            }
        }
    
    def _load_insight_templates(self) -> Dict[str, Dict[str, str]]:
        """Load educational insight templates"""
        return {
            "pt": {
                "spread": "Quando a dor se espalha, pode indicar que os nervos estão envolvidos no processo.",
                "quality": "A forma como a dor se sente nos ajuda a entender que tipo de processo está acontecendo.",
                "sensitization": "Seu sistema nervoso pode estar mais sensível, o que é uma resposta protetora do corpo.",
                "stress_sleep": "Estresse e sono afetam diretamente como nosso sistema nervoso processa a dor.",
                "chronicity": "A duração da dor nos ajuda a entender como seu corpo está respondendo ao longo do tempo."
            },
            "en": {
                "spread": "When pain spreads, it can indicate that nerves are involved in the process.",
                "quality": "How the pain feels helps us understand what type of process is happening.",
                "sensitization": "Your nervous system may be more sensitive, which is a protective response from the body.",
                "stress_sleep": "Stress and sleep directly affect how our nervous system processes pain.",
                "chronicity": "The duration of pain helps us understand how your body is responding over time."
            }
        }
    
    def _load_question_templates(self) -> Dict[str, Dict[str, str]]:
        """Load question templates for each data field"""
        return {
            "pt": {
                "location": "Onde você sente a dor com mais intensidade?",
                "onset": "A dor começou após uma lesão, ou se desenvolveu gradualmente?",
                "duration": "Há quanto tempo você tem essa dor?",
                "spread": "A dor fica em um lugar, ou se espalha para outras áreas?",
                "quality": "Como é a sensação quando dói?",
                "allodynia": "Toques suaves ou superfícies macias são mais dolorosos do que deveriam?",
                "hyperalgesia": "Estímulos normalmente dolorosos parecem ainda piores?",
                "sensory": "Você sente formigamento, dormência ou outras sensações estranhas?",
                "stress": "O estresse piora suas crises de dor?",
                "sleep": "Sono ruim piora sua dor?",
                "triggers": "O que geralmente desencadeia ou piora sua dor?",
                "relief": "Existe algo que faça a dor melhorar, mesmo que um pouco?",
                "general": "Você pode me contar mais sobre isso?"
            },
            "en": {
                "location": "Where do you feel the pain the most?",
                "onset": "Did the pain begin after an injury, or did it develop gradually?",
                "duration": "How long have you had this pain?",
                "spread": "Does the pain stay in one place, or does it spread to other areas?",
                "quality": "What does it feel like when it hurts?",
                "allodynia": "Are gentle touches or soft surfaces more painful than they should be?",
                "hyperalgesia": "Do normally painful stimuli seem even worse?",
                "sensory": "Do you feel tingling, numbness, or other strange sensations?",
                "stress": "Does stress make your pain flare-ups worse?",
                "sleep": "Does poor sleep make your pain worse?",
                "triggers": "What usually triggers or worsens your pain?",
                "relief": "Is there anything that makes the pain better, even a little?",
                "general": "Can you tell me more about this?"
            }
        }
    
    def _load_motivational_phrases(self) -> Dict[str, Dict[str, str]]:
        """Load motivational phrases for progress tracking"""
        return {
            "pt": {
                "early_progress": "Você está indo muito bem, obrigado por essas informações.",
                "halfway": "Estamos na metade — só mais algumas perguntas rápidas.",
                "almost_done": "Estamos quase terminando — você está sendo ótimo!"
            },
            "en": {
                "early_progress": "You're doing great, thank you for this information.",
                "halfway": "We're halfway there — just a couple more quick steps.",
                "almost_done": "We're almost done — you're doing great!"
            }
        }


class SafetyResponseGenerator:
    """Generates AI-powered safety responses for red flags and crisis situations"""
    
    @staticmethod
    def generate_safety_response(safety_event: Dict[str, Any], language: str = "pt") -> Tuple[str, List[Dict[str, str]]]:
        """
        Generate appropriate safety response using AI based on event type
        Returns: (response_text, quick_replies)
        """
        ai_engine = AIConversationEngine(language)
        
        event_type = safety_event.get("type", "red_flag")
        trigger = safety_event.get("trigger", "")
        
        # Use AI to generate contextual safety response
        response, quick_replies = ai_engine.generate_safety_response(
            safety_type=event_type,
            trigger=trigger
        )
        
        return response, quick_replies


# Export main functions
__all__ = ["ResponseFramework", "SafetyResponseGenerator"]
