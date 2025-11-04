"""
AI Data Extractor for Pain Assessment
Uses GPT-4o-mini to understand and extract structured data from patient messages
"""

import json
from typing import Dict, Any, Optional, Tuple
from openai import OpenAI
from app.core.config import settings


class AIDataExtractor:
    """
    Extracts structured pain assessment data from patient messages using AI
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o-mini"
    
    def extract_field_data(
        self,
        user_message: str,
        field_name: str,
        conversation_context: str = ""
    ) -> Tuple[Any, float]:
        """
        Extract specific field data from user message
        
        Returns: (extracted_value, confidence_score)
        """
        
        extraction_prompts = {
            "location": """Extract the BODY LOCATION where the patient feels pain.
Return the primary location mentioned. Examples: "lower_back", "neck", "shoulder", "legs", "head", etc.
If multiple locations, return the main one.""",
            
            "onset": """Extract HOW the pain STARTED.
Return one of: "injury" (trauma/accident), "gradual" (slow development), "sudden" (quick onset), "activity" (after specific activity), "unknown".""",
            
            "duration": """Extract HOW LONG the patient has had pain.
Return in format: "X_days", "X_weeks", "X_months", "X_years" or "episodic" if it comes and goes.
Examples: "3_months", "2_years", "episodic".""",
            
            "spread_pattern": """Extract if/how pain SPREADS.
Return: "localized" (stays in one place), "radiating_leg" (down leg), "radiating_arm" (down arm), "spreading" (to nearby areas), "wandering" (moves around), "none".""",
            
            "quality": """Extract pain QUALITY/SENSATION descriptors.
Return as array of descriptors found. Examples: ["burning", "sharp", "tingling", "aching", "throbbing", "stabbing", "numbness"].""",
            
            "allodynia": """Detect if patient has ALLODYNIA (pain from light touch).
Return: true (if light touch is painful), false (if not mentioned or normal), or null (if unclear).""",
            
            "hyperalgesia": """Detect if patient has HYPERALGESIA (increased pain sensitivity).
Return: true (if normal pain feels worse), false (if not mentioned), or null (if unclear).""",
            
            "stress_impact": """Extract if STRESS affects their pain.
Return: true (stress worsens pain), false (no effect), or null (unclear/not mentioned).""",
            
            "sleep_impact": """Extract if SLEEP quality affects their pain.
Return: true (poor sleep worsens pain), false (no effect), or null (unclear/not mentioned).""",
            
            "triggers": """Extract what TRIGGERS or worsens their pain.
Return as array. Examples: ["sitting", "cold_weather", "movement", "stress", "standing"].""",
            
            "relief_factors": """Extract what provides RELIEF from pain.
Return as array. Examples: ["heat", "rest", "movement", "medication", "massage"]."""
        }
        
        prompt = extraction_prompts.get(field_name, f"Extract {field_name} from the message.")
        
        system_prompt = f"""You are a medical data extraction AI. Extract structured data from patient messages.
        
EXTRACTION TASK: {prompt}

IMPORTANT:
- Extract ONLY what is explicitly stated or clearly implied
- Return null if information is not present
- Use confidence score 0.0-1.0 based on clarity
- Consider the conversation context if provided

Response format:
{{
    "value": <extracted_value>,
    "confidence": <0.0-1.0>,
    "raw_text": "<relevant part of message>"
}}"""

        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        if conversation_context:
            messages.append({
                "role": "assistant", 
                "content": f"Previous context: {conversation_context}"
            })
        
        messages.append({"role": "user", "content": user_message})
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=200,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(completion.choices[0].message.content)
            
            value = result.get("value")
            confidence = result.get("confidence", 0.5)
            
            return value, confidence
            
        except Exception as e:
            print(f"Extraction error for {field_name}: {str(e)}")
            return None, 0.0
    
    def analyze_message_intent(
        self,
        user_message: str,
        current_field: str
    ) -> Dict[str, Any]:
        """
        Analyze user message to understand intent and extract relevant data
        """
        
        prompt = f"""Analyze this patient message for pain assessment.

