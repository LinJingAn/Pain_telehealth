"""
Answer Validator - Validates if user's answer matches the question being asked
"""

from typing import Dict, Tuple, Optional
import re

class AnswerValidator:
    """Validates if user answers match the question being asked"""
    
    def __init__(self, language: str = "en"):
        self.language = language
        
    def validate_answer(self, user_message: str, field_name: str) -> Tuple[bool, Optional[str], Optional[str]]:
        if not user_message:
            return True, None, None
            
        user_msg_lower = user_message.lower().strip()
        
        if field_name == "onset":
            return self._validate_onset_answer(user_msg_lower)
        elif field_name == "quality":
            return self._validate_quality_answer(user_msg_lower)
        elif field_name == "duration":
            return self._validate_duration_answer(user_msg_lower)
        elif field_name == "location":
            return self._validate_location_answer(user_msg_lower)
        elif field_name == "spread_pattern":
            return self._validate_spread_answer(user_msg_lower)
            
        return True, None, None
    
    def _validate_onset_answer(self, user_msg: str) -> Tuple[bool, Optional[str], Optional[str]]:
        timing_patterns = [
            r'\b(today|yesterday|tomorrow)\b',
            r'\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\b',
            r'\b(last\s+(week|month|year))\b',
            r'\b(this\s+(morning|afternoon|evening|week|month|year))\b',
            r'\b\d+\s*(day|week|month|year)s?\s*ago\b',
            r'\b(maybe|perhaps|probably|think|guess)?\s*(a\s+few|a\s+couple\s+of|several|some)\s+(day|week|month|year)s?\s*ago\b',
            r'\b(from|since|was\s+from|it\s+was)\s+(a\s+few|a\s+couple|several|some)?\s*(day|week|month|year)s?\s*ago\b',
            r'\b(maybe|perhaps)\s+\d+\s*(day|week|month|year)s?\s*ago\b',
            r'\b(maybe|perhaps|probably)\s+a\s+(day|week|month|year)\s*ago\b',
            r'\b(just\s+)?start(ed)?\s+(today|yesterday|now)\b',
            r'\b(começou|iniciou)\s+(hoje|ontem)\b',
            r'\b(há|faz)\s+(alguns|poucos|vários)?\s*(dia|semana|mês|ano)s?\b',
            r'\brecent(ly)?\b',
            r'\b(not\s+long\s+ago|a\s+while\s+ago)\b',
        ]
        
        for pattern in timing_patterns:
            if re.search(pattern, user_msg, re.IGNORECASE):
                if self.language == "pt":
                    clarification = (
                        "Entendo que você mencionou quando a dor começou, mas preciso saber "
                        "COMO ela começou. Foi após uma lesão, desenvolveu-se gradualmente, "
                        "ou apareceu de repente sem causa aparente?"
                    )
                else:
                    clarification = (
                        "I understand you mentioned when the pain started, but I need to know "
                        "HOW it began. Was it after an injury, did it develop gradually, "
                        "or did it appear suddenly without an apparent cause?"
                    )
                return False, "timing", clarification
        
        valid_patterns = [
            r'\b(injury|accident|trauma|fall|surgery|incident)\b',
            r'\b(gradual|gradually|slow|slowly|progressive|progressively)\b',
            r'\b(sudden|suddenly|acute|abrupt|abruptly)\b',
            r'\b(after|following|during|from|caused\s+by)\s+\w+',
            r'\b(develop|developed|start|started|began|appear|appeared)\s+(gradual|slowly|sudden|quickly)\b',
            r'\b(over\s+time|over\s+the\s+years?|over\s+months?)\b',
            r'\b(lesão|acidente|trauma|queda|cirurgia)\b',
            r'\b(gradual|gradualmente|lento|lentamente|progressivo)\b',
            r'\b(súbito|repentino|repentinamente)\b',
        ]
        
        has_valid_answer = any(re.search(pattern, user_msg, re.IGNORECASE) for pattern in valid_patterns)
        
        return has_valid_answer or len(user_msg.split()) > 3, None, None
    
    def _validate_duration_answer(self, user_msg: str) -> Tuple[bool, Optional[str], Optional[str]]:
        onset_patterns = [
            r'\b(injury|accident|trauma|gradually|suddenly)\b',
            r'\b(after|following|during)\s+(injury|accident|activity)\b',
            r'\b(started\s+with|began\s+with|caused\s+by)\b',
        ]
        
        for pattern in onset_patterns:
            if re.search(pattern, user_msg, re.IGNORECASE):
                if self.language == "pt":
                    clarification = (
                        "Você está me dizendo como a dor começou, mas preciso saber "
                        "HÁ QUANTO TEMPO você tem essa dor. Há dias, semanas, meses ou anos?"
                    )
                else:
                    clarification = (
                        "You're telling me how the pain started, but I need to know "
                        "HOW LONG you've had this pain. Has it been days, weeks, months, or years?"
                    )
                return False, "onset", clarification
        
        return True, None, None
    
    def _validate_quality_answer(self, user_msg: str) -> Tuple[bool, Optional[str], Optional[str]]:
        location_patterns = [
            r'\b(back|neck|shoulder|leg|arm|head|knee|foot|hand)\b',
            r'\b(upper|lower|left|right|both)\s+(back|body|side)\b',
            r'\b(costas|pescoço|ombro|perna|braço|cabeça|joelho|pé|mão)\b',
        ]
        
        has_location = any(re.search(pattern, user_msg, re.IGNORECASE) for pattern in location_patterns)
        
        quality_patterns = [
            r'\b(burning|sharp|aching|throbbing|stabbing|tingling|numb)\b',
            r'\b(queimando|agudo|doendo|latejando|pontada|formigamento)\b',
        ]
        
        has_quality = any(re.search(pattern, user_msg, re.IGNORECASE) for pattern in quality_patterns)
        
        if has_location and not has_quality and len(user_msg.split()) < 5:
            if self.language == "pt":
                clarification = (
                    "Você mencionou onde dói, mas preciso saber COMO É A SENSAÇÃO da dor. "
                    "É uma dor queimando, aguda, latejante, ou formigamento?"
                )
            else:
                clarification = (
                    "You mentioned where it hurts, but I need to know HOW the pain FEELS. "
                    "Is it burning, sharp, aching, throbbing, or tingling?"
                )
            return False, "location", clarification
        
        return True, None, None
    
    def _validate_location_answer(self, user_msg: str) -> Tuple[bool, Optional[str], Optional[str]]:
        duration_patterns = [
            r'\b\d+\s*(day|week|month|year)s?\b',
            r'\b(for|since|about)\s+\d+',
            r'\b(dias|semanas|meses|anos)\b',
        ]
        
        for pattern in duration_patterns:
            if re.search(pattern, user_msg, re.IGNORECASE) and len(user_msg.split()) < 5:
                if self.language == "pt":
                    clarification = (
                        "Você mencionou há quanto tempo tem a dor, mas preciso saber "
                        "ONDE você sente a dor. Em que parte do corpo?"
                    )
                else:
                    clarification = (
                        "You mentioned how long you've had the pain, but I need to know "
                        "WHERE you feel the pain. Which part of your body?"
                    )
                return False, "duration", clarification
        
        return True, None, None
    
    def _validate_spread_answer(self, user_msg: str) -> Tuple[bool, Optional[str], Optional[str]]:
        spread_patterns = [
            r'\b(spread|radiate|move|travel|stay|localized|down|up)\b',
            r'\b(espalha|irradia|move|viaja|fica|localizada)\b',
        ]
        
        location_only = (
            self._contains_only_locations(user_msg) and 
            not any(re.search(pattern, user_msg, re.IGNORECASE) for pattern in spread_patterns)
        )
        
        if location_only:
            if self.language == "pt":
                clarification = (
                    "Você mencionou locais, mas preciso saber se a dor FICA em um lugar "
                    "ou SE ESPALHA para outras áreas?"
                )
            else:
                clarification = (
                    "You mentioned locations, but I need to know if the pain STAYS in one place "
                    "or SPREADS to other areas?"
                )
            return False, "location_list", clarification
        
        return True, None, None
    
    def _contains_only_locations(self, user_msg: str) -> bool:
        location_patterns = [
            r'\b(back|neck|shoulder|leg|arm|head|knee|foot|hand|chest|hip)\b',
            r'\b(costas|pescoço|ombro|perna|braço|cabeça|joelho|pé|mão|peito|quadril)\b',
        ]
        
        modified_msg = user_msg
        for pattern in location_patterns:
            modified_msg = re.sub(pattern, '', modified_msg, flags=re.IGNORECASE)
        
        modified_msg = re.sub(r'\b(and|or|the|my|in|e|ou|o|a|meu|minha|no|na)\b', '', modified_msg)
        
        return len(modified_msg.strip()) < 3
    
    def get_generic_clarification(self, field_name: str) -> str:
        clarifications = {
            "en": {
                "onset": "I need to understand HOW your pain began - was it gradual, sudden, or after an injury?",
                "duration": "I need to know HOW LONG you've had this pain - days, weeks, months, or years?",
                "location": "I need to know WHERE in your body you feel the pain most.",
                "quality": "I need to know HOW the pain FEELS - burning, sharp, aching, or tingling?",
                "spread_pattern": "I need to know if the pain STAYS in one place or SPREADS to other areas.",
                "triggers": "I need to know what TRIGGERS or worsens your pain.",
                "relief_factors": "I need to know what HELPS relieve your pain, even a little."
            },
            "pt": {
                "onset": "Preciso entender COMO sua dor começou - foi gradual, repentina ou após uma lesão?",
                "duration": "Preciso saber HÁ QUANTO TEMPO você tem essa dor - dias, semanas, meses ou anos?",
                "location": "Preciso saber ONDE em seu corpo você sente mais dor.",
                "quality": "Preciso saber COMO é a SENSAÇÃO da dor - queimação, aguda, dolorida ou formigamento?",
                "spread_pattern": "Preciso saber se a dor FICA em um lugar ou SE ESPALHA para outras áreas.",
                "triggers": "Preciso saber o que DESENCADEIA ou piora sua dor.",
                "relief_factors": "Preciso saber o que AJUDA a aliviar sua dor, mesmo que um pouco."
            }
        }
        
        return clarifications.get(self.language, clarifications["en"]).get(
            field_name, 
            "Could you please answer the question I asked?"
        )
