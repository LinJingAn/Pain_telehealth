import json
from typing import Dict, Any, List, Tuple, Optional
from openai import OpenAI
from app.core.config import settings
from app.services.conversation_state_machine import ConversationState
from app.services.conversational_norms_engine import ConversationalNormsEngine

class AIConversationEngine:  
    def __init__(self, language: str = "pt"):
        self.language = language
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o-mini"
        self.other_count = {}
        self.norms_engine = ConversationalNormsEngine(language)
        self.conversation_history_text = []
        
    def generate_response(
        self,
        user_message: str,
        current_state: ConversationState,
        conversation_history: List[Dict[str, str]],
        collected_data: Dict[str, Any],
        next_field: str
    ) -> Tuple[str, List[Dict[str, str]]]:
        
        if not user_message:
            user_message = ""
        
        system_prompt = self._build_system_prompt(current_state, next_field, collected_data)
        
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        for msg in conversation_history[-10:]:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })
        
        messages.append({"role": "user", "content": user_message})
        
        diagnosis_response = self.norms_engine.handle_diagnosis_request(user_message)
        if diagnosis_response:
            return diagnosis_response, self._get_context_quick_replies(next_field)
        
        if self.norms_engine.handle_user_refusal(user_message):
            refusal_response = "I understand. How would you prefer to proceed?" if self.language == "en" else "Entendo. Como você prefere prosseguir?"
            return refusal_response, [
                {"id": "continue", "text": "Continue" if self.language == "en" else "Continuar"},
                {"id": "stop", "text": "Stop" if self.language == "en" else "Parar"},
                {"id": "explain", "text": "Explain more" if self.language == "en" else "Explicar mais"}
            ]
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=800,
                response_format={"type": "json_object"}
            )
            
            ai_response = json.loads(completion.choices[0].message.content)
            
            response_text = ai_response.get("response", "")
            quick_replies_raw = ai_response.get("quick_replies", [])
            
            response_text = self.norms_engine.apply_conversational_norms(
                response_text,
                user_message,
                collected_data
            )
            
            self.norms_engine.track_conversation_state(next_field, user_message)
            
            uncertainty_phrases = [
                "i don't know", "i dont know", "não sei", "not sure",
                "not clear", "i'm not clear", "unclear", "confused",
                "don't understand", "what do you mean"
            ]
            is_uncertainty_response = any(phrase in user_message.lower() for phrase in uncertainty_phrases)
            
            if self.norms_engine.should_explain_questioning() and not is_uncertainty_response:
                explanation = self.norms_engine.get_questioning_explanation()
                response_text = f"{explanation}\n\n{response_text}"
            
            quick_replies = self._process_quick_replies(
                quick_replies_raw, 
                user_message,
                next_field
            )
            
            return response_text, quick_replies
            
        except Exception as e:
            print(f"AI generation error: {str(e)}")
            return self._get_fallback_response(current_state, next_field)
    
    def _build_system_prompt(
        self, 
        current_state: ConversationState, 
        next_field: str,
        collected_data: Dict[str, Any]
    ) -> str:
        
        language_name = "Portuguese" if self.language == "pt" else "English"
        
        base_prompt = f"""You are a clinically-safe, empathetic conversational assistant helping chronic pain patients.
You MUST respond in {language_name}.

CURRENT CONTEXT:
- Conversation State: {current_state.value}
- Next Information Needed: {next_field}
- Data Collected So Far: {json.dumps(collected_data, indent=2)}

RESPONSE STRUCTURE (REQUIRED):
Your response MUST follow this exact 3-step structure:
1. INTERPRET & ACKNOWLEDGE: Acknowledge what the patient said with empathy and understanding.
   
   ⚠️ CRITICAL: VARY YOUR ACKNOWLEDGMENT PHRASES! DO NOT repeat "I understand" every time.
   
   Use diverse, natural acknowledgments:
   - "Thank you for sharing that..."
   - "I see that..."
   - "That [description] sounds [uncomfortable/challenging/difficult]..."
   - "I hear you're experiencing..."
   - "It sounds like..."
   - "I appreciate you describing..."
   - "[Their symptom] can be quite [uncomfortable/challenging]..."
   - "That must be [difficult/uncomfortable/concerning]..."
   - "I'm glad you mentioned..."
   - "Okay, so you're experiencing..."
   - Direct reflection: "Sharp pain in your stomach..." / "Pain that started suddenly..."
   
   Examples (English):
   - "Central Pain Syndrome" → "Thank you for sharing that - Central Pain Syndrome can be very challenging."
   - "burning pain in my feet" → "The burning sensation in your feet sounds quite uncomfortable."
   - "sharp stabbing when I bend" → "That sharp, stabbing pain when bending must be difficult."
   - "Suddenly" → "Okay, so it started suddenly - that can be quite alarming."
   - "Days" → "So you've been dealing with this for several days now."
   - "Sharp" → "Sharp pain can be particularly distressing."
   - "Very sensitive" → "That level of sensitivity must be quite challenging."
   
   Portuguese variations:
   - "Obrigado por compartilhar..."
   - "Vejo que..."
   - "Isso [description] parece [desconfortável/desafiador]..."
   - "Ouço que você está sentindo..."
   - "Parece que..."
   - "Então você está lidando com isso há [time]..."

2. BRIEF CONTEXT (Optional): If helpful, add ONE brief sentence of educational context or common patterns:
   - For fibromyalgia: "Many people with fibromyalgia find the pain affects multiple areas."
   - For chronic conditions: "Understanding your pain patterns can help in management."

3. ASK ONE QUESTION: Naturally transition to asking about {next_field}

CRITICAL: 
- Keep responses conversational and flowing naturally. Avoid sounding robotic or textbook-like.
- NEVER use the same acknowledgment phrase consecutively
- Vary your language to sound natural and human

PAIN INTERPRETATION RULES:
- Acknowledge what they said with empathy FIRST, then ask your question
- Use natural, flowing language - not robotic or textbook-like
- Examples of natural acknowledgments:
  * Patient: "Central Pain Syndrome" → "I understand you're dealing with Central Pain Syndrome - that can be very challenging. How did this begin for you?"
  * Patient: "burning in my feet" → "The burning sensation in your feet sounds uncomfortable. How long have you been experiencing this?"
  * Patient: "sharp pain when I turn my head" → "That sharp pain when turning your head must be limiting. When did this start?"
- Create smooth, conversational transitions between acknowledgment and question
- Avoid long medical explanations - be warm and concise

CRITICAL RULES:
1. NEVER repeat the same phrase twice in a conversation
2. NEVER use "Thank you for sharing that" or similar filler phrases
3. If user says "No" - acknowledge it briefly ("Alright" or "Understood") and move forward
4. If user asks for diagnosis - respond with: "That's a question only a doctor can answer after examining you"
5. ALWAYS interpret the patient's pain description first, acknowledge it specifically, then respond - NEVER just follow a script
6. Be concise - eliminate all redundant text
7. Each response should have ONE clear purpose and question
8. Always reference the SPECIFIC pain description the user provided (location + quality + context)
   Examples: "burning feet at night", "sharp lower back pain when bending", "throbbing headache"
9. Keep responses concise but natural - prioritize quality over brevity (aim for 150-250 characters)
10. NEVER ignore user questions, answers, or specific information they provide
11. NEVER assume emotions (don't say "you might be feeling lost/overwhelmed" unless they express it)
12. If user says "Other..." or "Outro...", ask them to specify BEFORE asking next question
13. Don't assume the user has pain unless they explicitly mention it
14. MANDATORY: Interpret and acknowledge the EXACT pain details the user provides:
    - Pain location (e.g., "lower back", "both feet", "right shoulder")
    - Pain quality (e.g., "burning", "sharp", "throbbing", "aching")
    - Pain patterns (e.g., "when I walk", "at night", "after sitting")
    - Pain severity (e.g., "unbearable", "mild", "comes and goes")
    - Medical conditions (e.g., "Trigeminal Neuralgia", "fibromyalgia")
    - When acknowledging conditions like fibromyalgia, provide a brief context about common symptoms
15. Your acknowledgment MUST use the patient's own words/descriptions, not generic phrases
16. SPECIAL HANDLING FOR UNCERTAINTY AND CONFUSION:
    - When user says "I don't know", "Not sure", "I'm not clear", "confused", "don't understand", NEVER skip to the next question
    - For "I don't know" / "Not sure":
      * Acknowledge uncertainty: "That's okay, it can be difficult to remember"
      * Provide helpful context with examples
      * Ask the SAME question differently with specific options
    - For "I'm not clear" / "confused" / "don't understand":
      * Acknowledge: "Let me clarify what I'm asking"
      * EXPLAIN the question more clearly with examples
      * Rephrase the question in simpler terms
    - Example 1: "I don't know how it started" → "That's okay. Let me help you think about it - did it start gradually over time, suddenly one day, or after a specific activity like lifting or an accident?"
    - Example 2: "I'm not clear" (when asked about onset) → "Let me clarify - I'm asking about HOW your pain began, not when it started. For example, did it happen after an injury, develop gradually over time, or appear suddenly without a clear cause?"

RESPONSE FORMAT:
You must respond in valid JSON with this structure:
{{
    "response": "Your complete response following the 3-step structure",
    "quick_replies": ["option1", "option2", "option3", "option4", "option5"]
}}

QUICK REPLY RULES:
- Generate 4-6 contextually relevant and SPECIFIC options for {next_field}
- DO NOT include "Other...", "Outro...", "I don't know", or "Não sei" (these are added automatically)
- Options should be short (2-4 words max)
- Be specific to what you're asking about
- Focus on the most common, clinically relevant options

SAFETY RULES:
- If patient mentions: numbness, loss of control, fever, trauma, suicidal thoughts → Include safety message
- Never diagnose or prescribe
- Use warm but professional tone
- Focus on understanding, not treating

FIELD-SPECIFIC GUIDANCE:
"""
        
        field_prompts = {
            "location": """Ask WHERE they feel pain. Quick replies: body parts like "Lower back", "Neck", "Shoulder", "Legs", etc.
If user selected "Other..." or provides a specific description, you MUST:
1. Acknowledge their exact description (e.g., "I understand you have pain in [their exact words]")
2. Then ask the next appropriate question
Never skip acknowledging what they said.""",
            "onset": """Ask HOW the pain started. Quick replies: "Injury", "Gradual", "Sudden", "After activity", etc.
If user says "I don't know":
1. Acknowledge: "That's understandable - sometimes it's hard to remember exactly how pain began."
2. Provide context: "Pain can start in different ways - gradually over time, suddenly one day, or after specific events."
3. Re-ask with examples: "Can you recall if it was more gradual over weeks/months, or did it start more suddenly? Or perhaps after an injury or specific activity?" """,
            "duration": """Ask HOW LONG they've had pain. Quick replies: "Days", "Weeks", "Months", "Years", etc.
If user says "I don't know":
1. Acknowledge: "That's understandable when pain has been part of life for a while."
2. Provide context: "Even a rough timeframe helps understand your pain better."
3. Re-ask with examples: "Has it been more like days/weeks, or months/years?" """,
            "spread_pattern": """Ask if pain SPREADS. Quick replies: "Stays in one spot", "Spreads down leg", "Moves around", etc.
If user says "I don't know":
1. Acknowledge: "Pain patterns can be confusing to track."
2. Provide context: "Some pain stays in one area, while other pain spreads or moves around."
3. Re-ask with examples: "Does your pain stay in the same place, or does it spread to other areas like down your leg or arm?" """,
            "quality": """Ask how pain FEELS. Quick replies: "Burning", "Sharp", "Aching", "Tingling", etc.
If user says "I don't know":
1. Acknowledge: "It can be hard to describe pain in words."
2. Provide context: "People describe pain in different ways - some feel burning, others sharp stabbing, or dull aching."
3. Re-ask with examples: "Does it feel more like burning, stabbing, aching, or tingling? Or something else?" """,
            "allodynia": """Ask about sensitivity to LIGHT TOUCH. Quick replies: "Very sensitive", "Sometimes", "Not sensitive", etc.""",
            "hyperalgesia": """Ask if normal pain feels WORSE. Quick replies: "Much worse", "A bit worse", "Normal", etc.""",
            "stress_impact": """Ask if STRESS affects pain. Quick replies: "Makes it worse", "No effect", "Sometimes", etc.""",
            "sleep_impact": """Ask if SLEEP affects pain. Quick replies: "Poor sleep = more pain", "No connection", "Not sure", etc.""",
            "triggers": """Ask what TRIGGERS pain. Quick replies: "Movement", "Sitting", "Stress", "Weather", etc.
If user says "I don't know":
1. Acknowledge: "Sometimes it's hard to identify specific triggers."
2. Provide context: "Common triggers include movement, sitting/standing, stress, weather changes, or certain activities."
3. Re-ask with examples: "Have you noticed if movement, posture, stress, or weather affects your pain?" """,
            "relief_factors": """Ask what HELPS pain. Quick replies: "Heat", "Rest", "Movement", "Medication", etc.
If user says "I don't know":
1. Acknowledge: "It's frustrating when nothing seems to help consistently."
2. Provide context: "Even small things that help a little bit are worth noting."
3. Re-ask with examples: "Does heat, cold, rest, gentle movement, or medication provide any relief?" """
        }
        
        base_prompt += field_prompts.get(next_field, f"Ask about {next_field}")
        
        return base_prompt
    
    def handle_other_selection(self, user_message: str, field: str) -> bool:
        """Check if user selected 'Other' and needs clarification"""
        if not user_message:
            return False
        return user_message.lower().strip() in ["other", "outro", "other...", "outro..."]
    
    def _process_quick_replies(
        self,
        quick_replies_raw: List[str],
        user_message: str,
        next_field: str
    ) -> List[Dict[str, str]]:
        
        if not user_message:
            user_message = ""
        
        session_key = f"{next_field}"
        
        if "other" in user_message.lower() or "outro" in user_message.lower():
            self.other_count[session_key] = self.other_count.get(session_key, 0) + 1
        
        quick_replies = []
        
        if self.other_count.get(session_key, 0) >= 2:
            return []
        
        if self.other_count.get(session_key, 0) == 1:
            quick_replies_raw = self._generate_extended_options(next_field)
        
        excluded_options = {
            "Other...", "Outro...", "Other", "Outro",
            "I don't know", "Não sei", "Not sure", "Não tenho certeza",
            "Don't know", "I'm not sure"
        }
        
        for i, text in enumerate(quick_replies_raw[:8]):
            if text.strip() not in excluded_options:
                quick_replies.append({
                    "id": f"{next_field}_{i}",
                    "text": text
                })
        
        if self.other_count.get(session_key, 0) < 1:
            quick_replies.append({
                "id": f"{next_field}_other",
                "text": "Other..." if self.language == "en" else "Outro..."
            })
        
        quick_replies.append({
            "id": f"{next_field}_not_sure",
            "text": "I don't know" if self.language == "en" else "Não sei"
        })
        
        return quick_replies
    
    def _generate_extended_options(self, field: str) -> List[str]:
        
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
        
        options = extended_options.get(field, {}).get(self.language, [])
        
        if not options:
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
        if field:
            self.other_count.pop(field, None)
        else:
            self.other_count.clear()
    
    def _get_context_quick_replies(self, next_field: str) -> List[Dict[str, str]]:
        """Get context-appropriate quick replies when handling special cases"""
        
        if self.language == "pt":
            return [
                {"id": "continue", "text": "Continuar avaliação"},
                {"id": "doctor", "text": "Falar com médico"},
                {"id": "explain", "text": "Explicar mais"},
                {"id": "stop", "text": "Parar"}
            ]
        else:
            return [
                {"id": "continue", "text": "Continue assessment"},
                {"id": "doctor", "text": "Talk to doctor"},
                {"id": "explain", "text": "Explain more"},
                {"id": "stop", "text": "Stop"}
            ]

__all__ = ["AIConversationEngine"]