Current question is about: {current_field}

Determine:
1. Is the patient answering the current question?
2. Are they asking for clarification?
3. Are they providing additional relevant information?
4. Are they expressing distress or requesting help?
5. Did they select "Other" or indicate they want different options?

Return as JSON:
{{
    "answering_question": true/false,
    "asking_clarification": true/false,
    "additional_info": "any extra relevant details",
    "distress_level": "none/mild/moderate/severe",
    "wants_other_options": true/false,
    "relevant_data": {{extracted data if any}}
}}"""

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are analyzing patient messages for a pain assessment chatbot."},
                    {"role": "user", "content": f"{prompt}\n\nMessage: {user_message}"}
                ],
                temperature=0.3,
                max_tokens=300,
                response_format={"type": "json_object"}
            )
            
            return json.loads(completion.choices[0].message.content)
            
        except Exception as e:
            print(f"Intent analysis error: {str(e)}")
            return {
                "answering_question": True,
                "asking_clarification": False,
                "additional_info": "",
                "distress_level": "none",
                "wants_other_options": False,
                "relevant_data": {}
            }
    
    def extract_complete_assessment(
        self,
        conversation_history: list
    ) -> Dict[str, Any]:
        """
        Extract all assessment data from complete conversation
        """
        
        # Build conversation text
        conversation_text = "\n".join([
            f"{msg.get('role', 'user')}: {msg.get('content', '')}"
            for msg in conversation_history
        ])
        
        prompt = """Extract all pain assessment data from this conversation.

Return comprehensive JSON with all found data:
{
    "location": "primary pain location",
    "onset": "how pain started",
    "duration": "how long they've had pain",
    "spread_pattern": "if/how pain spreads",
    "quality": ["pain descriptors"],
    "intensity": "1-10 if mentioned",
    "allodynia": true/false/null,
    "hyperalgesia": true/false/null,
    "sensory_symptoms": ["any sensory issues"],
    "stress_impact": true/false/null,
    "sleep_impact": true/false/null,
    "triggers": ["what worsens pain"],
    "relief_factors": ["what helps pain"],
    "functional_impact": "how pain affects daily life",
    "emotional_impact": "psychological effects",
    "medical_history": "relevant conditions/treatments",
    "red_flags": ["any concerning symptoms"]
}"""

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Extract structured medical data from patient conversations."},
                    {"role": "user", "content": f"{prompt}\n\nConversation:\n{conversation_text}"}
                ],
                temperature=0.3,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            return json.loads(completion.choices[0].message.content)
            
        except Exception as e:
            print(f"Complete extraction error: {str(e)}")
            return {}
    
    def validate_extracted_data(
        self,
        field: str,
        value: Any
    ) -> bool:
        """
        Validate that extracted data makes sense for the field
        """
        
        validation_rules = {
            "location": lambda v: isinstance(v, str) and len(v) > 0,
            "onset": lambda v: v in ["injury", "gradual", "sudden", "activity", "unknown"],
            "duration": lambda v: isinstance(v, str) and ("_" in v or v == "episodic"),
            "spread_pattern": lambda v: isinstance(v, str),
            "quality": lambda v: isinstance(v, list) and len(v) > 0,
            "allodynia": lambda v: v in [True, False, None],
            "hyperalgesia": lambda v: v in [True, False, None],
            "stress_impact": lambda v: v in [True, False, None],
            "sleep_impact": lambda v: v in [True, False, None],
            "triggers": lambda v: isinstance(v, list),
            "relief_factors": lambda v: isinstance(v, list)
        }
        
        validator = validation_rules.get(field, lambda v: v is not None)
        
        try:
            return validator(value)
        except:
            return False


__all__ = ["AIDataExtractor"]
