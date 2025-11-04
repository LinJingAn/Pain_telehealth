"""
Conversation State Machine for Pain Telehealth
Implements the 3-sequence diagnostic intake system as per project requirements
"""

from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from datetime import datetime


class ConversationState(Enum):
    """State machine states as per implementation document"""
    GREETING = "greeting"
    SEQ1_CAUSE_SPREAD = "seq1_cause_spread"
    SEQ2_HYPERSENSITIVITY = "seq2_hypersensitivity"
    SEQ3_MODULATION = "seq3_modulation"
    REPORT_READY = "report_ready"
    EDUCATION_CONSENT = "education_consent"
    EDUCATION = "education"
    SAFETY_INTERRUPT = "safety_interrupt"
    COMPLETED = "completed"


class DiagnosticSequence:
    """Manages the three diagnostic sequences for pain assessment"""
    
    def __init__(self):
        self.sequences = {
            "sequence_1": {
                "name": "Cause & Spread",
                "goal": "Hypothesis: tissue vs nerve vs CNS",
                "required_data": ["location", "onset", "duration", "spread_pattern", "quality"],
                "collected_data": {}
            },
            "sequence_2": {
                "name": "Hypersensitivity",
                "goal": "Central/Peripheral Sensitization",
                "required_data": ["allodynia", "hyperalgesia", "sensory_symptoms"],
                "collected_data": {}
            },
            "sequence_3": {
                "name": "Modulators",
                "goal": "CNS or lifestyle-related signals",
                "required_data": ["sleep_impact", "stress_impact", "triggers", "relief_factors"],
                "collected_data": {}
            }
        }
        
    def is_sequence_complete(self, sequence_name: str) -> bool:
        """Check if a sequence has collected all required data"""
        seq = self.sequences.get(sequence_name, {})
        required = seq.get("required_data", [])
        collected = seq.get("collected_data", {})
        return all(field in collected for field in required)
    
    def add_data(self, sequence_name: str, field: str, value: Any):
        """Add collected data to a sequence"""
        if sequence_name in self.sequences:
            self.sequences[sequence_name]["collected_data"][field] = value
    
    def get_next_required_field(self, sequence_name: str) -> Optional[str]:
        """Get the next field that needs to be collected for a sequence"""
        seq = self.sequences.get(sequence_name, {})
        required = seq.get("required_data", [])
        collected = seq.get("collected_data", {})
        
        for field in required:
            if field not in collected:
                return field
        return None


