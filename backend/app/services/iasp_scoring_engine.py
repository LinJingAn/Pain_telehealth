"""
Pain Telehealth - IASP Scoring Engine
Implements the 3-tracker system (Nociceptive, Neuropathic, Nociplastic)
Based on "PERGUNTAS CHAVE 12 DORES CRÔNICAS" methodology
"""
import json
import os
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict


class IASPScoringEngine:
    """
    IASP Pain Mechanism Scoring Engine
    
    Implements three trackers:
    - Score_Noci: Nociceptive Pain Score
    - Score_Neuro: Neuropathic Pain Score
    - Score_Nocip: Nociplastic Pain Score
    
    Uses weighted questions (Layer 1 = 3 pts, Layer 2/3 = 1 pt)
    """
    
    def __init__(self):
        """Initialize the IASP scoring engine"""
        self.questions_data = self._load_questions()
        
        # Initialize the three trackers
        self.score_noci = 0.0
        self.score_neuro = 0.0
        self.score_nocip = 0.0
        
        # Track which questions have been asked
        self.asked_questions = set()
        self.user_answers = {}
        
        # Track special flags
        self.critical_flags = {
            'oncological': False,
            'inflammatory': False,
            'psychogenic': False,
            'idiopathic': False,
            'uncertain_diagnosis': False,
            'treatment_resistant': False
        }
        
        # Current deep dive mechanism (if focusing on one)
        self.current_focus = None
        
    def _load_questions(self) -> Dict:
        """Load IASP key questions from JSON file"""
        utils_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        json_path = os.path.join(utils_dir, "utils", "data", "iasp_key_questions.json")
        
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_layer1_hook_questions(self, language: str = "pt") -> List[Dict[str, Any]]:
        """
        Get all Layer 1 hook questions (⭐) for fast triage.
        These are the most important questions worth 3 points each.
        
        Args:
            language: 'pt' or 'en'
            
        Returns:
            List of hook questions from all three mechanisms
        """
        hook_questions = []
        text_key = f"text_{language}"
        
        mechanisms = self.questions_data['mechanisms']
        for mech_id in ['nociceptive', 'neuropathic', 'nociplastic']:
            mech = mechanisms[mech_id]
            for q in mech.get('layer_1_hook_questions', []):
                if q['id'] not in self.asked_questions:
                    hook_questions.append({
                        'question_id': q['id'],
                        'mechanism': mech_id,
                        'text': q.get(text_key, q.get('text_pt')),
                        'type': q['type'],
                        'points': q['points'],
                        'layer': 1
                    })
        
        return hook_questions
    
    def get_deep_dive_questions(self, mechanism: str, language: str = "pt") -> List[Dict[str, Any]]:
        """
        Get Layer 2 and Layer 3 questions for a specific mechanism.
        Used when one mechanism scores high on Layer 1.
        
        Args:
            mechanism: 'nociceptive', 'neuropathic', or 'nociplastic'
            language: 'pt' or 'en'
            
        Returns:
            List of Layer 2 and 3 questions
        """
        deep_questions = []
        text_key = f"text_{language}"
        
        mech = self.questions_data['mechanisms'][mechanism]
        
        for layer_num, layer_key in [(2, 'layer_2_questions'), (3, 'layer_3_questions')]:
            for q in mech.get(layer_key, []):
                if q['id'] not in self.asked_questions:
                    deep_questions.append({
                        'question_id': q['id'],
                        'mechanism': mechanism,
                        'text': q.get(text_key, q.get('text_pt')),
                        'type': q['type'],
                        'points': q['points'],
                        'layer': layer_num
                    })
        
        return deep_questions
    
    def get_mixed_questions(self, language: str = "pt") -> List[Dict[str, Any]]:
        """
        Get mixed pain questions that add points to multiple mechanisms.
        
        Args:
            language: 'pt' or 'en'
            
        Returns:
            List of mixed pain questions
        """
        mixed_questions = []
        text_key = f"text_{language}"
        
        mixed_data = self.questions_data['mechanisms'].get('mixed', {})
        for q in mixed_data.get('questions', []):
            if q['id'] not in self.asked_questions:
                mixed_questions.append({
                    'question_id': q['id'],
                    'text': q.get(text_key, q.get('text_pt')),
                    'type': q['type'],
                    'add_to': q['add_to'],
                    'points': q['points']
                })
        
        return mixed_questions
    
    def get_special_category_questions(self, category: str, language: str = "pt") -> List[Dict[str, Any]]:
        """
        Get questions from special categories (oncological, inflammatory, etc.)
        
        Args:
            category: 'oncological', 'inflammatory', 'psychogenic', or 'idiopathic'
            language: 'pt' or 'en'
            
        Returns:
            List of special category questions
        """
        special_questions = []
        text_key = f"text_{language}"
        
        cat_data = self.questions_data['special_categories'].get(category, {})
        for q in cat_data.get('questions', []):
            if q['id'] not in self.asked_questions:
                special_questions.append({
                    'question_id': q['id'],
                    'category': category,
                    'text': q.get(text_key, q.get('text_pt')),
                    'type': q['type'],
                    'is_critical_flag': q.get('is_critical_flag', False),
                    'add_to': q.get('add_to', None),
                    'points': q.get('points', 0),
                    'flag_as': q.get('flag_as', None)
                })
        
        return special_questions
    
    def process_answer(
        self,
        question_id: str,
        answer: Any,
        question_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Process a user's answer and update scores accordingly.
        
        Args:
            question_id: The question ID
            answer: User's answer (True/False for yes_no, text for open_text)
            question_data: Optional question metadata (if not provided, will search)
            
        Returns:
            Result dictionary with updated scores and any flags
        """
        # Mark question as asked
        self.asked_questions.add(question_id)
        self.user_answers[question_id] = answer
        
        # Find question data if not provided
        if not question_data:
            question_data = self._find_question_by_id(question_id)
        
        if not question_data:
            return {'error': f'Question {question_id} not found'}
        
        result = {
            'question_id': question_id,
            'answer': answer,
            'scores_updated': False,
            'flags_triggered': []
        }
        
        # Only process yes/no answers that are True (or affirmative text)
        is_affirmative = False
        if isinstance(answer, bool):
            is_affirmative = answer
        elif isinstance(answer, str):
            # Check for affirmative keywords in text answers
            is_affirmative = self._detect_affirmative(answer)
        
        if not is_affirmative:
            return result
        
        # Update scores based on question type
        mechanism = question_data.get('mechanism')
        points = question_data.get('points', 0)
        
        if mechanism == 'nociceptive':
            self.score_noci += points
            result['scores_updated'] = True
            result['mechanism_updated'] = 'nociceptive'
            
        elif mechanism == 'neuropathic':
            self.score_neuro += points
            result['scores_updated'] = True
            result['mechanism_updated'] = 'neuropathic'
            
        elif mechanism == 'nociplastic':
            self.score_nocip += points
            result['scores_updated'] = True
            result['mechanism_updated'] = 'nociplastic'
        
        # Handle mixed questions (add to multiple mechanisms)
        if 'add_to' in question_data and question_data['add_to'] is not None:
            for mech_short in question_data['add_to']:
                if mech_short == 'noci':
                    self.score_noci += points
                elif mech_short == 'neuro':
                    self.score_neuro += points
                elif mech_short == 'nocip':
                    self.score_nocip += points
            result['scores_updated'] = True
            result['mechanism_updated'] = 'mixed'
        
        # Handle critical flags
        if question_data.get('is_critical_flag'):
            category = question_data.get('category', 'unknown')
            self.critical_flags[category] = True
            result['flags_triggered'].append({
                'type': 'critical',
                'category': category,
                'message': f'Critical flag detected: {category}'
            })
        
        # Handle other flags
        if 'flag_as' in question_data:
            flag_type = question_data['flag_as']
            self.critical_flags[flag_type] = True
            result['flags_triggered'].append({
                'type': 'warning',
                'category': flag_type,
                'message': f'Flag detected: {flag_type}'
            })
        
        return result
    
    def _find_question_by_id(self, question_id: str) -> Optional[Dict]:
        """Find a question by its ID across all categories"""
        # Search in main mechanisms
        for mech_id, mech_data in self.questions_data['mechanisms'].items():
            if mech_id == 'mixed':
                for q in mech_data.get('questions', []):
                    if q['id'] == question_id:
                        return q
            else:
                for layer_key in ['layer_1_hook_questions', 'layer_2_questions', 'layer_3_questions']:
                    for q in mech_data.get(layer_key, []):
                        if q['id'] == question_id:
                            return {'mechanism': mech_id, **q}
        
        # Search in special categories
        for cat_id, cat_data in self.questions_data['special_categories'].items():
            for q in cat_data.get('questions', []):
                if q['id'] == question_id:
                    return {'category': cat_id, **q}
        
        return None
    
    def _detect_affirmative(self, text: str) -> bool:
        """Detect if text contains affirmative response"""
        text_lower = text.lower()
        
        affirmative_pt = ['sim', 'yeah', 'yes', 'com certeza', 'claro', 'concordo', 'é verdade']
        negative_pt = ['não', 'nao', 'nunca', 'jamais', 'negativo']
        
        # Check for negatives first
        if any(neg in text_lower for neg in negative_pt):
            return False
        
        # Check for affirmatives
        if any(aff in text_lower for aff in affirmative_pt):
            return True
        
        # Default to False for ambiguous answers
        return False
    
    def get_current_scores(self) -> Dict[str, float]:
        """Get current scores for all three mechanisms"""
        return {
            'nociceptive': self.score_noci,
            'neuropathic': self.score_neuro,
            'nociplastic': self.score_nocip
        }
    
    def get_dominant_mechanism(self) -> Tuple[str, float]:
        """
        Get the dominant pain mechanism based on current scores.
        
        Returns:
            Tuple of (mechanism_name, score)
        """
        scores = self.get_current_scores()
        dominant = max(scores.items(), key=lambda x: x[1])
        return dominant
    
    def is_mixed_pain(self, threshold: float = 0.3) -> bool:
        """
        Determine if pain is mixed (multiple mechanisms with similar scores).
        
        Args:
            threshold: Maximum relative difference to consider mixed
            
        Returns:
            True if pain appears to be mixed mechanism
        """
        scores = self.get_current_scores()
        scores_list = list(scores.values())
        
        # Need at least 2 non-zero scores
        non_zero = [s for s in scores_list if s > 0]
        if len(non_zero) < 2:
            return False
        
        max_score = max(scores_list)
        if max_score == 0:
            return False
        
        # Count how many scores are within threshold of max
        close_scores = sum(1 for s in scores_list if s > 0 and (max_score - s) / max_score <= threshold)
        
        return close_scores >= 2
    
    def generate_iasp_assessment(self, language: str = "pt") -> Dict[str, Any]:
        """
        Generate final IASP pain mechanism assessment.
        
        Args:
            language: 'pt' or 'en'
            
        Returns:
            Complete assessment with mechanism, confidence, and recommendations
        """
        scores = self.get_current_scores()
        is_mixed = self.is_mixed_pain()
        dominant_mech, dominant_score = self.get_dominant_mechanism()
        
        # Determine primary mechanism
        if is_mixed:
            primary_mechanism = "mixed"
            mechanism_name_pt = "Dor Mista"
            mechanism_name_en = "Mixed Pain"
            contributing_mechanisms = [
                mech for mech, score in scores.items() if score > 0
            ]
        else:
            primary_mechanism = dominant_mech
            mechanism_name_pt = self.questions_data['mechanisms'][dominant_mech]['name_pt']
            mechanism_name_en = self.questions_data['mechanisms'][dominant_mech]['name_en']
            contributing_mechanisms = [dominant_mech]
        
        # Calculate confidence (based on total points)
        total_score = sum(scores.values())
        # Confidence scales with score: 3+ points = moderate, 6+ = high
        if total_score >= 6:
            confidence = "high"
        elif total_score >= 3:
            confidence = "moderate"
        else:
            confidence = "low"
        
        # Build assessment
        assessment = {
            'primary_mechanism': primary_mechanism,
            'mechanism_name': mechanism_name_pt if language == 'pt' else mechanism_name_en,
            'is_mixed': is_mixed,
            'contributing_mechanisms': contributing_mechanisms,
            'scores': scores,
            'total_score': total_score,
            'confidence': confidence,
            'critical_flags': {k: v for k, v in self.critical_flags.items() if v},
            'questions_asked': len(self.asked_questions),
            'description': self._get_mechanism_description(primary_mechanism, language)
        }
        
        return assessment
    
    def _get_mechanism_description(self, mechanism: str, language: str) -> str:
        """Get description for a mechanism"""
        if mechanism == "mixed":
            if language == "pt":
                return "Dor com características de múltiplos mecanismos (nociceptiva + neuropática + nociplástica)"
            else:
                return "Pain with characteristics of multiple mechanisms (nociceptive + neuropathic + nociplastic)"
        
        mech_data = self.questions_data['mechanisms'].get(mechanism, {})
        return mech_data.get('description', '')
    
    def get_next_question_strategy(self) -> Dict[str, Any]:
        """
        Determine which question to ask next based on current scores.
        
        Returns:
            Strategy recommendation with next question
        """
        scores = self.get_current_scores()
        
        # Stage 1: If we have enough signal (>=3 points), move to deep dive even if Layer 1 not complete
        # This prevents over-asking and focuses on the dominant mechanism
        if not self.is_mixed_pain() and max(scores.values()) >= 3:
            dominant_mech, _ = self.get_dominant_mechanism()
            deep_questions = self.get_deep_dive_questions(dominant_mech)
            if deep_questions:
                return {
                    'stage': 'deep_dive',
                    'next_question': deep_questions[0],
                    'reason': f'Deep dive into {dominant_mech} mechanism'
                }
        
        # Stage 2: If no clear signal yet, continue Layer 1 triage
        layer1_questions = self.get_layer1_hook_questions()
        if layer1_questions:
            return {
                'stage': 'layer_1_triage',
                'next_question': layer1_questions[0],
                'reason': 'Initial mechanism triage using hook questions'
            }
        
        # Stage 3: Check for mixed presentation
        if self.is_mixed_pain():
            mixed_questions = self.get_mixed_questions()
            if mixed_questions:
                return {
                    'stage': 'mixed_confirmation',
                    'next_question': mixed_questions[0],
                    'reason': 'Confirming mixed pain presentation'
                }
        
        # Stage 4: Check special categories if needed
        # Always check oncological/inflammatory as priority
        for special_cat in ['oncological', 'inflammatory']:
            if not self.critical_flags[special_cat]:
                special_q = self.get_special_category_questions(special_cat)
                if special_q:
                    return {
                        'stage': 'special_screening',
                        'next_question': special_q[0],
                        'reason': f'Screening for {special_cat} presentation'
                    }
        
        # Stage 5: All done
        return {
            'stage': 'assessment_complete',
            'next_question': None,
            'reason': 'Sufficient data collected for assessment'
        }


# Singleton instance
_iasp_engine_instance = None

def get_iasp_engine() -> IASPScoringEngine:
    """Get or create singleton IASP scoring engine instance"""
    global _iasp_engine_instance
    if _iasp_engine_instance is None:
        _iasp_engine_instance = IASPScoringEngine()
    return _iasp_engine_instance

