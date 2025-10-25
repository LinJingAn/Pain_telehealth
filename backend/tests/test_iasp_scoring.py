"""
Test Suite for IASP Scoring Engine
Tests the 3-tracker system (Noci/Neuro/Nocip)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.iasp_scoring_engine import IASPScoringEngine


def print_separator(title: str):
    print("\n" + "="*70)
    print(title)
    print("="*70 + "\n")


def test_1_layer1_hook_questions():
    """Test Layer 1 hook questions retrieval"""
    print_separator("TEST 1: Layer 1 Hook Questions (Fast Triage)")
    
    engine = IASPScoringEngine()
    hook_questions = engine.get_layer1_hook_questions(language='pt')
    
    print(f"Total Layer 1 Hook Questions: {len(hook_questions)}")
    print("\nSample Hook Questions:")
    for i, q in enumerate(hook_questions[:3], 1):
        print(f"\n{i}. [{q['mechanism'].upper()}] {q['text']}")
        print(f"   Points: {q['points']} | Layer: {q['layer']}")
    
    assert len(hook_questions) == 6, f"Expected 6 hook questions, got {len(hook_questions)}"
    print("\n[OK] Layer 1 hook questions loaded successfully")


def test_2_nociceptive_scoring():
    """Test nociceptive pain scoring"""
    print_separator("TEST 2: Nociceptive Pain Scoring")
    
    engine = IASPScoringEngine()
    
    # Get first nociceptive hook question
    hook_q = [q for q in engine.get_layer1_hook_questions() if q['mechanism'] == 'nociceptive'][0]
    
    print(f"Question: {hook_q['text']}")
    print("Answer: SIM (Yes)")
    
    # Process affirmative answer
    result = engine.process_answer(hook_q['question_id'], True, hook_q)
    
    print(f"\n--- Result ---")
    print(f"Scores Updated: {result['scores_updated']}")
    print(f"Mechanism: {result.get('mechanism_updated', 'N/A')}")
    
    scores = engine.get_current_scores()
    print(f"\n--- Current Scores ---")
    print(f"Nociceptive: {scores['nociceptive']}")
    print(f"Neuropathic: {scores['neuropathic']}")
    print(f"Nociplastic: {scores['nociplastic']}")
    
    assert scores['nociceptive'] == 3, f"Expected 3 points, got {scores['nociceptive']}"
    print("\n[OK] Nociceptive scoring working correctly")


def test_3_neuropathic_scoring():
    """Test neuropathic pain scoring"""
    print_separator("TEST 3: Neuropathic Pain Scoring")
    
    engine = IASPScoringEngine()
    
    # Get first neuropathic hook question
    hook_q = [q for q in engine.get_layer1_hook_questions() if q['mechanism'] == 'neuropathic'][0]
    
    print(f"Question: {hook_q['text']}")
    print("Answer: SIM (Yes)")
    
    result = engine.process_answer(hook_q['question_id'], True, hook_q)
    
    scores = engine.get_current_scores()
    print(f"\n--- Current Scores ---")
    print(f"Nociceptive: {scores['nociceptive']}")
    print(f"Neuropathic: {scores['neuropathic']}")
    print(f"Nociplastic: {scores['nociplastic']}")
    
    assert scores['neuropathic'] == 3, f"Expected 3 points, got {scores['neuropathic']}"
    print("\n[OK] Neuropathic scoring working correctly")


def test_4_nociplastic_scoring():
    """Test nociplastic pain scoring"""
    print_separator("TEST 4: Nociplastic Pain Scoring")
    
    engine = IASPScoringEngine()
    
    # Get first nociplastic hook question
    hook_q = [q for q in engine.get_layer1_hook_questions() if q['mechanism'] == 'nociplastic'][0]
    
    print(f"Question: {hook_q['text']}")
    print("Answer: SIM (Yes)")
    
    result = engine.process_answer(hook_q['question_id'], True, hook_q)
    
    scores = engine.get_current_scores()
    print(f"\n--- Current Scores ---")
    print(f"Nociceptive: {scores['nociceptive']}")
    print(f"Neuropathic: {scores['neuropathic']}")
    print(f"Nociplastic: {scores['nociplastic']}")
    
    assert scores['nociplastic'] == 3, f"Expected 3 points, got {scores['nociplastic']}"
    print("\n[OK] Nociplastic scoring working correctly")


def test_5_deep_dive_questions():
    """Test deep dive questions (Layer 2 & 3)"""
    print_separator("TEST 5: Deep Dive Questions (Layer 2 & 3)")
    
    engine = IASPScoringEngine()
    
    # Simulate high nociceptive score
    hook_q = [q for q in engine.get_layer1_hook_questions() if q['mechanism'] == 'nociceptive'][0]
    engine.process_answer(hook_q['question_id'], True, hook_q)
    
    # Get deep dive questions
    deep_questions = engine.get_deep_dive_questions('nociceptive', language='pt')
    
    print(f"Deep Dive Questions for Nociceptive: {len(deep_questions)}")
    print("\nSample Deep Dive Questions:")
    for i, q in enumerate(deep_questions[:3], 1):
        print(f"\n{i}. [Layer {q['layer']}] {q['text']}")
        print(f"   Points: {q['points']}")
    
    # Answer one Layer 2 question
    if deep_questions:
        result = engine.process_answer(deep_questions[0]['question_id'], True, deep_questions[0])
        scores = engine.get_current_scores()
        print(f"\n--- Scores After Deep Dive ---")
        print(f"Nociceptive: {scores['nociceptive']} (should be 4)")
        
        assert scores['nociceptive'] == 4, f"Expected 4 points, got {scores['nociceptive']}"
    
    print("\n[OK] Deep dive questions working correctly")


def test_6_mixed_pain_detection():
    """Test mixed pain mechanism detection"""
    print_separator("TEST 6: Mixed Pain Detection")
    
    engine = IASPScoringEngine()
    
    # Answer multiple mechanism questions to create mixed presentation
    hook_questions = engine.get_layer1_hook_questions()
    
    # Nociceptive
    noci_q = [q for q in hook_questions if q['mechanism'] == 'nociceptive'][0]
    engine.process_answer(noci_q['question_id'], True, noci_q)
    
    # Neuropathic
    neuro_q = [q for q in hook_questions if q['mechanism'] == 'neuropathic'][0]
    engine.process_answer(neuro_q['question_id'], True, neuro_q)
    
    scores = engine.get_current_scores()
    print(f"--- Current Scores ---")
    print(f"Nociceptive: {scores['nociceptive']}")
    print(f"Neuropathic: {scores['neuropathic']}")
    print(f"Nociplastic: {scores['nociplastic']}")
    
    is_mixed = engine.is_mixed_pain()
    print(f"\nIs Mixed Pain? {is_mixed}")
    
    assert is_mixed, "Should detect mixed pain with equal scores"
    print("\n[OK] Mixed pain detection working correctly")


def test_7_critical_flags():
    """Test critical flag detection (oncological, inflammatory)"""
    print_separator("TEST 7: Critical Flag Detection")
    
    engine = IASPScoringEngine()
    
    # Get oncological question
    onco_questions = engine.get_special_category_questions('oncological', language='pt')
    
    print(f"Oncological Questions: {len(onco_questions)}")
    if onco_questions:
        q = onco_questions[0]
        print(f"\nQuestion: {q['text']}")
        print(f"Critical Flag: {q['is_critical_flag']}")
        print("Answer: SIM (Yes)")
        
        result = engine.process_answer(q['question_id'], True, q)
        
        print(f"\n--- Flags Triggered ---")
        for flag in result.get('flags_triggered', []):
            print(f"[{flag['type'].upper()}] {flag['message']}")
        
        print(f"\n--- Critical Flags Status ---")
        for flag_name, status in engine.critical_flags.items():
            if status:
                print(f"[WARNING] {flag_name}: {status}")
        
        assert engine.critical_flags['oncological'], "Oncological flag should be set"
    
    print("\n[OK] Critical flag detection working correctly")


def test_8_question_strategy():
    """Test next question selection strategy"""
    print_separator("TEST 8: Question Selection Strategy")
    
    engine = IASPScoringEngine()
    
    # Stage 1: Initial triage
    strategy = engine.get_next_question_strategy()
    print(f"Stage: {strategy['stage']}")
    print(f"Reason: {strategy['reason']}")
    if strategy['next_question']:
        print(f"Next Question: {strategy['next_question']['text'][:60]}...")
    
    assert strategy['stage'] == 'layer_1_triage', f"Expected layer_1_triage, got {strategy['stage']}"
    
    # Answer all hook questions for nociceptive
    hook_questions = [q for q in engine.get_layer1_hook_questions() if q['mechanism'] == 'nociceptive']
    for q in hook_questions:
        engine.process_answer(q['question_id'], True, q)
    
    # Stage 2: Should recommend deep dive
    strategy = engine.get_next_question_strategy()
    print(f"\n--- After Hook Questions ---")
    print(f"Stage: {strategy['stage']}")
    print(f"Reason: {strategy['reason']}")
    
    assert strategy['stage'] == 'deep_dive', f"Expected deep_dive, got {strategy['stage']}"
    
    print("\n[OK] Question selection strategy working correctly")


def test_9_final_assessment():
    """Test final IASP assessment generation"""
    print_separator("TEST 9: Final IASP Assessment")
    
    engine = IASPScoringEngine()
    
    # Simulate a neuropathic pain patient
    print("Simulating Neuropathic Pain Patient...")
    hook_questions = engine.get_layer1_hook_questions()
    
    # Answer both neuropathic hook questions
    neuro_hooks = [q for q in hook_questions if q['mechanism'] == 'neuropathic']
    for q in neuro_hooks:
        engine.process_answer(q['question_id'], True, q)
        print(f"[YES] {q['text'][:50]}...")
    
    # Answer some deep dive questions
    deep_q = engine.get_deep_dive_questions('neuropathic')
    for q in deep_q[:2]:
        engine.process_answer(q['question_id'], True, q)
        print(f"[YES] {q['text'][:50]}...")
    
    # Generate assessment
    assessment = engine.generate_iasp_assessment(language='pt')
    
    print(f"\n{'='*70}")
    print("FINAL IASP ASSESSMENT")
    print(f"{'='*70}")
    print(f"\nPrimary Mechanism: {assessment['mechanism_name']}")
    print(f"Is Mixed: {assessment['is_mixed']}")
    print(f"Confidence: {assessment['confidence']}")
    print(f"\n--- Scores ---")
    for mech, score in assessment['scores'].items():
        print(f"{mech.capitalize()}: {score}")
    print(f"\nTotal Score: {assessment['total_score']}")
    print(f"Questions Asked: {assessment['questions_asked']}")
    print(f"\nDescription: {assessment['description'][:100]}...")
    
    if assessment['critical_flags']:
        print(f"\n[ALERT] Critical Flags: {list(assessment['critical_flags'].keys())}")
    
    assert assessment['primary_mechanism'] == 'neuropathic', f"Expected neuropathic, got {assessment['primary_mechanism']}"
    assert assessment['confidence'] == 'high', f"Expected high confidence, got {assessment['confidence']}"
    
    print("\n[OK] Final assessment generation working correctly")


def test_10_mixed_pain_assessment():
    """Test mixed pain assessment"""
    print_separator("TEST 10: Mixed Pain Assessment")
    
    engine = IASPScoringEngine()
    
    print("Simulating Mixed Pain Patient (Noci + Neuro)...")
    
    # Answer hook questions from multiple mechanisms
    hook_questions = engine.get_layer1_hook_questions()
    
    # Nociceptive hooks
    noci_hooks = [q for q in hook_questions if q['mechanism'] == 'nociceptive']
    for q in noci_hooks:
        engine.process_answer(q['question_id'], True, q)
        print(f"[YES] {q['text'][:50]}...")
    
    # Neuropathic hooks
    neuro_hooks = [q for q in hook_questions if q['mechanism'] == 'neuropathic']
    for q in neuro_hooks:
        engine.process_answer(q['question_id'], True, q)
        print(f"[YES] {q['text'][:50]}...")
    
    # Generate assessment
    assessment = engine.generate_iasp_assessment(language='pt')
    
    print(f"\n{'='*70}")
    print("MIXED PAIN ASSESSMENT")
    print(f"{'='*70}")
    print(f"\nPrimary Mechanism: {assessment['mechanism_name']}")
    print(f"Is Mixed: {assessment['is_mixed']}")
    print(f"Contributing Mechanisms: {', '.join(assessment['contributing_mechanisms'])}")
    print(f"\n--- Scores ---")
    for mech, score in assessment['scores'].items():
        if score > 0:
            print(f"{mech.capitalize()}: {score}")
    
    assert assessment['is_mixed'], "Should detect mixed pain"
    assert len(assessment['contributing_mechanisms']) >= 2, "Should have multiple contributing mechanisms"
    
    print("\n[OK] Mixed pain assessment working correctly")


def run_all_tests():
    """Run all IASP scoring engine tests"""
    print("\n" + "="*70)
    print("IASP SCORING ENGINE - COMPREHENSIVE TEST SUITE")
    print("="*70)
    
    try:
        test_1_layer1_hook_questions()
        test_2_nociceptive_scoring()
        test_3_neuropathic_scoring()
        test_4_nociplastic_scoring()
        test_5_deep_dive_questions()
        test_6_mixed_pain_detection()
        test_7_critical_flags()
        test_8_question_strategy()
        test_9_final_assessment()
        test_10_mixed_pain_assessment()
        
        print("\n" + "="*70)
        print("SUCCESS: All IASP Scoring Engine tests passed!")
        print("="*70 + "\n")
        
    except AssertionError as e:
        print(f"\n[FAIL] Test failed: {e}")
        raise
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        raise


if __name__ == "__main__":
    run_all_tests()

