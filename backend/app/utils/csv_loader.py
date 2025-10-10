import pandas as pd
from typing import List, Dict, BinaryIO
REQUIRED=['ID','TRATAMENTO','FOCO','GATILHO_PRIMARIO','INSTRUÇÃO_A (I.U.F.)','PERGUNTA_GUIA_A','INSTRUÇÃO_B (I.U.F.)','PERGUNTA_GUIA_B','METAS_SMART_1 (Summary)']

def load_treatment_cards_csv(buf:BinaryIO)->List[Dict]:
    df=pd.read_csv(buf)
    for c in REQUIRED:
        if c not in df.columns:
            raise ValueError(f"Missing required column: {c}")
    rows=[]
    for _,r in df.iterrows():
        rows.append({
            'card_id':str(r['ID']),
            'tratamento':str(r['TRATAMENTO']),
            'foco':str(r['FOCO']),
            'gatilho_primario':str(r['GATILHO_PRIMARIO']),
            'instrucao_a':str(r['INSTRUÇÃO_A (I.U.F.)']),
            'pergunta_guia_a':str(r['PERGUNTA_GUIA_A']),
            'instrucao_b':str(r['INSTRUÇÃO_B (I.U.F.)']),
            'pergunta_guia_b':str(r['PERGUNTA_GUI_B']) if 'PERGUNTA_GUI_B' in df.columns else str(r['PERGUNTA_GUIA_B']),
            'metas_smart':str(r['METAS_SMART_1 (Summary)']),
        })
    return rows
