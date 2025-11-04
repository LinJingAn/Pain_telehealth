#!/usr/bin/env python3
"""
Upload Treatment Cards to Unified Vector Database
Loads treatment cards from CSV and stores in vector database
"""

import asyncio
import os
import sys
import csv
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from app.services.vector_knowledge_base import get_knowledge_base


async def upload_treatment_cards_from_csv(csv_path: str, kb):
    """
    Upload treatment cards from CSV file to unified vector database
    
    Args:
        csv_path: Path to CSV file with treatment cards
        kb: VectorKnowledgeBase instance
    
    Returns:
        int: Number of cards uploaded
    """
    
    print(f"\n📋 Loading treatment cards from: {os.path.basename(csv_path)}")
    print("-" * 60)
    
    uploaded_count = 0
    
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            cards = list(reader)
        
        if not cards:
            print("⚠️  No cards found in CSV")
            return 0
        
        print(f"Found {len(cards)} treatment cards\n")
        
        async with kb.pool.acquire() as conn:
            for card in cards:
                try:
                    # Extract card data (flexible column names)
                    card_id = (
                        card.get("card_id") or
                        card.get("CARTAO_ID") or
                        card.get("ID") or
                        card.get("id")
                    )
                    
                    if not card_id:
                        print(f"  ⚠️  Skipping card without ID")
                        continue
                    
                    tratamento = (
                        card.get("TRATAMENTO") or
                        card.get("tratamento") or
                        card.get("TRATAMENTO_FOCO") or
                        ""
                    )
                    foco = card.get("FOCO") or card.get("foco") or ""
                    gatilho = card.get("GATILHO_PRIMARIO") or card.get("gatilho_primario") or ""
                    instrucao_a = card.get("INSTRUCAO_A") or card.get("instrucao_a") or ""
                    pergunta_a = card.get("PERGUNTA_GUIA_A") or card.get("pergunta_guia_a") or ""
                    instrucao_b = card.get("INSTRUCAO_B") or card.get("instrucao_b") or ""
                    pergunta_b = card.get("PERGUNTA_GUIA_B") or card.get("pergunta_guia_b") or ""
                    metas = card.get("METAS_SMART") or card.get("metas_smart") or ""
                    
                    # Create comprehensive content
                    content = f"""
Treatment Protocol: {tratamento}

Focus Area: {foco}
Primary Trigger: {gatilho}

Instructions (Part A):
{instrucao_a}

Guiding Question A: {pergunta_a}

Instructions (Part B):
{instrucao_b}

Guiding Question B: {pergunta_b}

SMART Goals:
{metas}
""".strip()
                    
                    # Create title
                    title = f"{card_id}: {tratamento}" if tratamento else card_id
                    
                    # Generate embedding
                    embedding = kb.generate_embedding(content)
                    
                    # Store in pain_knowledge
                    await conn.execute('''
                        INSERT INTO pain_knowledge 
                        (category, subcategory, title, content, metadata, embedding)
                        VALUES ($1, $2, $3, $4, $5, $6::vector)
                    ''',
                        'treatment_protocol',
                        foco or 'general',
                        title,
                        content,
                        f'{{"card_id": "{card_id}", "source": "treatment_cards", "trigger": "{gatilho}"}}',
                        str(embedding)
                    )
                    
                    uploaded_count += 1
                    print(f"  ✓ {card_id}: {tratamento[:50]}...")
                    
                except Exception as e:
                    print(f"  ✗ Failed to upload {card_id}: {str(e)}")
                    continue
        
        print(f"\n✅ Successfully uploaded {uploaded_count}/{len(cards)} treatment cards")
        return uploaded_count
        
    except Exception as e:
        print(f"\n❌ Error loading cards: {str(e)}")
        import traceback
        traceback.print_exc()
        return 0


async def main():
    """Main upload process"""
    
    print("=" * 70)
    print("TREATMENT CARDS UPLOAD TO UNIFIED VECTOR DATABASE")
    print("=" * 70)
    
    # Default CSV paths
    utils_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "utils")
    data_dir = os.path.join(utils_dir, "data", "treatment_cards")
    
    csv_files = [
        "cartoes_tratamento_mestra_pt.csv",
        "cartoes_tratamento_mestra.csv",
        "treatment_cards.csv",
    ]
    
    # Find CSV file
    csv_path = None
    
    if len(sys.argv) >= 2:
        # Use provided path
        csv_path = sys.argv[1]
        if not os.path.exists(csv_path):
            print(f"❌ File not found: {csv_path}")
            return 1
    else:
        # Search default locations
        for csv_file in csv_files:
            full_path = os.path.join(data_dir, csv_file)
            if os.path.exists(full_path):
                csv_path = full_path
                print(f"ℹ️  Using default: {csv_file}")
                break
    
    if not csv_path:
        print("Usage: python upload_treatment_cards.py <csv_file_path>")
        print("\nExamples:")
        print('  python upload_treatment_cards.py "data/treatment_cards.csv"')
        print('  python upload_treatment_cards.py "path/to/cartoes_tratamento.csv"')
        print("\nCSV Format Expected:")
        print("  Columns: card_id, TRATAMENTO, FOCO, GATILHO_PRIMARIO,")
        print("           INSTRUCAO_A, PERGUNTA_GUIA_A, INSTRUCAO_B,")
        print("           PERGUNTA_GUIA_B, METAS_SMART")
        print(f"\n💡 Tip: Place your CSV in: {data_dir}")
        return 1
    
    print(f"\n📁 CSV File: {os.path.basename(csv_path)}\n")
    
    try:
        # Initialize knowledge base
        print("🔌 Connecting to unified vector database...")
        kb = await get_knowledge_base()
        print("✅ Connected\n")
        
        # Upload cards
        count = await upload_treatment_cards_from_csv(csv_path, kb)
        
        # Close connection
        await kb.close()
        
        if count > 0:
            print("\n" + "=" * 70)
            print("UPLOAD COMPLETE!")
            print("=" * 70)
            print(f"\n📊 Total treatment cards uploaded: {count}")
            print("\nYour AI can now use these protocols for:")
            print("  • Personalized treatment recommendations")
            print("  • Step-by-step guidance")
            print("  • SMART goal setting")
            print("\n💡 Test with: python test_comprehensive_profile.py")
        else:
            print("\n⚠️  No cards were uploaded")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
