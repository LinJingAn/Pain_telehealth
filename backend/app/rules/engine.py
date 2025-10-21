from typing import Dict, Any, List, Tuple, Optional
import re
from app.rules.red_flags import detect_red_flags as detect_red_flags_text
from app.rules.scoring import mvi_score_for_message

def evaluate_inputs(signals: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate patient input signals and return scoring"""
    score = 0
    focus = signals.get('foco') or signals.get('focus')
    pain_intensity = int(signals.get('dor_intensidade', 0) or signals.get('pain_intensity', 0))
    duration_months = int(signals.get('duracao_meses', 0) or signals.get('duration_months', 0))
    poor_sleep = bool(signals.get('sono_ruim', False) or signals.get('poor_sleep', False))
    low_mood = bool(signals.get('humor_baixo', False) or signals.get('low_mood', False))
    
    score += pain_intensity
    score += 2 if duration_months >= 3 else 0
    score += 1 if poor_sleep else 0
    score += 1 if low_mood else 0
    
    category = 'low'
    if pain_intensity >= 7 or duration_months >= 6:
        category = 'moderate-high'
    
    return {'score': score, 'category': category, 'focus': focus}

# MCR to Narrative/Treatment ID Mapping Engine
NARRATIVE_PATTERNS = {
    'N01': {
        'keywords': ['dor crônica', 'chronic pain', 'dor persistente', 'persistent pain'],
        'category': 'chronic_pain_general',
        'title': 'Dor Crônica Geral'
    },
    'N02': {
        'keywords': ['dor nas costas', 'back pain', 'lombar', 'coluna'],
        'category': 'back_pain',
        'title': 'Dor nas Costas'
    },
    'N03': {
        'keywords': ['insônia', 'sono ruim', 'não consigo dormir', 'sleep', 'insomnia'],
        'category': 'sleep_issues',
        'title': 'Problemas de Sono'
    },
    'N04': {
        'keywords': ['medo', 'ansiedade', 'fear', 'anxiety', 'preocupação'],
        'category': 'fear_anxiety',
        'title': 'Medo e Ansiedade'
    },
    'N05': {
        'keywords': ['movimento', 'atividade', 'exercício', 'movement', 'activity', 'exercise'],
        'category': 'movement_issues',
        'title': 'Dificuldade de Movimento'
    },
    'N06': {
        'keywords': ['humor baixo', 'tristeza', 'depressão', 'depression', 'sad', 'low mood'],
        'category': 'mood_issues',
        'title': 'Alterações de Humor'
    },
}

TREATMENT_TRIGGERS = {
    'CARTAO_01': {
        'triggers': ['sono', 'insônia', 'dormir', 'sleep', 'rotina noturna'],
        'focus': 'Rotina Noturna',
        'psqi_threshold': 10
    },
    'CARTAO_02': {
        'triggers': ['atividade', 'exercício', 'caminhar', 'movement', 'exercise', 'walk'],
        'focus': 'Caminhada leve',
        'activity_irregular': True
    },
    'CARTAO_03': {
        'triggers': ['medo', 'receio', 'fear', 'afraid', 'scared', 'movimento'],
        'focus': 'Medo de movimento',
        'pcs_threshold': 7
    },
    'CARTAO_04': {
        'triggers': ['queimação', 'choque', 'formigamento', 'burning', 'shock', 'tingling', 'neuropático'],
        'focus': 'Educação (Neurociência)',
        'symptom_type': 'neuropathic'
    },
}

def extract_narrative_ids(text: str, signals: Dict[str, Any] = None) -> List[Tuple[str, float]]:
    """
    Extract narrative IDs from patient message with confidence scores
    Returns: List of (narrative_id, confidence_score) tuples
    """
    text_lower = text.lower()
    matches = []
    
    for narrative_id, config in NARRATIVE_PATTERNS.items():
        confidence = 0.0
        keyword_matches = sum(1 for kw in config['keywords'] if kw in text_lower)
        
        if keyword_matches > 0:
            # Base confidence from keyword matches
            confidence = min(0.3 + (keyword_matches * 0.2), 0.9)
            
            # Boost confidence with structured signals
            if signals:
                category = config.get('category', '')
                if 'sleep' in category and signals.get('poor_sleep'):
                    confidence = min(confidence + 0.2, 0.95)
                if 'mood' in category and signals.get('low_mood'):
                    confidence = min(confidence + 0.2, 0.95)
                if 'chronic' in category and signals.get('duration_months', 0) >= 3:
                    confidence = min(confidence + 0.15, 0.95)
            
            matches.append((narrative_id, round(confidence, 2)))
    
    # Sort by confidence score descending
    matches.sort(key=lambda x: x[1], reverse=True)
    return matches

def extract_treatment_ids(text: str, signals: Dict[str, Any] = None) -> List[Tuple[str, float]]:
    """
    Extract treatment card IDs from patient message with confidence scores
    Returns: List of (treatment_id, confidence_score) tuples
    """
    text_lower = text.lower()
    matches = []
    
    for treatment_id, config in TREATMENT_TRIGGERS.items():
        confidence = 0.0
        trigger_matches = sum(1 for trigger in config['triggers'] if trigger in text_lower)
        
        if trigger_matches > 0:
            # Base confidence from trigger matches
            confidence = min(0.3 + (trigger_matches * 0.25), 0.9)
            
            # Apply threshold-based rules if signals provided
            if signals:
                # CARTAO_01: Sleep issues
                if treatment_id == 'CARTAO_01':
                    psqi = signals.get('psqi_score', 0)
                    if psqi >= config.get('psqi_threshold', 10):
                        confidence = min(confidence + 0.2, 0.95)
                
                # CARTAO_03: Fear of movement
                elif treatment_id == 'CARTAO_03':
                    pcs = signals.get('pcs_score', 0)
                    if pcs >= config.get('pcs_threshold', 7):
                        confidence = min(confidence + 0.2, 0.95)
            
            matches.append((treatment_id, round(confidence, 2)))
    
    # Sort by confidence score descending
    matches.sort(key=lambda x: x[1], reverse=True)
    return matches

def map_mcr_to_stable_ids(message: str, signals: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Main function to map Medical Conversation Response to stable Narrative and Treatment IDs
    
    Args:
        message: Patient message text
        signals: Optional structured signals (pain_intensity, duration_months, etc.)
    
    Returns:
        Dictionary with narrative_ids, treatment_ids, and metadata
    """
    narratives = extract_narrative_ids(message, signals)
    treatments = extract_treatment_ids(message, signals)
    
    # Extract primary IDs (highest confidence)
    primary_narrative = narratives[0] if narratives else None
    primary_treatment = treatments[0] if treatments else None
    
    return {
        'narrative_ids': narratives,
        'treatment_ids': treatments,
        'primary_narrative': primary_narrative[0] if primary_narrative else None,
        'primary_narrative_confidence': primary_narrative[1] if primary_narrative else 0.0,
        'primary_treatment': primary_treatment[0] if primary_treatment else None,
        'primary_treatment_confidence': primary_treatment[1] if primary_treatment else 0.0,
        'extracted_signals': signals or {},
        'has_mappings': len(narratives) > 0 or len(treatments) > 0
    }

def detect_red_flags(signals: Dict[str, Any]) -> Dict[str, Any]:
    """Detect red flags from structured signals"""
    reds = []
    if signals.get('perda_peso_significativa') or signals.get('significant_weight_loss'): 
        reds.append('significant_weight_loss')
    if signals.get('febre_alta') or signals.get('high_fever'): 
        reds.append('high_fever')
    if (signals.get('incontinencia') or signals.get('incontinence')) and (signals.get('fraqueza_pernas') or signals.get('leg_weakness')): 
        reds.append('suspected_cauda_equina_compression')
    
    return {'has_red_flags': len(reds) > 0, 'flags': reds}

def mvi_gate_ok(scoring: Dict[str, Any]) -> bool:
    """Check if MVI gate criteria is met"""
    return scoring.get('category') != 'low'

# Enhanced functions using text analysis
def analyze_message_content(text: str) -> Dict[str, Any]:
    """Analyze message content for red flags and scoring"""
    mvi_score = mvi_score_for_message(text)
    red_flags = detect_red_flags_text(text)
    
    return {
        'mvi_score': mvi_score,
        'red_flags': red_flags,
        'gate_ok': mvi_score >= 3  # Threshold for meaningful medical content
    }
