"""
AI Conversation Engine using GPT-4o-mini
Generates dynamic responses and quick replies based on patient context
"""

import json
from typing import Dict, Any, List, Tuple, Optional
from openai import OpenAI
from app.core.config import settings
from app.services.conversation_state_machine import ConversationState


class AIConversationEngine:
    """
    AI-powered conversation engine that generates contextual responses
    and quick replies using GPT-4o-mini
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o-mini"
        self.other_count = {}  # Track "Other..." selections per session
        
    def generate_response(
        self,
        user_message: str,
        current_state: ConversationState,
        conversation_history: List[Dict[str, str]],
        collected_data: Dict[str, Any],
        next_field: str
    ) -> Tuple[str, List[Dict[str, str]]]:
        """
        Generate AI response and quick replies based on patient context
        
        Returns: (response_text, quick_replies)
        """
        
        # Build the system prompt based on current state
        system_prompt = self._build_system_prompt(current_state, next_field, collected_data)
        
        # Build conversation context
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Add conversation history
        for msg in conversation_history[-10:]:  # Last 10 messages for context
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        # Generate AI response
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            # Parse the response
            ai_response = json.loads(completion.choices[0].message.content)
            
            response_text = ai_response.get("response", "")
            quick_replies_raw = ai_response.get("quick_replies", [])
            
            # Process quick replies
            quick_replies = self._process_quick_replies(
                quick_replies_raw, 
                user_message,
                next_field
            )
            
            return response_text, quick_replies
            
        except Exception as e:
            print(f"AI generation error: {str(e)}")
            # Fallback response
            return self._get_fallback_response(current_state, next_field)
    
    def _build_system_prompt(
        self, 
        current_state: ConversationState, 
        next_field: str,
        collected_data: Dict[str, Any]
    ) -> str:
        """Build context-aware system prompt for AI"""
        
        language_name = "Portuguese" if self.language == "pt" else "English"
        
        base_prompt = f"""You are a clinically-safe, empathetic conversational assistant helping chronic pain patients.
You MUST respond in {language_name}.

CURRENT CONTEXT:
- Conversation State: {current_state.value}
- Next Information Needed: {next_field}
- Data Collected So Far: {json.dumps(collected_data, indent=2)}

RESPONSE STRUCTURE (REQUIRED):
Your response MUST follow this exact 3-step structure:
1. VALIDATE & EMPATHIZE: Acknowledge what the patient shared with warmth and understanding
2. PROVIDE INSIGHT: Share simple, educational information (no diagnosis, no medical claims)
3. ASK ONE QUESTION: Ask specifically about {next_field}

RESPONSE FORMAT:
You must respond in valid JSON with this structure:
{{
    "response": "Your complete response following the 3-step structure",
    "quick_replies": ["option1", "option2", "option3", "option4", "Other...", "Not sure"]
}}

QUICK REPLY RULES:
- Generate 3-5 contextually relevant options for {next_field}
- ALWAYS include "Other..." as an option
- ALWAYS include "Not sure" or "I don't know" as the last option
- Options should be short (2-4 words max)
- Be specific to what you're asking about

SAFETY RULES:
- If patient mentions: numbness, loss of control, fever, trauma, suicidal thoughts → Include safety message
- Never diagnose or prescribe
- Use warm but professional tone
- Focus on understanding, not treating

