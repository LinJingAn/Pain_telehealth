#!/usr/bin/env python3
"""
Script to load treatment cards from CSV into the database
Usage: python load_treatment_cards.py
"""

import sys
import os

# Add the backend directory to the path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.utils.treatment_cards_loader import load_treatment_cards_from_csv # noqa: E402

def main():
    # Determine which CSV file to use
    utils_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(utils_dir, "data", "treatment_cards")
    csv_files = [
        "cartoes_tratamento_mestra.csv",  # English version
        "cartoes_tratamento_mestra_pt.csv"  # Portuguese version
    ]
    
    print("Treatment Cards Loader")
    print("=" * 50)
    
    # Try to find and load CSV file
    csv_path = None
    for csv_file in csv_files:
        full_path = os.path.join(data_dir, csv_file)
        if os.path.exists(full_path):
            csv_path = full_path
            print(f"Found CSV file: {csv_file}")
            break
    
    if not csv_path:
        print("Error: No CSV file found!")
        print(f"   Looking for: {', '.join(csv_files)}")
        print(f"   In directory: {data_dir}")
        return 1
    
    # Load the cards
    try:
        print(f"\nLoading treatment cards from: {os.path.basename(csv_path)}")
        count = load_treatment_cards_from_csv(csv_path)
        print(f"Successfully loaded {count} treatment cards!")
        print("\nCards loaded:")
        print("   - CARTAO_01: Sleep/Routines")
        print("   - CARTAO_02: Physical Activity (Light Walking)")
        print("   - CARTAO_03: Fear of Movement")
        print("   - CARTAO_04: Digital Support (Education)")
        print("   - CARTAO_13: Acceptance & Value (PBE/T-3)")
        print("   - CARTAO_14: Emotional Processing (PBE/T-3)")
        print("   - CARTAO_15: Cognitive Restructuring (PBE/T-3)")
        print("\nTreatment cards are now ready to use in the chat system!")
        return 0
    except Exception as e:
        print(f"Error loading cards: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())

