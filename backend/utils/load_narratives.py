#!/usr/bin/env python3
"""
Script to load narrative catalog into the database
Usage: python load_narratives.py
"""

import sys
import os

# Add the backend directory to the path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.core.database import SessionLocal, narratives
from sqlalchemy import insert, select

# Narrative catalog data
NARRATIVES_CATALOG = [
    {
        'narrative_id': 'N01',
        'title': 'Dor Crônica Geral',
        'description': 'Dor persistente por mais de 3 meses sem causa identificável clara',
        'category': 'chronic_pain_general'
    },
    {
        'narrative_id': 'N02',
        'title': 'Dor nas Costas',
        'description': 'Dor lombar ou dorsal crônica',
        'category': 'back_pain'
    },
    {
        'narrative_id': 'N03',
        'title': 'Problemas de Sono',
        'description': 'Insônia ou sono de má qualidade relacionado à dor',
        'category': 'sleep_issues'
    },
    {
        'narrative_id': 'N04',
        'title': 'Medo e Ansiedade',
        'description': 'Medo relacionado à dor ou ansiedade sobre a condição',
        'category': 'fear_anxiety'
    },
    {
        'narrative_id': 'N05',
        'title': 'Dificuldade de Movimento',
        'description': 'Limitação de atividades físicas devido à dor ou medo',
        'category': 'movement_issues'
    },
    {
        'narrative_id': 'N06',
        'title': 'Alterações de Humor',
        'description': 'Humor baixo, tristeza ou sintomas depressivos relacionados à dor',
        'category': 'mood_issues'
    },
    {
        'narrative_id': 'N07',
        'title': 'Dor Neuropática',
        'description': 'Dor tipo queimação, choque ou formigamento',
        'category': 'neuropathic_pain'
    },
    {
        'narrative_id': 'N08',
        'title': 'Dor de Cabeça Crônica',
        'description': 'Cefaleia ou enxaqueca recorrente',
        'category': 'headache'
    },
    {
        'narrative_id': 'N09',
        'title': 'Dor Articular',
        'description': 'Dor nas articulações (joelhos, quadris, mãos)',
        'category': 'joint_pain'
    },
    {
        'narrative_id': 'N10',
        'title': 'Fibromialgia',
        'description': 'Dor generalizada com pontos sensíveis',
        'category': 'fibromyalgia'
    },
]

def main():
    print("Narrative Catalog Loader")
    print("=" * 50)
    
    with SessionLocal.begin() as db:
        loaded_count = 0
        skipped_count = 0
        
        for narrative_data in NARRATIVES_CATALOG:
            # Check if narrative already exists
            existing = db.execute(
                select(narratives)
                .where(narratives.c.narrative_id == narrative_data['narrative_id'])
            ).first()
            
            if existing:
                print(f"⏭️  Skipping {narrative_data['narrative_id']} - already exists")
                skipped_count += 1
                continue
            
            # Insert narrative
            db.execute(insert(narratives).values(**narrative_data))
            print(f"✅ Loaded {narrative_data['narrative_id']}: {narrative_data['title']}")
            loaded_count += 1
    
    print("\n" + "=" * 50)
    print(f"✅ Successfully loaded {loaded_count} narratives")
    print(f"⏭️  Skipped {skipped_count} existing narratives")
    print(f"📊 Total narratives in catalog: {len(NARRATIVES_CATALOG)}")
    print("\nNarratives are now ready to use in the MCR mapping engine!")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

