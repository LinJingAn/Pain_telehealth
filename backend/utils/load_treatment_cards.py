import sys
import os
import csv

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.core.database import get_db_cursor  # noqa: E402

def load_treatment_cards_from_csv(csv_path: str) -> int:
    loaded_count = 0
    skipped_count = 0
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            try:
                card_id = (
                    row.get('card_id') or 
                    row.get('CARTAO_ID') or 
                    row.get('ID') or
                    row.get('id')
                )
                
                if not card_id:
                    print(f"[SKIP] Row missing card_id: {row}")
                    continue
                
                with get_db_cursor() as cur:
                    cur.execute(
                        "SELECT card_id FROM treatment_cards WHERE card_id = %s",
                        (card_id,)
                    )
                    existing = cur.fetchone()
                
                if existing:
                    print(f"[SKIP] {card_id} already exists")
                    skipped_count += 1
                    continue
                
                tratamento = (
                    row.get('TRATAMENTO') or 
                    row.get('tratamento') or 
                    row.get('TRATAMENTO_FOCO') or 
                    ''
                )
                foco = (
                    row.get('FOCO') or 
                    row.get('foco') or 
                    ''
                )
                gatilho_primario = (
                    row.get('GATILHO_PRIMARIO') or 
                    row.get('gatilho_primario') or 
                    ''
                )
                instrucao_a = (
                    row.get('INSTRUCAO_A') or 
                    row.get('instrucao_a') or 
                    ''
                )
                pergunta_guia_a = (
                    row.get('PERGUNTA_GUIA_A') or 
                    row.get('pergunta_guia_a') or 
                    ''
                )
                instrucao_b = (
                    row.get('INSTRUCAO_B') or 
                    row.get('instrucao_b') or 
                    ''
                )
                pergunta_guia_b = (
                    row.get('PERGUNTA_GUIA_B') or 
                    row.get('pergunta_guia_b') or 
                    ''
                )
                metas_smart = (
                    row.get('METAS_SMART') or 
                    row.get('metas_smart') or 
                    ''
                )
                
                with get_db_cursor() as cur:
                    cur.execute("""
                        INSERT INTO treatment_cards 
                        (card_id, tratamento, foco, gatilho_primario, instrucao_a, 
                         pergunta_guia_a, instrucao_b, pergunta_guia_b, metas_smart)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        card_id, tratamento, foco, gatilho_primario,
                        instrucao_a, pergunta_guia_a, instrucao_b,
                        pergunta_guia_b, metas_smart
                    ))
                
                print(f"[OK] Loaded {card_id}: {tratamento or 'N/A'}")
                loaded_count += 1
                
            except Exception as e:
                print(f"[ERROR] Failed to load row: {e}")
                continue
    
    print(f"\n[SUMMARY] Loaded: {loaded_count}, Skipped: {skipped_count}")
    return loaded_count

def main():
    utils_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(utils_dir, "data", "treatment_cards")
    csv_files = [
        "cartoes_tratamento_mestra_pt.csv",
        "cartoes_tratamento_mestra.csv",
    ]
    
    print("Treatment Cards Loader (PostgreSQL)")
    print("=" * 50)
    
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
    
    try:
        print(f"\nLoading treatment cards from: {os.path.basename(csv_path)}")
        count = load_treatment_cards_from_csv(csv_path)
        
        if count > 0:
            print(f"\n[SUCCESS] Successfully loaded {count} treatment cards!")
            print("\nExample cards loaded:")
            print("   - CARTAO_01: Sleep/Routines")
            print("   - CARTAO_02: Physical Activity (Light Walking)")
            print("   - CARTAO_03: Fear of Movement")
            print("   - CARTAO_04: Digital Support (Education)")
            print("   - CARTAO_13: Acceptance & Value (PBE/T-3)")
            print("   - CARTAO_14: Emotional Processing (PBE/T-3)")
            print("   - CARTAO_15: Cognitive Restructuring (PBE/T-3)")
            print("\nTreatment cards are now ready to use in the chat system!")
        else:
            print("\n[INFO] No new cards loaded (all already exist)")
        
        return 0
    except Exception as e:
        print(f"Error loading cards: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())

