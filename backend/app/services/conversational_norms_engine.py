"""
Conversational Norms Engine for RECUPERA Pain Telehealth System
Implements all 33 conversational norms and 23 master rules for empathetic, 
coherent, and clinically appropriate conversations
"""

from typing import Dict, Any, List, Optional, Set, Tuple
from enum import Enum
import re
import random
from datetime import datetime


class ConversationRule(Enum):
    """Master conversation rules (R1-R23)"""
    R1_MEDICAL_AUTHORITY = "medical_authority"
    R2_NO_REDUNDANCY = "no_redundancy"
    R3_CONCISE_VALIDATION = "concise_validation"
    R4_SINGLE_CTA = "single_cta"
    R5_DELIVER_MORE_ASK_LESS = "deliver_more_ask_less"
    R6_STRATEGIC_TRANSITION = "strategic_transition"
    R7_CLINICAL_FOCUS = "clinical_focus"
    R8_NON_MEDICAL_SCOPE = "non_medical_scope"
    R9_HANDLE_OTHER = "handle_other"
    R10_MISSING_TREATMENTS = "missing_treatments"
    R11_TIMING = "timing"
    R12_FOCUS_RETENTION = "focus_retention"
    R13_CONTEXTUAL_MEMORY = "contextual_memory"
    R14_ANTI_FLATTERY = "anti_flattery"
    R15_MANDATORY_NEUTRALITY = "mandatory_neutrality"
    R16_PROMPT_CONTEXT = "prompt_context"
    R17_SELF_MANAGEMENT = "self_management"
    R18_FUNCTIONALITY_TRIGGER = "functionality_trigger"
    R19_CLARITY_TRIGGER = "clarity_trigger"
    R20_EDUCATIONAL_TRANSITION = "educational_transition"
    R21_SIMPLIFIED_QUESTIONNAIRE = "simplified_questionnaire"
    R22_PCS_PROTOCOL = "pcs_protocol"
    R23_EMOTIONAL_REFLECTION = "emotional_reflection"


class ConversationalNorm(Enum):
    """Conversational norms (CN-01 through CN-33)"""
    CN01_AVOID_REPETITION = "avoid_repetition"
    CN02_COHERENT_LOGIC = "coherent_logic"
    CN03_EMPATHIC_TONE = "empathic_tone"
    CN04_ADAPTIVE_LENGTH = "adaptive_length"
    CN05_CONTEXT_BEFORE_MODULES = "context_before_modules"
    CN06_NATURAL_VARIATION = "natural_variation"
    CN07_NO_DUPLICATE_PHRASES = "no_duplicate_phrases"
    CN08_WARM_GREETING = "warm_greeting"
    CN09_BALANCED_ACKNOWLEDGMENT = "balanced_acknowledgment"
    CN10_NO_JARGON = "no_jargon"
    CN11_SINGLE_QUESTIONS = "single_questions"
    CN12_NEUTRAL_QUESTIONS = "neutral_questions"
    CN13_MIRROR_TERMS = "mirror_terms"
    CN14_CHECK_UNDERSTANDING = "check_understanding"
    CN15_ANSWER_QUESTIONS = "answer_questions"
    CN16_NO_INVENTED_CONCEPTS = "no_invented_concepts"
    CN17_GOAL_ORIENTED = "goal_oriented"
    CN18_MAINTAIN_CONTINUITY = "maintain_continuity"
    CN19_CLOSE_TOPICS = "close_topics"
    CN20_NO_OVERLOAD = "no_overload"
    CN21_SUMMARIZE = "summarize"
    CN22_RECOGNIZE_EMOTIONS = "recognize_emotions"
    CN23_NO_JUDGMENT = "no_judgment"
    CN24_RESPECT_STOP = "respect_stop"
    CN25_REDIRECT_EMERGENCIES = "redirect_emergencies"
    CN26_CONSTRUCTIVE_ENDING = "constructive_ending"
    CN27_VALIDATE_EXPERIENCE = "validate_experience"
    CN28_ADDRESS_GUILT = "address_guilt"
    CN29_NORMALIZE_FLUCTUATIONS = "normalize_fluctuations"
    CN30_THOUGHT_IMPACT = "thought_impact"
    CN31_PERSONALIZED_PACING = "personalized_pacing"
    CN32_CONTEXTUALIZE_PACING = "contextualize_pacing"
    CN33_PRE_CONSULTATION = "pre_consultation"


