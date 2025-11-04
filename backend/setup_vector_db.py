#!/usr/bin/env python3
"""
Setup script for PostgreSQL vector database
Initializes tables and populates with pain management knowledge
"""

import asyncio
import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

import asyncpg
from app.services.vector_knowledge_base import VectorKnowledgeBase


async def setup_database():
    """Setup vector database with tables and initial data"""
    
    print("🚀 Setting up PostgreSQL Vector Database for Pain Management")
    print("="*60)
    
    # Initialize knowledge base
    kb = VectorKnowledgeBase()
    
    try:
        # Initialize database connection and create tables
        print("\n1. Initializing database connection...")
        await kb.initialize()
        print("✅ Database connected and tables created")
        
        # Populate with initial knowledge
        print("\n2. Populating knowledge base with clinical content...")
        await kb.populate_knowledge_base()
        print("✅ Knowledge base populated with pain management content")
        
        # Add sample similar cases for demonstration
        print("\n3. Adding sample similar cases...")
        await add_sample_cases(kb)
        print("✅ Sample cases added")
        
        print("\n" + "="*60)
        print("✅ Vector database setup complete!")
        print("\nThe database now contains:")
        print("  • Pain management knowledge articles")
        print("  • Evidence-based treatment recommendations")
        print("  • Sample similar patient cases")
        print("  • Vector embeddings for semantic search")
        
    except Exception as e:
        print(f"\n❌ Error during setup: {str(e)}")
        raise
    
    finally:
        await kb.close()


async def add_sample_cases(kb: VectorKnowledgeBase):
    """Add sample similar cases to the database"""
    
    sample_cases = [
        {
            "case_description": "45-year-old with sharp pain radiating down leg, worse with stress, allodynia present. Duration 4 months.",
            "pain_pattern": {
                "location": "lower_back",
                "spread": "down_leg",
                "quality": ["sharp", "burning"],
                "duration": "4_months"
            },
            "successful_treatments": {
                "medication": "Gabapentin 300mg tid with good response",
                "therapy": "CBT for pain catastrophizing - significant improvement",
                "exercise": "Graded walking program starting 5 min/day",
                "self_management": "Daily mindfulness meditation 10 minutes"
            },
            "outcome": "60% pain reduction after 3 months, returned to work part-time, improved sleep quality"
        },
        {
            "case_description": "52-year-old with burning pain, hypersensitivity to light touch, stress and sleep strongly affect pain. Chronic 2+ years.",
            "pain_pattern": {
                "location": "multiple",
                "spread": "widespread",
                "quality": ["burning", "aching"],
                "duration": "2_years"
            },
            "successful_treatments": {
                "medication": "Duloxetine 60mg daily",
                "therapy": "Pain neuroscience education program",
                "exercise": "Tai chi 2x weekly",
                "sleep": "Sleep hygiene protocol with melatonin",
                "stress": "MBSR program 8 weeks"
            },
            "outcome": "Functional improvement, pain intensity reduced 40%, better coping strategies, improved quality of life"
        },
        {
            "case_description": "38-year-old with sharp radiating pain down both legs, hyperalgesia, poor sleep exacerbates symptoms. 6 weeks duration.",
            "pain_pattern": {
                "location": "lower_back",
                "spread": "bilateral_legs",
                "quality": ["sharp", "electric"],
                "duration": "6_weeks"
            },
            "successful_treatments": {
                "medication": "NSAIDs with muscle relaxant short-term",
                "therapy": "McKenzie method physical therapy",
                "manual": "Spinal mobilization techniques",
                "education": "Back school program",
                "activity": "Activity pacing with gradual return to normal activities"
            },
            "outcome": "Complete resolution within 12 weeks, maintained with exercise program"
        }
    ]
    
    async with kb.pool.acquire() as conn:
        for case in sample_cases:
            # Create case summary for embedding
            case_text = f"{case['case_description']} Treatments: {case['successful_treatments']} Outcome: {case['outcome']}"
            embedding = kb.generate_embedding(case_text)
            
            # Insert into database - convert embedding to string format
            await conn.execute('''
                INSERT INTO similar_cases (
                    case_description, 
                    pain_pattern, 
                    successful_treatments, 
                    outcome, 
                    embedding
                )
                VALUES ($1, $2, $3, $4, $5::vector)
            ''', 
                case['case_description'],
                json.dumps(case['pain_pattern']),
                json.dumps(case['successful_treatments']),
                case['outcome'],
                str(embedding)
            )


if __name__ == "__main__":
    # Check for required environment variables
    required_vars = [
        "OPENAI_API_KEY",
        "POSTGRES_HOST",
        "POSTGRES_PORT", 
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB"
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print("❌ Missing required environment variables:")
        for var in missing_vars:
            print(f"  • {var}")
        print("\nPlease add these to your .env file")
        exit(1)
    
    # Run setup
    asyncio.run(setup_database())
