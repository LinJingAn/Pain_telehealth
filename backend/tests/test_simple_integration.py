"""
Simple Integration Test for Complete Pain Assessment
Tests the core functionality without complex flows
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.decision_tree import get_decision_tree_engine
from app.services.iasp_scoring_engine import get_iasp_engine
from app.services.pain_profile_generator import get_profile_generator
from app.services.treatment_recommender import get_treatment_recommender


def test_full_integration():
    """Test full integration of all systems"""
    print("\n" + "="*70)
    print("FULL INTEGRATION TEST")
    print("="*70 + "\n")
    
    # Step 1: Initialize all engines
    print("Step 1: Initializing engines...")
    dt_engine = get_decision_tree_engine()
    iasp_engine = get_iasp_engine()
    profile_gen = get_profile_generator()
    treatment_rec = get_treatment_recommender()
    print("[OK] All engines initialized\n")
    
    # Step 2: Run Decision Tree assessment
    print("Step 2: Running Decision Tree assessment...")
    user_input = "Eu tenho medo de me mover porque sinto que a dor vai piorar"
    dt_scores = dt_engine.score_initial_triage(user_input)
    print(f"DT Scores: {dt_scores}")
    
    # Simulate answers
    top_cat = dt_engine.get_top_categories(1)[0]
    print(f"Top Category: {top_cat[0]} (Score: {top_cat[1]})")
    
    dt_assessment = dt_engine.generate_assessment_summary()
    print(f"Primary Category: {dt_assessment['primary_category']}")
    print("[OK] Decision Tree complete\n")
    
    # Step 3: Run IASP assessment
    print("Step 3: Running IASP assessment...")
    hook_questions = iasp_engine.get_layer1_hook_questions()
    print(f"Available hook questions: {len(hook_questions)}")
    
    # Simulate answering neuropathic questions
    neuro_hooks = [q for q in hook_questions if q['mechanism'] == 'neuropathic']
    for q in neuro_hooks:
        iasp_engine.process_answer(q['question_id'], True, q)
    
    iasp_scores = iasp_engine.get_current_scores()
    print(f"IASP Scores: {iasp_scores}")
    
    iasp_assessment = iasp_engine.generate_iasp_assessment()
    print(f"Primary Mechanism: {iasp_assessment['primary_mechanism']}")
    print(f"Confidence: {iasp_assessment['confidence']}")
    print("[OK] IASP assessment complete\n")
    
    # Step 4: Get treatment recommendations
    print("Step 4: Getting treatment recommendations...")
    treatments = treatment_rec.get_recommendations(dt_assessment, iasp_assessment)
    print(f"Always treatments: {len(treatments['always'])}")
    for t in treatments['always'][:3]:
        print(f"  - {t['id']}: {t['name']}")
    print(f"Conditional treatments: {len(treatments['conditional'])}")
    print("[OK] Treatment recommendations generated\n")
    
    # Step 5: Generate pain profile
    print("Step 5: Generating pain profile...")
    user_answers = {'test': 'test'}
    profile = profile_gen.generate_profile(
        dt_assessment,
        iasp_assessment,
        user_answers,
        language='pt'
    )
    
    sections = profile.get('sections', {})
    print(f"Profile sections: {len(sections)}")
    for section_key in sections.keys():
        section = sections[section_key]
        print(f"  - {section.get('title', section_key)[:50]}")
    print("[OK] Pain profile generated\n")
    
    # Step 6: Export formats
    print("Step 6: Testing export formats...")
    text_export = profile_gen.format_as_text(profile)
    html_export = profile_gen.format_as_html(profile)
    print(f"Text export: {len(text_export)} chars")
    print(f"HTML export: {len(html_export)} chars")
    print("[OK] Export formats working\n")
    
    # Final verification
    print("="*70)
    print("VERIFICATION")
    print("="*70)
    assert len(sections) == 5, f"Expected 5 sections, got {len(sections)}"
    assert len(treatments['always']) > 0, "Should have always treatments"
    assert iasp_scores['neuropathic'] > 0, "Should have neuropathic score"
    assert len(text_export) > 500, "Text export should be substantial"
    assert '<div class="pain-profile">' in html_export, "HTML should have main div"
    
    print("\n[SUCCESS] All integration checks passed!")
    print("="*70 + "\n")
    
    return profile


if __name__ == "__main__":
    try:
        profile = test_full_integration()
        print("\n[COMPLETE] Full integration test successful!")
        print(f"\nGenerated profile at: {profile.get('generated_at')}")
    except Exception as e:
        print(f"\n[ERROR] Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        raise