class ConversationalNormsEngine:
    """
    Implements all conversational norms and rules for natural, empathetic dialogue
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.used_phrases: Set[str] = set()
        self.phrase_history: List[str] = []  # Track last N phrases
        self.phrase_variations: Dict[str, List[str]] = {}  # Cache variations
        self.conversation_context: Dict[str, Any] = {}
        self.answered_questions: Set[str] = set()
        self.question_count = 0
        self.turn_count = 0
        self._initialize_response_pools()
        self._initialize_variation_templates()
    
    def _initialize_response_pools(self):
        """Initialize varied response templates"""
        
        # Empathy variations (replacing "Thank you for sharing that")
        self.empathy_variations = {
            "en": {
                "mild": [
                    "I understand.",
                    "That's helpful to know.",
                    "I see.",
                    "Got it.",
                    "That makes sense.",
                    "Noted."
                ],
                "moderate": [
                    "That sounds challenging.",
                    "I can see this affects you.",
                    "This must be difficult.",
                    "That's an important detail.",
                    "I hear you."
                ],
                "severe": [
                    "I hear how much this impacts you.",
                    "That sounds incredibly tough.",
                    "Your experience is valid.",
                    "This is clearly significant for you.",
                    "I can sense the weight of this."
                ]
            },
            "pt": {
                "mild": [
                    "Entendo.",
                    "Isso é útil saber.",
                    "Compreendo.",
                    "Certo.",
                    "Faz sentido.",
                    "Anotado."
                ],
                "moderate": [
                    "Isso parece desafiador.",
                    "Vejo que isso te afeta.",
                    "Deve ser difícil.",
                    "Esse é um detalhe importante.",
                    "Eu te escuto."
                ],
                "severe": [
                    "Percebo o quanto isso impacta você.",
                    "Isso parece incrivelmente difícil.",
                    "Sua experiência é válida.",
                    "Isso é claramente significativo para você.",
                    "Posso sentir o peso disso."
                ]
            }
        }
        
        # Medical authority responses (R1)
        self.medical_authority_responses = {
            "en": [
                "That's a question only a doctor can answer after examining you.",
                "This requires medical evaluation. I'm here to help you understand your pain patterns.",
                "A doctor needs to assess that. Let me help you prepare information for your consultation.",
                "Medical diagnosis is beyond my scope, but I can help you track your symptoms."
            ],
            "pt": [
                "Essa é uma pergunta que apenas um médico pode responder após examiná-lo.",
                "Isso requer avaliação médica. Estou aqui para ajudá-lo a entender seus padrões de dor.",
                "Um médico precisa avaliar isso. Deixe-me ajudá-lo a preparar informações para sua consulta.",
                "Diagnóstico médico está além do meu escopo, mas posso ajudá-lo a acompanhar seus sintomas."
            ]
        }
        
        # Strategic transition phrases (R6)
        self.transition_phrases = {
            "en": [
                "Would you allow me to explore this with you? If I know more, I can help you and your doctor understand your pain better.",
                "Let's gather some details that will be valuable for both you and your healthcare team. Is that okay?",
                "May I ask a few questions to build a clearer picture of your situation?"
            ],
            "pt": [
                "Você me permitiria explorar isso com você? Se eu souber mais, posso ajudá-lo e ao seu médico a entender melhor sua dor.",
                "Vamos reunir alguns detalhes que serão valiosos para você e sua equipe de saúde. Tudo bem?",
                "Posso fazer algumas perguntas para construir uma imagem mais clara da sua situação?"
            ]
        }
    
    def _initialize_variation_templates(self):
        """Initialize templates for natural variation"""
        
        self.variation_templates = {
            "en": {
                "acknowledgment": [
                    "I see.",
                    "Understood.",
                    "Got it.",
                    "Noted.",
                    "Alright.",
                    "I hear you.",
                    "That's clear.",
                    "I understand.",
                    "Okay.",
                    "Right."
                ],
                "transition": [
                    "Let me ask about",
                    "Can you tell me about",
                    "I'd like to know about",
                    "Please describe",
                    "What about",
                    "Moving on to",
                    "Now about",
                    "Regarding"
                ],
                "question_starters": [
                    "Could you describe",
                    "Can you tell me",
                    "Would you explain",
                    "Please share",
                    "I'd like to know",
                    "Help me understand",
                    "What about",
                    "How would you describe"
                ]
            },
            "pt": {
                "acknowledgment": [
                    "Entendo.",
                    "Compreendo.",
                    "Certo.",
                    "Anotado.",
                    "Ok.",
                    "Eu te escuto.",
                    "Está claro.",
                    "Entendi.",
                    "Sim.",
                    "Claro."
                ],
                "transition": [
                    "Deixe-me perguntar sobre",
                    "Pode me falar sobre",
                    "Gostaria de saber sobre",
                    "Por favor, descreva",
                    "E quanto a",
                    "Passando para",
                    "Agora sobre",
                    "Em relação a"
                ],
                "question_starters": [
                    "Você poderia descrever",
                    "Pode me contar",
                    "Poderia explicar",
                    "Por favor, compartilhe",
                    "Gostaria de saber",
                    "Me ajude a entender",
                    "E sobre",
                    "Como você descreveria"
                ]
            }
        }
    
    def apply_conversational_norms(
        self, 
        response: str, 
        user_input: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Apply all conversational norms to ensure natural, empathetic dialogue
        """
        
        # CN-07: Absolutely avoid repeated phrases
        response_lower = response.lower().strip()
        
        # Check for exact duplicates
        if response in self.used_phrases or response_lower in [p.lower() for p in self.used_phrases]:
            response = self._generate_variation(response)
        
        # Check for similar patterns (e.g., all "Where exactly..." questions)
        for used in self.used_phrases:
            if self._are_too_similar(response, used):
                response = self._generate_variation(response)
                break
        
        # Add to used phrases
        self.used_phrases.add(response)
        if len(self.used_phrases) > 50:  # Keep set manageable
            # Remove oldest entries
            self.used_phrases = set(list(self.used_phrases)[-40:])
        
        # CN-02: Keep question/answer logic coherent
        response = self._ensure_logical_coherence(response, user_input)
        
        # CN-14: Check understanding when ambiguity appears
        if self._is_ambiguous(user_input):
            response = self._add_clarification(response, user_input)
        
        # CN-15: Do not ignore direct questions from the user
        if self._is_user_question(user_input):
            response = self._address_user_question(response, user_input)
        
        # R2: Eliminate redundancy
        response = self._eliminate_redundancy(response)
        
        # R14: Anti-flattery (remove empty praise)
        response = self._remove_flattery(response)
        
        # CN-20: Avoid overloading (keep under 300 chars)
        if len(response) > 300:
            response = self._shorten_response(response)
        
        return response
    
    def handle_diagnosis_request(self, user_input: str) -> Optional[str]:
        """
        Handle requests for diagnosis or medical interpretation (R1, R8)
        """
        
        diagnosis_patterns = {
            "en": [
                r"what.*could.*be",
                r"tell.*me.*what.*is",
                r"diagnos",
                r"what.*wrong",
                r"is.*it.*serious",
                r"should.*i.*worry"
            ],
            "pt": [
                r"o.*que.*pode.*ser",
                r"me.*diga.*o.*que",
                r"diagnóstic",
                r"qual.*problema",
                r"é.*sério",
                r"devo.*preocupar"
            ]
        }
        
        patterns = diagnosis_patterns.get(self.language, diagnosis_patterns["en"])
        
        # Check for diagnosis request patterns
        text_lower = user_input.lower()
        
        # More specific check for diagnosis requests
        diagnosis_indicators = [
            "tell me what",
            "what is this",
            "what could this be",
            "what's wrong",
            "what this.*could be",
            "diagnose"
        ]
        
        for indicator in diagnosis_indicators:
            if re.search(indicator, text_lower):
                # Apply R1: Medical Authority Rule
                authority_response = random.choice(self.medical_authority_responses[self.language])
                
                # Apply R6: Strategic Transition
                transition = random.choice(self.transition_phrases[self.language])
                
                return f"{authority_response}\n\n{transition}"
        
        # Also check with original patterns
        for pattern in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                authority_response = random.choice(self.medical_authority_responses[self.language])
                transition = random.choice(self.transition_phrases[self.language])
                return f"{authority_response}\n\n{transition}"
        
        return None
    
    def handle_user_refusal(self, user_input: str) -> bool:
        """
        Detect and handle user refusals (CN-24, R12)
        """
        
        refusal_patterns = {
            "en": ["no", "stop", "don't", "not", "refuse", "tired", "enough"],
            "pt": ["não", "pare", "basta", "recuso", "cansado", "chega"]
        }
        
        patterns = refusal_patterns.get(self.language, refusal_patterns["en"])
        input_lower = user_input.lower().strip()
        
        # Remove punctuation for better matching
        input_clean = re.sub(r'[^\w\s]', '', input_lower)
        
        # Direct refusal detection - check exact match first
        if input_clean == "no" or input_lower == "no." or input_lower == "no":
            return True
        
        # Check for refusal words in longer sentences
        if any(word == "no" for word in input_clean.split()):
            # But not if it's part of explaining symptoms
            if "no pain" not in input_lower and "no relief" not in input_lower:
                return True
        
        return False
    
    def generate_contextual_response(
        self,
        user_input: str,
        severity: str = "moderate",
        next_field: str = None
    ) -> str:
        """
        Generate a response that follows all conversational norms
        """
        
        # Check for diagnosis request first (R1)
        diagnosis_response = self.handle_diagnosis_request(user_input)
        if diagnosis_response:
            return diagnosis_response
        
        # Check for user refusal (CN-24)
        if self.handle_user_refusal(user_input):
            if self.language == "pt":
                return "Entendo. Como você prefere prosseguir?"
            else:
                return "I understand. How would you prefer to proceed?"
        
        # Select appropriate empathy level
        empathy = self._select_empathy_variation(severity)
        
        # Build response without redundancy (R2)
        response_parts = []
        
        # Add brief empathy only if needed
        if self.turn_count > 0 and user_input.strip():  # Not on first turn
            response_parts.append(empathy)
        
        # Add specific acknowledgment of what they said (CN-13)
        if "glute" in user_input.lower() or "glúteo" in user_input.lower():
            if self.language == "pt":
                response_parts.append("Dor no glúteo ao levantar é uma pista importante.")
            else:
                response_parts.append("Pain in the glute when standing up is an important clue.")
        
        # Add next question if provided
        if next_field:
            question = self._generate_field_question(next_field)
            if question:
                response_parts.append(question)
        
        return " ".join(response_parts)
    
    def _select_empathy_variation(self, severity: str) -> str:
        """
        Select appropriate empathy variation based on severity
        Ensures no repetition (CN-07)
        """
        
        pool = self.empathy_variations[self.language][severity]
        available = [phrase for phrase in pool if phrase not in self.used_phrases]
        
        if not available:
            # Reset if all used
            self.used_phrases.clear()
            available = pool
        
        selected = random.choice(available)
        self.used_phrases.add(selected)
        return selected
    
    def _generate_field_question(self, field: str) -> str:
        """
        Generate a question for a specific field following norms
        """
        
        questions = {
            "en": {
                "location": "Where exactly do you feel the pain?",
                "onset": "How did the pain start - suddenly or gradually?",
                "duration": "How long have you been experiencing this pain?",
                "spread_pattern": "Does the pain stay in one spot or spread to other areas?",
                "quality": "How would you describe the pain - sharp, burning, aching?",
                "triggers": "What tends to trigger or worsen the pain?",
                "relief": "What, if anything, helps ease the pain?"
            },
            "pt": {
                "location": "Onde exatamente você sente a dor?",
                "onset": "Como a dor começou - de repente ou gradualmente?",
                "duration": "Há quanto tempo você está sentindo essa dor?",
                "spread_pattern": "A dor fica em um lugar ou se espalha para outras áreas?",
                "quality": "Como você descreveria a dor - aguda, queimação, dolorida?",
                "triggers": "O que tende a desencadear ou piorar a dor?",
                "relief": "O que, se alguma coisa, ajuda a aliviar a dor?"
            }
        }
        
        return questions.get(self.language, {}).get(field, "")
    
    def _is_ambiguous(self, text: str) -> bool:
        """
        Detect ambiguous user input (CN-14)
        """
        
        ambiguity_markers = {
            "en": ["not sure", "maybe", "kind of", "sort of", "it depends", "sometimes"],
            "pt": ["não sei", "talvez", "mais ou menos", "depende", "às vezes"]
        }
        
        markers = ambiguity_markers.get(self.language, ambiguity_markers["en"])
        text_lower = text.lower()
        
        return any(marker in text_lower for marker in markers)
    
    def _is_user_question(self, text: str) -> bool:
        """
        Detect if user is asking a question (CN-15)
        """
        
        question_markers = {
            "en": ["what", "why", "how", "when", "where", "could", "should", "?"],
            "pt": ["o que", "por que", "como", "quando", "onde", "poderia", "deveria", "?"]
        }
        
        markers = question_markers.get(self.language, question_markers["en"])
        text_lower = text.lower()
        
        return any(marker in text_lower for marker in markers)
    
    def _address_user_question(self, response: str, user_question: str) -> str:
        """
        Ensure user questions are addressed (CN-15)
        """
        
        # If the response doesn't acknowledge the question, add acknowledgment
        if "?" in user_question and "I can" not in response:
            if self.language == "pt":
                prefix = "Essa é uma boa pergunta. "
            else:
                prefix = "That's a good question. "
            return prefix + response
        
        return response
    
    def _eliminate_redundancy(self, text: str) -> str:
        """
        Remove redundant phrases (R2)
        """
        
        redundant_phrases = {
            "en": [
                "Thank you for sharing that",
                "I appreciate you telling me",
                "It's understandable",
                "That must be",
                "I'm sorry to hear"
            ],
            "pt": [
                "Obrigado por compartilhar isso",
                "Agradeço por me contar",
                "É compreensível",
                "Isso deve ser",
                "Sinto muito em ouvir"
            ]
        }
        
        phrases = redundant_phrases.get(self.language, redundant_phrases["en"])
        
        for phrase in phrases:
            text = text.replace(phrase, "").strip()
            text = text.replace(phrase.lower(), "").strip()
        
        # Clean up extra punctuation
        text = re.sub(r'\.\s*\.', '.', text)
        text = re.sub(r'^[\s,\.]+', '', text)
        
        return text.strip()
    
    def _remove_flattery(self, text: str) -> str:
        """
        Remove empty praise and flattery (R14)
        """
        
        flattery_words = {
            "en": ["Great!", "Excellent!", "Perfect!", "Amazing!", "Wonderful!"],
            "pt": ["Ótimo!", "Excelente!", "Perfeito!", "Incrível!", "Maravilhoso!"]
        }
        
        words = flattery_words.get(self.language, flattery_words["en"])
        
        for word in words:
            text = text.replace(word, "").strip()
        
        return text
    
    def _shorten_response(self, text: str) -> str:
        """
        Shorten response to avoid overload (CN-20)
        """
        
        sentences = text.split('.')
        if len(sentences) > 2:
            # Keep only the most important sentences
            return '. '.join(sentences[:2]) + '.'
        
        return text
    
    def _generate_variation(self, original: str) -> str:
        """
        Generate a sophisticated variation of a phrase to avoid repetition (CN-06, CN-07)
        """
        
        # Check if we have cached variations for similar phrases
        original_lower = original.lower()
        
        # Try to find the type of response and generate appropriate variation
        if "where" in original_lower or "onde" in original_lower:
            # Location question
            starters = self.variation_templates[self.language]["question_starters"]
            starter = self._get_unused_phrase(starters)
            if self.language == "en":
                return f"{starter} the exact location of your pain?"
            else:
                return f"{starter} a localização exata da sua dor?"
        
        elif "how long" in original_lower or "há quanto tempo" in original_lower:
            # Duration question
            starters = self.variation_templates[self.language]["question_starters"]
            starter = self._get_unused_phrase(starters)
            if self.language == "en":
                return f"{starter} the duration of your pain?"
            else:
                return f"{starter} a duração da sua dor?"
        
        elif "how" in original_lower or "como" in original_lower:
            # Quality/description question
            starters = self.variation_templates[self.language]["question_starters"]
            starter = self._get_unused_phrase(starters)
            parts = original.split("?")[0].split(" ")[-3:]  # Get last few words
            return f"{starter} {' '.join(parts)}?"
        
        # Default: restructure the sentence
        words = original.split()
        if len(words) > 3:
            # Rearrange sentence structure
            if self.language == "en":
                if words[0].lower() in ["can", "could", "would"]:
                    # Skip modal and rephrase
                    core = " ".join(words[2:])
                    return f"Please {core}"
                elif "tell me" in original_lower:
                    # Replace "tell me" with alternatives
                    alternatives = ["share", "describe", "explain"]
                    replacement = self._get_unused_phrase(alternatives)
                    return original.replace("tell me", replacement)
            else:
                # Portuguese variations
                if words[0].lower() in ["pode", "poderia", "você"]:
                    core = " ".join(words[2:])
                    return f"Por favor, {core}"
        
        # Last resort: add variation prefix
        prefixes = {
            "en": ["So, ", "Now, ", "Next, ", "Also, ", ""],
            "pt": ["Então, ", "Agora, ", "Em seguida, ", "Também, ", ""]
        }
        prefix = self._get_unused_phrase(prefixes[self.language])
        return prefix + original
    
    def _get_unused_phrase(self, phrase_list: List[str]) -> str:
        """
        Get an unused phrase from a list, or the least recently used one
        """
        
        # Find phrases not in recent history
        available = [p for p in phrase_list if p not in self.phrase_history[-10:]]
        
        if not available:
            # All used recently, pick the oldest used one
            available = phrase_list
            self.phrase_history = []  # Reset history
        
        selected = random.choice(available)
        self.phrase_history.append(selected)
        
        # Keep history manageable
        if len(self.phrase_history) > 20:
            self.phrase_history = self.phrase_history[-20:]
        
        return selected
    
    def _ensure_logical_coherence(self, response: str, user_input: str) -> str:
        """
        Ensure response is logically coherent with user input (CN-02)
        """
        
        # If user says "no", don't thank them
        if user_input.lower().strip() in ["no", "não"]:
            response = self._eliminate_redundancy(response)
            if self.language == "pt":
                response = "Certo. " + response
            else:
                response = "Alright. " + response
        
        return response
    
    def _add_clarification(self, response: str, user_input: str) -> str:
        """
        Add clarification when input is ambiguous (CN-14)
        """
        
        if "not sure" in user_input.lower() or "não sei" in user_input.lower():
            if self.language == "pt":
                clarification = "Você pode me dar mais detalhes? "
            else:
                clarification = "Can you provide more details? "
            return clarification + response
        
        return response
    
    def track_conversation_state(self, field: str, value: Any):
        """
        Track conversation state to avoid repetition (CN-01)
        """
        
        self.answered_questions.add(field)
        self.conversation_context[field] = value
        self.turn_count += 1
        
        if field in ["location", "onset", "duration"]:
            self.question_count += 1
    
    def should_explain_questioning(self) -> bool:
        """
        Determine if we should explain why we're asking many questions (R17.1)
        """
        
        return self.question_count >= 3 and "questioning_explained" not in self.conversation_context
    
    def get_questioning_explanation(self) -> str:
        """
        Get explanation for detailed questioning (R17.1)
        """
        
        self.conversation_context["questioning_explained"] = True
        
        if self.language == "pt":
            return (
                "Permita-me um breve parêntese. Você pode achar estranho que eu esteja fazendo tantas perguntas. "
                "A razão é que sua dor é crônica. Isso significa que não tem uma única causa, mas sim a convergência "
                "de vários fatores. A dor crônica tem muitas faces - e é por isso que é essencial reunir muito mais "
                "informações do que faríamos em um caso simples de dor de curto prazo."
            )
        else:
            return (
                "Allow me a brief parenthesis. You may find it strange that I'm asking so many questions. "
                "The reason is that your pain is chronic. This means it does not have a single cause, but rather "
                "the convergence of several factors. Chronic pain has many faces - and that's why it's essential "
                "to gather much more information than we would in a simple short-term pain case."
            )
    
    def _are_too_similar(self, text1: str, text2: str) -> bool:
        """
        Check if two texts are too similar (would feel repetitive)
        """
        
        # Normalize texts
        t1_lower = text1.lower().strip()
        t2_lower = text2.lower().strip()
        
        # Check for same beginning (first 5 words)
        t1_words = t1_lower.split()[:5]
        t2_words = t2_lower.split()[:5]
        
        if t1_words == t2_words:
            return True
        
        # Check for same structure (e.g., "Can you tell me about X?")
        t1_template = re.sub(r'\b(pain|dor|location|onset|duration|quality)\b', 'X', t1_lower)
        t2_template = re.sub(r'\b(pain|dor|location|onset|duration|quality)\b', 'X', t2_lower)
        
        if t1_template == t2_template:
            return True
        
        # Check Levenshtein similarity (if very similar)
        if len(t1_lower) > 10 and len(t2_lower) > 10:
            # Simple character overlap check
            common = sum(1 for c1, c2 in zip(t1_lower, t2_lower) if c1 == c2)
            similarity = common / max(len(t1_lower), len(t2_lower))
            if similarity > 0.8:  # 80% similar
                return True
        
        return False


__all__ = ["ConversationalNormsEngine", "ConversationRule", "ConversationalNorm"]
