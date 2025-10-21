"""
SMART Goal Composer Module
Generates personalized SMART goals based on treatment cards and patient context
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, insert
from app.core.database import smart_goals, treatment_cards
from app.llm.generator import generate_answer


def compose_smart_goal_from_treatment(
    treatment_id: str,
    patient_context: str = "",
    db: Session = None
) -> Dict[str, Any]:
    """
    Compose a SMART goal from a treatment card
    
    Args:
        treatment_id: Treatment card ID (e.g., 'CARTAO_01')
        patient_context: Additional context about the patient
        db: Database session (optional, for loading treatment card data)
    
    Returns:
        Dictionary with SMART goal components
    """
    # Load treatment card if database provided
    card_data = None
    if db:
        card = db.execute(
            select(treatment_cards)
            .where(treatment_cards.c.card_id == treatment_id)
        ).mappings().first()
        if card:
            card_data = dict(card)
    
    # Use treatment card SMART goals template or generate new
    if card_data and card_data.get('metas_smart'):
        base_goal = card_data['metas_smart']
    else:
        # Default templates for each treatment card
        base_goal = get_default_smart_template(treatment_id)
    
    # Parse SMART components
    smart_components = parse_smart_goal(base_goal, patient_context)
    
    return {
        'treatment_id': treatment_id,
        'goal_text': base_goal,
        'specific': smart_components['specific'],
        'measurable': smart_components['measurable'],
        'achievable': smart_components['achievable'],
        'relevant': smart_components['relevant'],
        'time_bound': smart_components['time_bound'],
        'status': 'active'
    }


def parse_smart_goal(goal_text: str, context: str = "") -> Dict[str, str]:
    """
    Parse a goal text into SMART components
    
    Format expected: "S: ...; M: ...; A: ...; R: ...; T: ..."
    """
    components = {
        'specific': '',
        'measurable': '',
        'achievable': '',
        'relevant': '',
        'time_bound': ''
    }
    
    # Try to extract structured components
    if 'S:' in goal_text or 'M:' in goal_text:
        # Parse structured format
        parts = goal_text.split(';')
        for part in parts:
            part = part.strip()
            if part.startswith('S:'):
                components['specific'] = part[2:].strip()
            elif part.startswith('M:'):
                components['measurable'] = part[2:].strip()
            elif part.startswith('A:'):
                components['achievable'] = part[2:].strip()
            elif part.startswith('R:'):
                components['relevant'] = part[2:].strip()
            elif part.startswith('T:'):
                components['time_bound'] = part[2:].strip()
    else:
        # Unstructured goal - use as specific
        components['specific'] = goal_text
        
        # Infer other components based on common patterns
        if 'por' in goal_text and 'dias' in goal_text:
            # Extract time bound
            import re
            match = re.search(r'por (\d+) dias?', goal_text)
            if match:
                components['time_bound'] = f"{match.group(1)} dias"
        
        if any(word in goal_text.lower() for word in ['vezes', 'minutos', 'horas', '/10']):
            # Extract measurable
            components['measurable'] = 'Pode ser medido através de frequência ou intensidade'
    
    return components


def get_default_smart_template(treatment_id: str) -> str:
    """Get default SMART goal template for a treatment card"""
    templates = {
        'CARTAO_01': 'S: Dormir no mesmo horário; M: por 7 dias consecutivos; A: Estabelecer rotina noturna; R: Melhorar qualidade do sono; T: 1 semana',
        'CARTAO_02': 'S: Caminhar levemente; M: 20 minutos; A: 3x por semana; R: Aumentar atividade física; T: 2 semanas',
        'CARTAO_03': 'S: Tentar 3 movimentos; M: baixo risco; A: 1x/dia; R: Reduzir medo de movimento; T: 5 dias',
        'CARTAO_04': 'S: Buscar "dor e sistema nervoso"; M: 2 links/vídeos; A: educação sobre dor; R: Entender a dor; T: hoje',
    }
    return templates.get(treatment_id, 'S: Definir objetivo específico; M: Com medidas claras; A: Realizável; R: Relevante para minha condição; T: Prazo definido')


def create_smart_goal_for_session(
    db: Session,
    session_id: int,
    treatment_id: str,
    narrative_id: Optional[str] = None,
    patient_context: str = ""
) -> int:
    """
    Create and save a SMART goal for a session
    
    Returns:
        ID of the created SMART goal
    """
    goal_data = compose_smart_goal_from_treatment(
        treatment_id=treatment_id,
        patient_context=patient_context,
        db=db
    )
    
    result = db.execute(
        insert(smart_goals).values(
            session_id=session_id,
            treatment_id=treatment_id,
            narrative_id=narrative_id,
            goal_text=goal_data['goal_text'],
            specific=goal_data['specific'],
            measurable=goal_data['measurable'],
            achievable=goal_data['achievable'],
            relevant=goal_data['relevant'],
            time_bound=goal_data['time_bound'],
            status='active'
        ).returning(smart_goals.c.id)
    )
    
    return result.scalar_one()


def generate_personalized_smart_goal(
    treatment_id: str,
    patient_name: str,
    pain_context: str,
    use_llm: bool = True
) -> str:
    """
    Generate a personalized SMART goal using LLM
    
    Args:
        treatment_id: Treatment card ID
        patient_name: Patient's name
        pain_context: Context about patient's pain and situation
        use_llm: Whether to use LLM for personalization
    
    Returns:
        Personalized SMART goal text
    """
    base_template = get_default_smart_template(treatment_id)
    
    if not use_llm:
        return base_template
    
    prompt = f"""Você é um especialista em criar metas SMART para manejo de dor crônica.

Paciente: {patient_name}
Contexto: {pain_context}
Tratamento Base: {treatment_id}
Template SMART: {base_template}

Crie uma meta SMART personalizada seguindo este formato:
S: [Específico] - Algo concreto que o paciente pode fazer
M: [Mensurável] - Como medir o progresso (frequência, duração, intensidade)
A: [Atingível] - Realista dado o contexto do paciente
R: [Relevante] - Conectado ao objetivo de reduzir dor
T: [Tempo] - Prazo específico

Responda APENAS com a meta SMART no formato acima, sem explicações adicionais."""

    try:
        personalized = generate_answer(prompt, [])
        # Validate that response follows SMART format
        if 'S:' in personalized and 'M:' in personalized:
            return personalized.strip()
    except Exception:
        pass
    
    # Fallback to template
    return base_template


def update_goal_status(db: Session, goal_id: int, new_status: str):
    """Update the status of a SMART goal"""
    from sqlalchemy import update
    from datetime import datetime
    
    db.execute(
        update(smart_goals)
        .where(smart_goals.c.id == goal_id)
        .values(status=new_status, updated_at=datetime.utcnow())
    )

