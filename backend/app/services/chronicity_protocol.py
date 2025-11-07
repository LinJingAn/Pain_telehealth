"""
Chronicity Determination Protocol (R4.1) Implementation
Determines if pain is chronic or non-chronic based on 3 essential questions
"""

from typing import Dict, Any, Optional, Tuple
from enum import Enum
from datetime import datetime, timedelta


class ChronicityStatus(Enum):
    """Pain chronicity status"""
    CHRONIC = "chronic"
    NON_CHRONIC = "non_chronic"
    UNDEFINED = "undefined"
    ASSESSING = "assessing"


class ChronicityProtocol:
    """
    Implements R4.1 - Chronicity Determination Protocol (CDC)
    
    Three-question sequence:
    1. Duration: How long have you been feeling this pain?
    2. Interference: Does this pain significantly interfere with daily activities?
    3. Systemic Symptoms: Do you notice sleep problems, fatigue, or mental fog?
    
    Result: Chronic if "Yes" to all three
    """
    
    def __init__(self, language: str = "pt"):
        self.language = language
        self.assessment_data = {
            "duration": None,
            "interference": None,
            "systemic_symptoms": None,
            "status": ChronicityStatus.ASSESSING,
            "current_question": 1
        }
        
        self._init_questions()
    
    def _init_questions(self):
        """Initialize the chronicity assessment questions"""
        
        self.questions = {
            "en": {
                1: {
                    "text": "How long have you been feeling this pain?",
                    "quick_replies": [
                        "Less than 1 month",
                        "1-3 months",
                        "3-6 months",
                        "6-12 months",
                        "More than 1 year",
                        "Several years"
                    ],
                    "field": "duration"
                },
                2: {
                    "text": "Does this pain significantly interfere with your daily activities (work, leisure, movement)?",
                    "quick_replies": [
                        "Yes, significantly",
                        "Somewhat",
                        "Occasionally",
                        "No, rarely",
                        "Not at all"
                    ],
                    "field": "interference"
                },
                3: {
                    "text": "Do you notice problems with sleep, constant fatigue, or mental fog that occur together with the pain?",
                    "quick_replies": [
                        "Yes, all of them",
                        "Yes, some of them",
                        "Occasionally",
                        "Rarely",
                        "No, none"
                    ],
                    "field": "systemic_symptoms"
                }
            },
            "pt": {
                1: {
                    "text": "Há quanto tempo você está sentindo essa dor?",
                    "quick_replies": [
                        "Menos de 1 mês",
                        "1-3 meses",
                        "3-6 meses",
                        "6-12 meses",
                        "Mais de 1 ano",
                        "Vários anos"
                    ],
                    "field": "duration"
                },
                2: {
                    "text": "Essa dor interfere significativamente nas suas atividades diárias (trabalho, lazer, movimento)?",
                    "quick_replies": [
                        "Sim, significativamente",
                        "Um pouco",
                        "Ocasionalmente",
                        "Não, raramente",
                        "Não interfere"
                    ],
                    "field": "interference"
                },
                3: {
                    "text": "Você nota problemas com sono, fadiga constante ou névoa mental que ocorrem junto com a dor?",
                    "quick_replies": [
                        "Sim, todos eles",
                        "Sim, alguns deles",
                        "Ocasionalmente",
                        "Raramente",
                        "Não, nenhum"
                    ],
                    "field": "systemic_symptoms"
                }
            }
        }
    
    def get_current_question(self) -> Tuple[str, list]:
        """
        Get the current question and quick replies
        Returns: (question_text, quick_replies)
        """
        
        if self.assessment_data["status"] != ChronicityStatus.ASSESSING:
            return None, None
        
        current_q = self.assessment_data["current_question"]
        if current_q <= 3:
            question_data = self.questions[self.language][current_q]
            return question_data["text"], question_data["quick_replies"]
        
        return None, None
    
    def process_answer(self, answer: str) -> ChronicityStatus:
        """
        Process user answer and determine next step
        Returns the current chronicity status
        """
        
        current_q = self.assessment_data["current_question"]
        
        if current_q == 1:
            # Process duration
            self.assessment_data["duration"] = self._parse_duration(answer)
            
            # If less than 6 months, classify as non-chronic
            if self.assessment_data["duration"] < 6:
                self.assessment_data["status"] = ChronicityStatus.NON_CHRONIC
                return self.assessment_data["status"]
            
            # Continue to question 2
            self.assessment_data["current_question"] = 2
        
        elif current_q == 2:
            # Process interference
            self.assessment_data["interference"] = self._parse_interference(answer)
            
            # If no significant interference, classify as non-chronic
            if not self.assessment_data["interference"]:
                self.assessment_data["status"] = ChronicityStatus.NON_CHRONIC
                return self.assessment_data["status"]
            
            # Continue to question 3
            self.assessment_data["current_question"] = 3
        
        elif current_q == 3:
            # Process systemic symptoms
            self.assessment_data["systemic_symptoms"] = self._parse_symptoms(answer)
            
            # Make final determination
            if self.assessment_data["systemic_symptoms"]:
                self.assessment_data["status"] = ChronicityStatus.CHRONIC
            else:
                self.assessment_data["status"] = ChronicityStatus.NON_CHRONIC
        
        return self.assessment_data["status"]
    
    def _parse_duration(self, answer: str) -> int:
        """
        Parse duration answer to months
        Returns number of months
        """
        
        answer_lower = answer.lower()
        
        # Check for years
        if "year" in answer_lower or "ano" in answer_lower:
            if "several" in answer_lower or "vários" in answer_lower:
                return 36  # 3+ years
            else:
                return 12  # 1+ year
        
        # Check for specific month ranges
        if "6-12" in answer or "more than 1" in answer_lower or "mais de 1" in answer_lower:
            return 12
        elif "3-6" in answer:
            return 4
        elif "1-3" in answer:
            return 2
        elif "less" in answer_lower or "menos" in answer_lower:
            return 0.5
        
        # Default to 6 months if uncertain
        return 6
    
    def _parse_interference(self, answer: str) -> bool:
        """
        Parse interference answer
        Returns True if significant interference
        """
        
        answer_lower = answer.lower()
        
        # Check for significant interference
        if any(word in answer_lower for word in [
            "yes", "sim", "significantly", "significativamente",
            "muito", "very", "bastante", "quite"
        ]):
            return True
        
        # Check for some interference
        if any(word in answer_lower for word in [
            "somewhat", "um pouco", "some", "algum"
        ]):
            return True  # Consider "somewhat" as positive for chronic pain
        
        return False
    
    def _parse_symptoms(self, answer: str) -> bool:
        """
        Parse systemic symptoms answer
        Returns True if systemic symptoms present
        """
        
        answer_lower = answer.lower()
        
        # Check for presence of symptoms
        if any(word in answer_lower for word in [
            "yes", "sim", "all", "todos", "some", "alguns"
        ]):
            return True
        
        # Check for occasional symptoms (consider as positive)
        if "occasionally" in answer_lower or "ocasionalmente" in answer_lower:
            return True
        
        return False
    
    def get_result_message(self) -> str:
        """
        Get the result message based on chronicity determination
        """
        
        if self.assessment_data["status"] == ChronicityStatus.CHRONIC:
            if self.language == "pt":
                return (
                    "Com base nas suas respostas, sua dor apresenta características de dor crônica. "
                    "Isso significa que não tem uma única causa, mas sim a convergência de vários fatores. "
                    "Vou criar um perfil detalhado para ajudar você e seu médico a entender melhor sua dor."
                )
            else:
                return (
                    "Based on your answers, your pain shows characteristics of chronic pain. "
                    "This means it doesn't have a single cause, but rather the convergence of several factors. "
                    "I'll create a detailed profile to help you and your doctor better understand your pain."
                )
        
        elif self.assessment_data["status"] == ChronicityStatus.NON_CHRONIC:
            if self.language == "pt":
                return (
                    "Sua dor ainda não apresenta um perfil de dor crônica. "
                    "Por favor, consulte um médico o quanto antes para evitar que isso aconteça. "
                    "Neste momento, criar um Perfil de Autogestão seria prematuro."
                )
            else:
                return (
                    "Your pain does not yet present a chronic pain profile. "
                    "Please consult a doctor as soon as possible to prevent that from happening. "
                    "At this point, creating a Self-Management Profile would be premature."
                )
        
        return ""
    
    def is_complete(self) -> bool:
        """Check if assessment is complete"""
        return self.assessment_data["status"] in [
            ChronicityStatus.CHRONIC,
            ChronicityStatus.NON_CHRONIC
        ]
    
    def get_status(self) -> ChronicityStatus:
        """Get current chronicity status"""
        return self.assessment_data["status"]
    
    def reset(self):
        """Reset the assessment"""
        self.assessment_data = {
            "duration": None,
            "interference": None,
            "systemic_symptoms": None,
            "status": ChronicityStatus.ASSESSING,
            "current_question": 1
        }


__all__ = ["ChronicityProtocol", "ChronicityStatus"]