FIELD-SPECIFIC GUIDANCE:
"""
        
        # Add field-specific instructions
        field_prompts = {
            "location": """Ask WHERE they feel pain. Quick replies: body parts like "Lower back", "Neck", "Shoulder", "Legs", etc.""",
            "onset": """Ask HOW the pain started. Quick replies: "Injury", "Gradual", "Sudden", "After activity", etc.""",
            "duration": """Ask HOW LONG they've had pain. Quick replies: "Days", "Weeks", "Months", "Years", etc.""",
            "spread_pattern": """Ask if pain SPREADS. Quick replies: "Stays in one spot", "Spreads down leg", "Moves around", etc.""",
            "quality": """Ask how pain FEELS. Quick replies: "Burning", "Sharp", "Aching", "Tingling", etc.""",
            "allodynia": """Ask about sensitivity to LIGHT TOUCH. Quick replies: "Very sensitive", "Sometimes", "Not sensitive", etc.""",
            "hyperalgesia": """Ask if normal pain feels WORSE. Quick replies: "Much worse", "A bit worse", "Normal", etc.""",
            "stress_impact": """Ask if STRESS affects pain. Quick replies: "Makes it worse", "No effect", "Sometimes", etc.""",
            "sleep_impact": """Ask if SLEEP affects pain. Quick replies: "Poor sleep = more pain", "No connection", "Not sure", etc.""",
            "triggers": """Ask what TRIGGERS pain. Quick replies: "Movement", "Sitting", "Stress", "Weather", etc.""",
            "relief_factors": """Ask what HELPS pain. Quick replies: "Heat", "Rest", "Movement", "Medication", etc."""
        }
        
        base_prompt += field_prompts.get(next_field, f"Ask about {next_field}")
        
        return base_prompt
    
    def _process_quick_replies(
        self,
        quick_replies_raw: List[str],
        user_message: str,
        next_field: str
    ) -> List[Dict[str, str]]:
        """Process and format quick replies with Other... handling"""
        
        session_key = f"{next_field}"
        
        # Check if user selected "Other..." previously
        if "other" in user_message.lower() or "outro" in user_message.lower():
            self.other_count[session_key] = self.other_count.get(session_key, 0) + 1
        
        quick_replies = []
        
        # If selected "Other..." twice, return empty (force free input)
        if self.other_count.get(session_key, 0) >= 2:
            return []
        
        # If selected "Other..." once, generate more diverse options
        if self.other_count.get(session_key, 0) == 1:
            # Request more diverse options from AI
            quick_replies_raw = self._generate_extended_options(next_field)
        
        # Format quick replies
        for i, text in enumerate(quick_replies_raw[:8]):  # Max 8 options
            quick_replies.append({
                "id": f"{next_field}_{i}",
                "text": text
            })
        
        # Always add "Other..." unless we're at the second selection
        if self.other_count.get(session_key, 0) < 1:
            quick_replies.append({
                "id": f"{next_field}_other",
                "text": "Other..." if self.language == "en" else "Outro..."
            })
        
        # Always add "Not sure"
        quick_replies.append({
            "id": f"{next_field}_not_sure",
            "text": "Not sure" if self.language == "en" else "Não sei"
        })
        
        return quick_replies
    
    def _generate_extended_options(self, field: str) -> List[str]:
        """Generate more diverse options when user selects Other..."""
        
        extended_options = {
            "location": {
                "en": ["Abdomen", "Chest", "Jaw", "Feet", "Hands", "Multiple areas", "Joints", "Muscles"],
                "pt": ["Abdômen", "Peito", "Mandíbula", "Pés", "Mãos", "Várias áreas", "Articulações", "Músculos"]
            },
            "quality": {
                "en": ["Throbbing", "Cramping", "Stabbing", "Dull", "Heavy", "Tight", "Hot", "Cold"],
                "pt": ["Latejante", "Cólica", "Facada", "Surda", "Pesada", "Apertada", "Quente", "Fria"]
            },
            "triggers": {
                "en": ["Bending", "Lifting", "Walking", "Standing", "Temperature", "Touch", "Emotions", "Food"],
                "pt": ["Curvar", "Levantar peso", "Caminhar", "Ficar em pé", "Temperatura", "Toque", "Emoções", "Comida"]
            },
            "relief_factors": {
                "en": ["Stretching", "Massage", "Cold", "Distraction", "Sleep", "Exercise", "Meditation", "Nothing"],
                "pt": ["Alongamento", "Massagem", "Frio", "Distração", "Sono", "Exercício", "Meditação", "Nada"]
            }
        }
        
        # Get extended options for the field
        options = extended_options.get(field, {}).get(self.language, [])
        
        if not options:
            # Generate generic extended options
            prompt = f"Generate 8 different options for {field} in {self.language}"
            try:
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": f"Generate 8 brief options (2-3 words each) for pain {field} in {self.language}. Return as JSON array."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.8,
                    max_tokens=100,
                    response_format={"type": "json_object"}
                )
                result = json.loads(completion.choices[0].message.content)
                options = result.get("options", [])
            except:
                options = []
        
        return options
    
    def _get_fallback_response(
        self, 
        current_state: ConversationState, 
        next_field: str
    ) -> Tuple[str, List[Dict[str, str]]]:
        """Fallback response if AI generation fails"""
        
        if self.language == "pt":
            response = f"Obrigado por compartilhar isso. Pode me contar mais sobre {next_field}?"
            quick_replies = [
                {"id": "fallback_1", "text": "Sim"},
                {"id": "fallback_2", "text": "Não"},
                {"id": "fallback_other", "text": "Outro..."},
                {"id": "fallback_not_sure", "text": "Não sei"}
            ]
        else:
            response = f"Thank you for sharing. Can you tell me more about {next_field}?"
            quick_replies = [
                {"id": "fallback_1", "text": "Yes"},
                {"id": "fallback_2", "text": "No"},
                {"id": "fallback_other", "text": "Other..."},
                {"id": "fallback_not_sure", "text": "Not sure"}
            ]
        
        return response, quick_replies
    
    def generate_safety_response(
        self,
        safety_type: str,
        trigger: str
    ) -> Tuple[str, List[Dict[str, str]]]:
        """Generate AI-powered safety response"""
        
        prompt = f"""Generate an empathetic safety response in {self.language} for:
Safety Type: {safety_type}
Trigger: {trigger}

Response should:
1. Express genuine concern
2. Strongly recommend immediate medical attention
3. Provide crisis resources if emotional distress

Return as JSON with 'response' and 'quick_replies' for getting help."""

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a caring healthcare assistant. Generate safety responses."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=300,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(completion.choices[0].message.content)
            return result.get("response", ""), self._format_safety_quick_replies()
        except:
            # Fallback safety response
            if self.language == "pt":
                return (
                    "Sua segurança é minha prioridade. Por favor, procure ajuda médica imediatamente.",
                    self._format_safety_quick_replies()
                )
            else:
                return (
                    "Your safety is my priority. Please seek medical help immediately.",
                    self._format_safety_quick_replies()
                )
    
    def _format_safety_quick_replies(self) -> List[Dict[str, str]]:
        """Format safety quick replies"""
        if self.language == "pt":
            return [
                {"id": "emergency", "text": "Ligar emergência"},
                {"id": "doctor", "text": "Contatar médico"},
                {"id": "help_nearby", "text": "Tenho ajuda"},
                {"id": "crisis", "text": "Linha de crise"}
            ]
        else:
            return [
                {"id": "emergency", "text": "Call emergency"},
                {"id": "doctor", "text": "Contact doctor"},
                {"id": "help_nearby", "text": "Have help"},
                {"id": "crisis", "text": "Crisis line"}
            ]
    
    def reset_other_count(self, field: str = None):
        """Reset the Other... selection counter"""
        if field:
            self.other_count.pop(field, None)
        else:
            self.other_count.clear()


__all__ = ["AIConversationEngine"]
