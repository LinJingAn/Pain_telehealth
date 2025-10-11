import csv
from typing import List, Dict
from sqlalchemy import insert
from app.core.database import SessionLocal, treatment_cards


def load_treatment_cards_from_csv(csv_file_path: str) -> int:
    """
    Load treatment cards from CSV file into the database
    
    Args:
        csv_file_path: Path to the CSV file containing treatment cards
        
    Returns:
        Number of cards inserted
    """
    cards_data = []
    
    with open(csv_file_path, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            card_data = {
                'card_id': row.get('ID', ''),
                'tratamento': row.get('TRATAMENTO_FOCO', ''),
                'foco': row.get('GATILHO_PRIMARIO', ''),
                'gatilho_primario': row.get('GATILHO_PRIMARIO', ''),
                'instrucao_a': row.get('INSTRUCAO_A', ''),
                'pergunta_guia_a': row.get('PERGUNTA_GUIA_A', ''),
                'instrucao_b': row.get('INSTRUCAO_B', ''),
                'pergunta_guia_b': row.get('PERGUNTA_GUIA_B', ''),
                'metas_smart': row.get('METAS_SMART', '')
            }
            cards_data.append(card_data)
    
    # Insert into database
    with SessionLocal.begin() as db:
        # Clear existing cards
        db.execute(treatment_cards.delete())
        
        # Insert new cards
        if cards_data:
            db.execute(insert(treatment_cards), cards_data)
    
    return len(cards_data)


def get_treatment_card_by_focus(focus_keyword: str) -> Dict:
    """
    Get a treatment card by focus keyword
    
    Args:
        focus_keyword: Keyword to search for (e.g., 'sleep', 'fear', 'activity')
        
    Returns:
        Treatment card data or None
    """
    with SessionLocal() as db:
        from sqlalchemy import select
        
        result = db.execute(
            select(treatment_cards)
            .where(treatment_cards.c.foco.ilike(f"%{focus_keyword}%"))
            .limit(1)
        ).mappings().first()
        
        return dict(result) if result else None


def list_all_treatment_cards() -> List[Dict]:
    """
    Get all treatment cards from the database
    
    Returns:
        List of all treatment cards
    """
    with SessionLocal() as db:
        from sqlalchemy import select
        
        results = db.execute(select(treatment_cards)).mappings().all()
        return [dict(r) for r in results]

