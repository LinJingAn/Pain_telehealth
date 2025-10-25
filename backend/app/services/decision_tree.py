"""
Pain Telehealth - Decision Tree Engine (D-01 to D-08)
Implements intelligent triage and category scoring system
"""
import json
import os
import re
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict


class PainCategoryEngine:
    """
    Decision tree engine for pain category assessment (D-01 to D-08).
    Implements keyword matching, scoring, and conversational flow logic.
    """
    
    def __init__(self):
        """Initialize the engine and load pain categories"""
        self.categories = self._load_categories()
        self.category_scores = defaultdict(float)
        self.user_answers = {}
        self.detected_red_flags = []
        
    def _load_categories(self) -> List[Dict]:
        """Load pain categories from JSON file"""
        utils_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        json_path = os.path.join(utils_dir, "utils", "data", "pain_categories.json")
        
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def normalize_text(self, text: str) -> str:
        """Normalize text for keyword matching (lowercase, remove accents)"""
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove accents (simple approach)
        replacements = {
            'á': 'a', 'à': 'a', 'â': 'a', 'ã': 'a',
            'é': 'e', 'ê': 'e',
            'í': 'i',
            'ó': 'o', 'ô': 'o', 'õ': 'o',
            'ú': 'u', 'ü': 'u',
            'ç': 'c'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text
    
    def check_red_flags(self, text: str) -> List[Dict[str, Any]]:
        """
        Check for red flag keywords in user input.
        Returns list of detected red flags with category info.
        """
        normalized_text = self.normalize_text(text)
        detected = []
        
        for category in self.categories:
            for red_flag in category.get('red_flags', []):
                normalized_flag = self.normalize_text(red_flag)
                if normalized_flag in normalized_text:
                    detected.append({
                        'flag': red_flag,
                        'category_id': category['category_id'],
                        'category_name': category['name_pt']
                    })
        
        self.detected_red_flags.extend(detected)
        return detected
    
    def score_initial_triage(self, user_input: str) -> Dict[str, float]:
        """
        Perform initial triage scoring based on keyword matching.
        
        Args:
            user_input: User's initial complaint/description
            
        Returns:
            Dictionary of category scores
        """
        normalized_input = self.normalize_text(user_input)
        
        for category in self.categories:
            cat_id = category['category_id']
            keywords = category.get('keywords', {})
            
            # Score primary keywords
            for keyword in keywords.get('primary', []):
                normalized_keyword = self.normalize_text(keyword)
                if normalized_keyword in normalized_input:
                    score = category['scoring']['base_keyword_match_primary']
                    self.category_scores[cat_id] += score
            
            # Score secondary keywords
            for keyword in keywords.get('secondary', []):
                normalized_keyword = self.normalize_text(keyword)
                if normalized_keyword in normalized_input:
                    score = category['scoring']['base_keyword_match_secondary']
                    self.category_scores[cat_id] += score
        
        return dict(self.category_scores)
    
    def get_top_categories(self, n: int = 3) -> List[Tuple[str, float]]:
        """
        Get top N categories by score.
        
        Args:
            n: Number of top categories to return
            
        Returns:
            List of tuples (category_id, score) sorted by score descending
        """
        sorted_scores = sorted(
            self.category_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_scores[:n]
    
    def get_category_by_id(self, category_id: str) -> Optional[Dict]:
        """Get category data by ID"""
        for category in self.categories:
            if category['category_id'] == category_id:
                return category
        return None
    
    def get_next_question(self, category_id: str, answered_ids: List[str] = None) -> Optional[Dict]:
        """
        Get the next question to ask for a specific category.
        
        Args:
            category_id: Category ID (e.g., "D-01")
            answered_ids: List of question IDs already answered
            
        Returns:
            Next question dict or None if all questions answered
        """
        answered_ids = answered_ids or []
        category = self.get_category_by_id(category_id)
        
        if not category:
            return None
        
        questions = category.get('questions', [])
        
        for question in questions:
            if question['id'] not in answered_ids:
                return {
                    'category_id': category_id,
                    'category_name': category['name_pt'],
                    'question': question
                }
        
        return None
    
    def process_answer(
        self,
        category_id: str,
        question_id: str,
        answer: Any
    ) -> Dict[str, Any]:
        """
        Process user answer and update scores.
        
        Args:
            category_id: Category ID
            question_id: Question ID
            answer: User's answer (can be text, bool, number, etc.)
            
        Returns:
            Processing result with updated scores and analysis
        """
        # Store answer
        key = f"{category_id}_{question_id}"
        self.user_answers[key] = answer
        
        category = self.get_category_by_id(category_id)
        if not category:
            return {'error': 'Category not found'}
        
        # Check for red flags in text answers
        if isinstance(answer, str):
            red_flags = self.check_red_flags(answer)
            if red_flags:
                return {
                    'red_flags_detected': True,
                    'red_flags': red_flags,
                    'immediate_action_required': True
                }
        
        # Apply answer-based scoring
        scoring_rules = category.get('scoring', {}).get('answers', [])
        for rule in scoring_rules:
            # Simple rule matching (can be enhanced)
            condition = rule.get('when')
            if self._evaluate_condition(condition, question_id, answer):
                for cat_id, points in rule.get('add', {}).items():
                    self.category_scores[cat_id] += points
        
        return {
            'answer_recorded': True,
            'current_scores': dict(self.category_scores),
            'top_categories': self.get_top_categories(3)
        }
    
    def _evaluate_condition(self, condition: str, question_id: str, answer: Any) -> bool:
        """
        Evaluate a scoring condition.
        Simple implementation - can be enhanced with more complex logic.
        """
        if not condition:
            return False
        
        # Handle simple conditions
        if condition == "frequentes_despertares" and question_id == "frequency":
            return answer in ["Quase todas as noites", "Algumas noites"]
        
        if condition == "sem_rotina_noturna" and question_id == "rigidity":
            return answer == False or answer == "não"
        
        if condition == "crenca_pilula_magica=true" and question_id == "belief":
            return answer == True or answer == "sim"
        
        if condition == "sem_plano" and question_id == "plan":
            return answer == False or answer == "não"
        
        if "restriction>=" in condition:
            threshold = int(condition.split(">=")[1])
            return isinstance(answer, (int, float)) and answer >= threshold
        
        if condition == "boom_bust=true" and question_id == "pattern":
            return answer == True or answer == "sim"
        
        return False
    
    def generate_assessment_summary(self) -> Dict[str, Any]:
        """
        Generate final assessment summary based on all collected data.
        
        Returns:
            Dictionary with primary category, IASP types, treatment recommendations
        """
        if not self.category_scores:
            return {'error': 'No data collected yet'}
        
        # Get primary category (highest score)
        top_categories = self.get_top_categories(3)
        if not top_categories:
            return {'error': 'Unable to determine primary category'}
        
        primary_cat_id, primary_score = top_categories[0]
        primary_category = self.get_category_by_id(primary_cat_id)
        
        # Check if it's mixed (multiple high scores)
        is_mixed = False
        if len(top_categories) >= 2:
            second_score = top_categories[1][1]
            if second_score >= primary_score * 0.7:  # Within 70% of top score
                is_mixed = True
        
        # Build assessment
        assessment = {
            'primary_category': {
                'id': primary_cat_id,
                'name_pt': primary_category['name_pt'],
                'name_en': primary_category['name_en'],
                'description': primary_category['description'],
                'score': primary_score
            },
            'all_scores': dict(self.category_scores),
            'top_categories': [
                {
                    'id': cat_id,
                    'name_pt': self.get_category_by_id(cat_id)['name_pt'],
                    'score': score
                }
                for cat_id, score in top_categories
            ],
            'is_mixed': is_mixed,
            'iasp_types': primary_category.get('iasp_types', {}),
            'treatment_cards': primary_category.get('treatment_cards', {}),
            'red_flags_detected': len(self.detected_red_flags) > 0,
            'red_flags': self.detected_red_flags
        }
        
        return assessment
    
    def get_conversation_flow(self) -> Dict[str, Any]:
        """
        Get the recommended conversation flow based on current scores.
        
        Returns:
            Dictionary with next steps and questions
        """
        top_categories = self.get_top_categories(1)
        
        if not top_categories:
            return {
                'phase': 'initial_triage',
                'action': 'ask_initial_complaint',
                'message_pt': 'Olá! Para começar, quais são suas principais queixas de dor?'
            }
        
        primary_cat_id = top_categories[0][0]
        
        # Get list of answered questions for this category
        answered_ids = [
            key.split('_', 1)[1]
            for key in self.user_answers.keys()
            if key.startswith(primary_cat_id)
        ]
        
        # Get next question
        next_question = self.get_next_question(primary_cat_id, answered_ids)
        
        if next_question:
            return {
                'phase': 'deep_dive',
                'category': primary_cat_id,
                'action': 'ask_question',
                'question': next_question
            }
        else:
            # All questions answered, generate summary
            return {
                'phase': 'complete',
                'action': 'generate_summary',
                'assessment': self.generate_assessment_summary()
            }


# Singleton instance
_engine = None

def get_decision_tree_engine() -> PainCategoryEngine:
    """Get or create decision tree engine instance"""
    global _engine
    if _engine is None:
        _engine = PainCategoryEngine()
    return _engine

