from typing import Dict, Any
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
