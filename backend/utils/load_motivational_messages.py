#!/usr/bin/env python3
"""
Script to load motivational messages into the database
Usage: python load_motivational_messages.py
"""

import sys
import os

# Add the backend directory to the path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.core.database import SessionLocal
from app.diary.summary import seed_motivational_messages

def main():
    print("Motivational Messages Loader")
    print("=" * 50)
    
    with SessionLocal.begin() as db:
        try:
            seed_motivational_messages(db)
            print("✅ Successfully loaded motivational messages!")
            print("\nLoaded messages for contexts:")
            print("   - progress: Messages for patients showing improvement")
            print("   - struggling: Supportive messages for difficult times")
            print("   - milestone: Celebration messages for achievements")
            print("   - general: General encouragement messages")
            print("\nMotivational messages are now ready for diary summaries!")
            return 0
        except Exception as e:
            print(f"❌ Error loading messages: {e}")
            import traceback
            traceback.print_exc()
            return 1

if __name__ == "__main__":
    sys.exit(main())