class ConversationStateMachine:
    """
    Main state machine for conversation flow
    Implements the exact flow from the implementation document
    """
    
    def __init__(self, language: str = "pt"):
        self.current_state = ConversationState.GREETING
        self.language = language
        self.diagnostic = DiagnosticSequence()
        self.conversation_data = {
            "pain_profile": {},
            "safety_flags": [],
            "messages": [],
            "quick_replies_used": [],
            "timestamp_start": datetime.now().isoformat()
        }
        
    def transition(self, next_state: ConversationState) -> bool:
        """
        Transition to next state if valid
        Returns True if transition successful, False otherwise
        """
        valid_transitions = {
            ConversationState.GREETING: [ConversationState.SEQ1_CAUSE_SPREAD, ConversationState.SAFETY_INTERRUPT],
            ConversationState.SEQ1_CAUSE_SPREAD: [ConversationState.SEQ2_HYPERSENSITIVITY, ConversationState.SAFETY_INTERRUPT],
            ConversationState.SEQ2_HYPERSENSITIVITY: [ConversationState.SEQ3_MODULATION, ConversationState.SAFETY_INTERRUPT],
            ConversationState.SEQ3_MODULATION: [ConversationState.REPORT_READY, ConversationState.SAFETY_INTERRUPT],
            ConversationState.REPORT_READY: [ConversationState.EDUCATION_CONSENT, ConversationState.SAFETY_INTERRUPT],
            ConversationState.EDUCATION_CONSENT: [ConversationState.EDUCATION, ConversationState.COMPLETED],
            ConversationState.EDUCATION: [ConversationState.COMPLETED],
            ConversationState.SAFETY_INTERRUPT: [ConversationState.SEQ1_CAUSE_SPREAD, ConversationState.SEQ2_HYPERSENSITIVITY, 
                                                ConversationState.SEQ3_MODULATION, ConversationState.COMPLETED]
        }
        
        if next_state in valid_transitions.get(self.current_state, []):
            self.current_state = next_state
            return True
        return False
    
    def get_state_progress(self) -> Dict[str, Any]:
        """Get current progress through the diagnostic sequences"""
        return {
            "current_state": self.current_state.value,
            "sequence_1_complete": self.diagnostic.is_sequence_complete("sequence_1"),
            "sequence_2_complete": self.diagnostic.is_sequence_complete("sequence_2"),
            "sequence_3_complete": self.diagnostic.is_sequence_complete("sequence_3"),
            "can_generate_profile": (
                self.diagnostic.is_sequence_complete("sequence_1") and
                self.diagnostic.is_sequence_complete("sequence_2") and
                self.diagnostic.is_sequence_complete("sequence_3")
            )
        }
    
    def check_safety_triggers(self, user_message: str) -> Optional[Dict[str, Any]]:
        """
        Check for red flags and safety triggers in user message
        Returns safety event if triggered, None otherwise
        """
        # Red flag keywords that require immediate attention
        red_flags = {
            "pt": {
                "high_severity": [
                    "dormência nas pernas", "perda de controle", "bexiga", "intestino",
                    "febre", "calafrios", "acidente", "queda", "trauma"
                ],
                "emotional_distress": [
                    "não quero mais viver", "suicídio", "desistir", "sem esperança"
                ]
            },
            "en": {
                "high_severity": [
                    "leg numbness", "loss of control", "bladder", "bowel",
                    "fever", "chills", "accident", "fall", "trauma"
                ],
                "emotional_distress": [
                    "don't want to live", "suicide", "give up", "hopeless"
                ]
            }
        }
        
        message_lower = user_message.lower()
        lang_flags = red_flags.get(self.language, red_flags["en"])
        
        for flag in lang_flags["high_severity"]:
            if flag in message_lower:
                return {
                    "type": "red_flag",
                    "severity": "high",
                    "trigger": flag,
                    "action_required": "urgent_medical_care"
                }
        
        for flag in lang_flags["emotional_distress"]:
            if flag in message_lower:
                return {
                    "type": "emotional_distress",
                    "severity": "high",
                    "trigger": flag,
                    "action_required": "crisis_support"
                }
        
        return None
    
    def generate_pain_profile(self) -> Dict[str, Any]:
        """Generate the pain profile based on collected data"""
        profile = {
            "generated_at": datetime.now().isoformat(),
            "language": self.language,
            "pain_pattern": {
                "location": self.diagnostic.sequences["sequence_1"]["collected_data"].get("location"),
                "duration": self.diagnostic.sequences["sequence_1"]["collected_data"].get("duration"),
                "spread": self.diagnostic.sequences["sequence_1"]["collected_data"].get("spread_pattern"),
                "quality": self.diagnostic.sequences["sequence_1"]["collected_data"].get("quality")
            },
            "sensitization": {
                "allodynia": self.diagnostic.sequences["sequence_2"]["collected_data"].get("allodynia"),
                "hyperalgesia": self.diagnostic.sequences["sequence_2"]["collected_data"].get("hyperalgesia"),
                "sensory_symptoms": self.diagnostic.sequences["sequence_2"]["collected_data"].get("sensory_symptoms")
            },
            "modulators": {
                "stress_impact": self.diagnostic.sequences["sequence_3"]["collected_data"].get("stress_impact"),
                "sleep_impact": self.diagnostic.sequences["sequence_3"]["collected_data"].get("sleep_impact"),
                "triggers": self.diagnostic.sequences["sequence_3"]["collected_data"].get("triggers"),
                "relief": self.diagnostic.sequences["sequence_3"]["collected_data"].get("relief_factors")
            },
            "pain_driver_hypothesis": self._determine_pain_driver()
        }
        
        self.conversation_data["pain_profile"] = profile
        return profile
    
    def _determine_pain_driver(self) -> str:
        """
        Determine the pain driver based on collected data
        Returns: nociceptive, neuropathic, nociplastic, or mixed
        """
        indicators = {
            "nociceptive": 0,
            "neuropathic": 0,
            "nociplastic": 0
        }
        
        # Check sequence 1 data for neuropathic indicators
        quality = self.diagnostic.sequences["sequence_1"]["collected_data"].get("quality", [])
        if isinstance(quality, list):
            neuropathic_qualities = ["burning", "tingling", "electric", "shooting", "queimação", "formigamento", "elétrico", "pontada"]
            for q in quality:
                if any(nq in q.lower() for nq in neuropathic_qualities):
                    indicators["neuropathic"] += 1
        
        # Check sequence 2 data for nociplastic indicators
        if self.diagnostic.sequences["sequence_2"]["collected_data"].get("allodynia"):
            indicators["nociplastic"] += 1
        if self.diagnostic.sequences["sequence_2"]["collected_data"].get("hyperalgesia"):
            indicators["nociplastic"] += 1
            
        # Check sequence 3 data for central sensitization
        if self.diagnostic.sequences["sequence_3"]["collected_data"].get("stress_impact"):
            indicators["nociplastic"] += 1
        if self.diagnostic.sequences["sequence_3"]["collected_data"].get("sleep_impact"):
            indicators["nociplastic"] += 1
        
        # Determine primary driver
        max_indicator = max(indicators.values())
        if max_indicator == 0:
            return "undetermined"
        
        # Check for mixed presentation
        high_indicators = [k for k, v in indicators.items() if v >= max_indicator * 0.7]
        if len(high_indicators) > 1:
            return "mixed"
        
        return max(indicators, key=indicators.get)


