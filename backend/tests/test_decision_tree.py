#!/usr/bin/env python3
"""
Test script for Decision Tree Engine (D-01 to D-08)
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.decision_tree import get_decision_tree_engine

def test_basic_triage():
    """Test basic keyword matching and triage"""
    print("=" * 70)
    print("TEST 1: Basic Triage - Sleep Problems")
    print("=" * 70)
    
    engine = get_decision_tree_engine()
    
    # Simulate user input about sleep
    user_input = "Eu tenho muita dificuldade para dormir, acordo várias vezes à noite e estou sempre cansado"
    
    print(f"\nUser Input: {user_input}")
    print("\n--- Initial Triage Scores ---")
    scores = engine.score_initial_triage(user_input)
    
    for cat_id, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        if score > 0:
            category = engine.get_category_by_id(cat_id)
            print(f"{cat_id} ({category['name_pt']}): {score} points")
    
    print("\n--- Top 3 Categories ---")
    top_cats = engine.get_top_categories(3)
    for cat_id, score in top_cats:
        category = engine.get_category_by_id(cat_id)
        print(f"{cat_id}: {category['name_pt']} - Score: {score}")
    
    print("\n--- Next Question ---")
    flow = engine.get_conversation_flow()
    if flow['action'] == 'ask_question':
        q = flow['question']['question']
        print(f"Category: {flow['category']}")
        print(f"Question ID: {q['id']}")
        print(f"Question: {q['text_pt']}")
        print(f"Type: {q['type']}")

def test_red_flags():
    """Test red flag detection"""
    print("\n\n" + "=" * 70)
    print("TEST 2: Red Flag Detection")
    print("=" * 70)
    
    engine = get_decision_tree_engine()
    
    # Test input with red flag
    user_input = "Eu tenho dor nas costas e febre alta que não melhora"
    
    print(f"\nUser Input: {user_input}")
    print("\n--- Checking for Red Flags ---")
    
    red_flags = engine.check_red_flags(user_input)
    
    if red_flags:
        print(f"WARNING: RED FLAGS DETECTED: {len(red_flags)}")
        for flag in red_flags:
            print(f"   - {flag['flag']} (Category: {flag['category_name']})")
    else:
        print("OK: No red flags detected")

def test_question_flow():
    """Test complete question flow"""
    print("\n\n" + "=" * 70)
    print("TEST 3: Question Flow and Scoring")
    print("=" * 70)
    
    engine = get_decision_tree_engine()
    
    # Initial input
    user_input = "Eu tenho medo de me mover porque sinto que a dor vai piorar"
    print(f"\nInitial Input: {user_input}")
    
    scores = engine.score_initial_triage(user_input)
    top = engine.get_top_categories(1)[0]
    print(f"\nTop Category: {top[0]} (Score: {top[1]})")
    
    # Get first question
    question1 = engine.get_next_question(top[0])
    print(f"\nQuestion 1: {question1['question']['text_pt']}")
    
    # Simulate answer
    answer1 = "Eu evito levantar coisas pesadas e subir escadas"
    print(f"User Answer: {answer1}")
    
    result = engine.process_answer(top[0], question1['question']['id'], answer1)
    print(f"\nUpdated Scores: {result['current_scores']}")
    
    # Get next question
    question2 = engine.get_next_question(top[0], [question1['question']['id']])
    if question2:
        print(f"\nQuestion 2: {question2['question']['text_pt']}")

def test_final_assessment():
    """Test final assessment generation"""
    print("\n\n" + "=" * 70)
    print("TEST 4: Final Assessment Generation")
    print("=" * 70)
    
    engine = get_decision_tree_engine()
    
    # Simulate a completed assessment
    user_input = "Eu tenho ansiedade e muito estresse, não consigo relaxar"
    scores = engine.score_initial_triage(user_input)
    
    # Simulate some answers
    engine.process_answer("D-07", "mood", "Muito estressado e ansioso")
    engine.process_answer("D-07", "routine", False)
    
    print("\n--- Final Assessment ---")
    assessment = engine.generate_assessment_summary()
    
    print(f"\nPrimary Category: {assessment['primary_category']['name_pt']}")
    print(f"Description: {assessment['primary_category']['description']}")
    print(f"Score: {assessment['primary_category']['score']}")
    
    print(f"\nIASP Type: {assessment['iasp_types']['primary']}")
    
    print(f"\nTreatment Cards (Always): {assessment['treatment_cards']['always']}")
    
    if assessment['is_mixed']:
        print("\nWARNING: Mixed presentation detected")
        print("Top Categories:")
        for cat in assessment['top_categories']:
            print(f"  - {cat['name_pt']} (Score: {cat['score']})")

if __name__ == "__main__":
    print("Decision Tree Engine - Test Suite")
    print("=" * 70)
    
    test_basic_triage()
    test_red_flags()
    test_question_flow()
    test_final_assessment()
    
    print("\n\n" + "=" * 70)
    print("SUCCESS: All tests completed!")
    print("=" * 70)