class QuickReplyGenerator:
    """Generates contextual quick reply options based on state and question"""
    
    @staticmethod
    def get_quick_replies(state: ConversationState, question_type: str, language: str = "pt") -> List[Dict[str, str]]:
        """Generate quick replies based on current state and question"""
        
        quick_replies = {
            "location": {
                "pt": [
                    {"id": "lower_back", "text": "Lombar"},
                    {"id": "neck", "text": "Pescoço"},
                    {"id": "shoulder", "text": "Ombro"},
                    {"id": "legs", "text": "Pernas"},
                    {"id": "other", "text": "Outra área"},
                    {"id": "not_sure", "text": "Não tenho certeza"}
                ],
                "en": [
                    {"id": "lower_back", "text": "Lower back"},
                    {"id": "neck", "text": "Neck"},
                    {"id": "shoulder", "text": "Shoulder"},
                    {"id": "legs", "text": "Legs"},
                    {"id": "other", "text": "Other area"},
                    {"id": "not_sure", "text": "Not sure"}
                ]
            },
            "onset": {
                "pt": [
                    {"id": "injury", "text": "Lesão"},
                    {"id": "gradual", "text": "Gradual"},
                    {"id": "not_sure", "text": "Não tenho certeza"},
                    {"id": "explain", "text": "Explique isso"}
                ],
                "en": [
                    {"id": "injury", "text": "Injury"},
                    {"id": "gradual", "text": "Gradual"},
                    {"id": "not_sure", "text": "Not sure"},
                    {"id": "explain", "text": "Explain this"}
                ]
            },
            "duration": {
                "pt": [
                    {"id": "lt_1w", "text": "Menos de uma semana"},
                    {"id": "1_4w", "text": "1-4 semanas"},
                    {"id": "1_3m", "text": "1-3 meses"},
                    {"id": "gt_3m", "text": "Mais de 3 meses"},
                    {"id": "episodic", "text": "Vai e volta"},
                    {"id": "not_sure", "text": "Não tenho certeza"},
                    {"id": "explain", "text": "O que isso significa?"}
                ],
                "en": [
                    {"id": "lt_1w", "text": "Less than a week"},
                    {"id": "1_4w", "text": "1-4 weeks"},
                    {"id": "1_3m", "text": "1-3 months"},
                    {"id": "gt_3m", "text": "More than 3 months"},
                    {"id": "episodic", "text": "It comes and goes"},
                    {"id": "not_sure", "text": "I'm not sure"},
                    {"id": "explain", "text": "What does this mean?"}
                ]
            },
            "spread": {
                "pt": [
                    {"id": "one_place", "text": "Fica em um lugar"},
                    {"id": "spreads_hip", "text": "Espalha para o quadril"},
                    {"id": "down_one_leg", "text": "Desce por uma perna"},
                    {"id": "down_both_legs", "text": "Desce pelas duas pernas"},
                    {"id": "not_sure", "text": "Não tenho certeza"}
                ],
                "en": [
                    {"id": "one_place", "text": "Stays in one place"},
                    {"id": "spreads_hip", "text": "Spreads to hip"},
                    {"id": "down_one_leg", "text": "Down one leg"},
                    {"id": "down_both_legs", "text": "Down both legs"},
                    {"id": "not_sure", "text": "Not sure"}
                ]
            },
            "quality": {
                "pt": [
                    {"id": "burning", "text": "Queimação"},
                    {"id": "sharp", "text": "Aguda/Pontada"},
                    {"id": "tingling", "text": "Formigamento"},
                    {"id": "numbness", "text": "Dormência"},
                    {"id": "mixed", "text": "Mistura desses"},
                    {"id": "not_sure", "text": "Não tenho certeza"},
                    {"id": "explain", "text": "O que isso significa?"}
                ],
                "en": [
                    {"id": "burning", "text": "Burning"},
                    {"id": "sharp", "text": "Sharp/shooting"},
                    {"id": "tingling", "text": "Tingling"},
                    {"id": "numbness", "text": "Numbness"},
                    {"id": "mixed", "text": "Mix of these"},
                    {"id": "not_sure", "text": "Not sure"},
                    {"id": "explain", "text": "What do these mean?"}
                ]
            },
            "hypersensitivity": {
                "pt": [
                    {"id": "yes", "text": "Sim, muito sensível"},
                    {"id": "sometimes", "text": "Às vezes"},
                    {"id": "no", "text": "Não"},
                    {"id": "varies", "text": "Varia"},
                    {"id": "not_sure", "text": "Não tenho certeza"}
                ],
                "en": [
                    {"id": "yes", "text": "Yes, very sensitive"},
                    {"id": "sometimes", "text": "Sometimes"},
                    {"id": "no", "text": "No"},
                    {"id": "varies", "text": "It varies"},
                    {"id": "not_sure", "text": "Not sure"}
                ]
            },
            "modulators": {
                "pt": [
                    {"id": "stress_only", "text": "Apenas estresse"},
                    {"id": "sleep_only", "text": "Apenas sono ruim"},
                    {"id": "both", "text": "Ambos"},
                    {"id": "neither", "text": "Nenhum"},
                    {"id": "not_sure", "text": "Não tenho certeza"}
                ],
                "en": [
                    {"id": "stress_only", "text": "Stress only"},
                    {"id": "sleep_only", "text": "Poor sleep only"},
                    {"id": "both", "text": "Both"},
                    {"id": "neither", "text": "Neither"},
                    {"id": "not_sure", "text": "Not sure"}
                ]
            },
            "relief": {
                "pt": [
                    {"id": "heat", "text": "Calor"},
                    {"id": "rest", "text": "Descanso"},
                    {"id": "movement", "text": "Movimento leve"},
                    {"id": "nothing", "text": "Nada ajuda"},
                    {"id": "not_sure", "text": "Não tenho certeza"}
                ],
                "en": [
                    {"id": "heat", "text": "Heat"},
                    {"id": "rest", "text": "Rest"},
                    {"id": "movement", "text": "Gentle movement"},
                    {"id": "nothing", "text": "Nothing helps"},
                    {"id": "not_sure", "text": "Not sure"}
                ]
            },
            "safety": {
                "pt": [
                    {"id": "call_emergency", "text": "Ligar para emergência"},
                    {"id": "contact_doctor", "text": "Posso contatar meu médico"},
                    {"id": "have_help", "text": "Tenho ajuda por perto"},
                    {"id": "crisis_resources", "text": "Mostrar recursos de crise"},
                    {"id": "confused", "text": "Estou confuso / preciso de ajuda"}
                ],
                "en": [
                    {"id": "call_emergency", "text": "Call emergency services"},
                    {"id": "contact_doctor", "text": "I can contact my doctor"},
                    {"id": "have_help", "text": "I have help nearby"},
                    {"id": "crisis_resources", "text": "Show local crisis resources"},
                    {"id": "confused", "text": "I'm confused / need help"}
                ]
            }
        }
        
        return quick_replies.get(question_type, {}).get(language, [])


# Singleton instances
_state_machine_instance = None


def get_state_machine(language: str = "pt") -> ConversationStateMachine:
    """Get or create the conversation state machine singleton"""
    global _state_machine_instance
    if _state_machine_instance is None:
        _state_machine_instance = ConversationStateMachine(language)
    return _state_machine_instance


def reset_state_machine(language: str = "pt") -> ConversationStateMachine:
    """Reset and return a new state machine instance"""
    global _state_machine_instance
    _state_machine_instance = ConversationStateMachine(language)
    return _state_machine_instance
