"""
Diary Summary Generator with Motivational Messages
Creates weekly summaries with personalized motivational texts
"""
from typing import Dict, Any, Optional
from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, insert
from app.core.database import diary_summaries, motivational_messages
from app.diary.manager import calculate_statistics, get_last_seven_days_entries
from app.llm.generator import generate_answer
import random


def generate_seven_day_summary(
    db: Session,
    session_id: int,
    end_date: Optional[date] = None,
    use_llm: bool = True
) -> Dict[str, Any]:
    """
    Generate a comprehensive 7-day diary summary with motivational message
    
    Args:
        db: Database session
        session_id: Session ID
        end_date: End date for summary (defaults to today)
        use_llm: Whether to use LLM for generating personalized summary
    
    Returns:
        Dictionary with summary data and motivational message
    """
    if end_date is None:
        end_date = date.today()
    
    start_date = end_date - timedelta(days=6)
    
    # Calculate statistics
    stats = calculate_statistics(db, session_id, start_date, end_date)
    
    # Generate summary text
    if use_llm and stats['total_entries'] > 0:
        summary_text = generate_llm_summary(stats, start_date, end_date)
    else:
        summary_text = generate_template_summary(stats, start_date, end_date)
    
    # Get appropriate motivational message
    motivational_msg = get_motivational_message(db, stats, session_id)
    
    return {
        'summary_type': 'weekly',
        'start_date': start_date,
        'end_date': end_date,
        'total_entries': stats['total_entries'],
        'avg_pain_intensity': stats['avg_pain_intensity'],
        'avg_sleep_quality': stats['avg_sleep_quality'],
        'medication_days': stats['medication_days'],
        'common_triggers': stats['common_triggers'],
        'common_moods': stats['common_moods'],
        'summary_text': summary_text,
        'motivational_message': motivational_msg,
        'entries_by_date': stats.get('entries_by_date', {})
    }


def generate_template_summary(
    stats: Dict[str, Any],
    start_date: date,
    end_date: date
) -> str:
    """Generate a template-based summary text"""
    if stats['total_entries'] == 0:
        return f"Nenhuma entrada de diário registrada entre {start_date.strftime('%d/%m/%Y')} e {end_date.strftime('%d/%m/%Y')}."
    
    summary_parts = [
        f"Resumo do Diário de Dor ({start_date.strftime('%d/%m/%Y')} a {end_date.strftime('%d/%m/%Y')})",
        f"\nTotal de entradas: {stats['total_entries']} dias",
    ]
    
    if stats['avg_pain_intensity'] is not None:
        summary_parts.append(f"Intensidade média da dor: {stats['avg_pain_intensity']}/10")
    
    if stats['avg_sleep_quality'] is not None:
        summary_parts.append(f"Qualidade média do sono: {stats['avg_sleep_quality']}/10")
    
    if stats['medication_days'] > 0:
        summary_parts.append(f"Dias com medicação: {stats['medication_days']}")
    
    if stats['common_triggers']:
        triggers_text = ", ".join(stats['common_triggers'][:3])
        summary_parts.append(f"Gatilhos mais frequentes: {triggers_text}")
    
    if stats['common_moods']:
        moods_text = ", ".join(stats['common_moods'])
        summary_parts.append(f"Humor predominante: {moods_text}")
    
    return "\n".join(summary_parts)


def generate_llm_summary(
    stats: Dict[str, Any],
    start_date: date,
    end_date: date
) -> str:
    """Generate an LLM-based personalized summary"""
    prompt = f"""Você é um assistente de saúde especializado em dor crônica. Crie um resumo semanal empático e útil do diário de dor de um paciente.

Período: {start_date.strftime('%d/%m/%Y')} a {end_date.strftime('%d/%m/%Y')}

Estatísticas:
- Total de entradas: {stats['total_entries']} dias
- Intensidade média da dor: {stats['avg_pain_intensity']}/10
- Qualidade média do sono: {stats['avg_sleep_quality']}/10
- Dias com medicação: {stats['medication_days']}
- Gatilhos frequentes: {', '.join(stats['common_triggers'][:3]) if stats['common_triggers'] else 'Não registrados'}
- Humor predominante: {', '.join(stats['common_moods']) if stats['common_moods'] else 'Não registrado'}

Crie um resumo breve (3-4 frases) que:
1. Reconheça o esforço do paciente em manter o diário
2. Destaque padrões importantes (dor, sono, gatilhos)
3. Seja empático e encorajador
4. Evite jargão técnico

Responda APENAS com o resumo, sem cabeçalhos ou formatação adicional."""

    try:
        summary = generate_answer(prompt, [])
        if summary and len(summary) > 20:
            return summary.strip()
    except Exception:
        pass
    
    # Fallback to template
    return generate_template_summary(stats, start_date, end_date)


def get_motivational_message(
    db: Session,
    stats: Dict[str, Any],
    session_id: int
) -> str:
    """
    Get an appropriate motivational message based on patient progress
    
    Context determination:
    - 'progress': Pain decreasing or good adherence
    - 'struggling': Pain increasing or low adherence
    - 'milestone': Completed a week of entries
    - 'general': Default messages
    """
    # Determine context
    context = determine_message_context(stats)
    
    # Try to get message from database
    messages = db.execute(
        select(motivational_messages)
        .where(motivational_messages.c.context == context)
        .where(motivational_messages.c.language == 'pt')
    ).mappings().all()
    
    if messages:
        # Return random message from context
        selected = random.choice(messages)
        return selected['message_text']
    
    # Fallback to default messages
    return get_default_motivational_message(context)


def determine_message_context(stats: Dict[str, Any]) -> str:
    """Determine the appropriate message context based on statistics"""
    total_entries = stats.get('total_entries', 0)
    avg_pain = stats.get('avg_pain_intensity')
    
    # Milestone: Completed 7 days
    if total_entries >= 7:
        return 'milestone'
    
    # Low adherence
    if total_entries <= 2:
        return 'struggling'
    
    # Check pain trends if available
    if avg_pain is not None:
        if avg_pain <= 4:
            return 'progress'
        elif avg_pain >= 7:
            return 'struggling'
    
    return 'general'


def get_default_motivational_message(context: str) -> str:
    """Get default motivational messages"""
    messages = {
        'progress': "Você está indo muito bem! Continue mantendo esse ritmo e registrando suas observações. Cada pequeno passo conta no manejo da dor.",
        'struggling': "Sabemos que algumas semanas são mais difíceis. Lembre-se de que você não está sozinho nessa jornada. Continue registrando - isso já é um grande passo.",
        'milestone': "Parabéns por completar uma semana de registros! Seu compromisso com o autocuidado é inspirador. Continue assim!",
        'general': "Obrigado por manter seu diário atualizado. Essas informações são valiosas para entender melhor sua dor e encontrar estratégias eficazes."
    }
    return messages.get(context, messages['general'])


def save_summary_to_db(
    db: Session,
    session_id: int,
    summary_data: Dict[str, Any]
) -> int:
    """
    Save a generated summary to the database
    
    Returns:
        ID of the created summary
    """
    result = db.execute(
        insert(diary_summaries).values(
            session_id=session_id,
            summary_type=summary_data['summary_type'],
            start_date=summary_data['start_date'],
            end_date=summary_data['end_date'],
            avg_pain_intensity=summary_data['avg_pain_intensity'],
            avg_sleep_quality=summary_data['avg_sleep_quality'],
            total_entries=summary_data['total_entries'],
            common_triggers=', '.join(summary_data['common_triggers']) if summary_data['common_triggers'] else None,
            summary_text=summary_data['summary_text'],
            motivational_message=summary_data['motivational_message']
        ).returning(diary_summaries.c.id)
    )
    
    return result.scalar_one()


def get_latest_summary(db: Session, session_id: int) -> Optional[Dict[str, Any]]:
    """Get the most recent summary for a session"""
    from sqlalchemy import desc
    
    result = db.execute(
        select(diary_summaries)
        .where(diary_summaries.c.session_id == session_id)
        .order_by(desc(diary_summaries.c.created_at))
        .limit(1)
    ).mappings().first()
    
    return dict(result) if result else None


# Predefined motivational messages for seeding
DEFAULT_MOTIVATIONAL_MESSAGES = [
    {
        'message_id': 'MOT_PROGRESS_01',
        'context': 'progress',
        'message_text': 'Você está indo muito bem! Continue mantendo esse ritmo e registrando suas observações. Cada pequeno passo conta no manejo da dor.',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_PROGRESS_02',
        'context': 'progress',
        'message_text': 'Ótimo progresso! Seus esforços estão valendo a pena. Continue dedicado às suas estratégias de manejo.',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_STRUGGLING_01',
        'context': 'struggling',
        'message_text': 'Sabemos que algumas semanas são mais difíceis. Lembre-se de que você não está sozinho nessa jornada. Continue registrando - isso já é um grande passo.',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_STRUGGLING_02',
        'context': 'struggling',
        'message_text': 'Percebemos que tem sido desafiador. Seja gentil consigo mesmo. Cada dia é uma nova oportunidade para cuidar de si.',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_MILESTONE_01',
        'context': 'milestone',
        'message_text': 'Parabéns por completar uma semana de registros! Seu compromisso com o autocuidado é inspirador. Continue assim!',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_MILESTONE_02',
        'context': 'milestone',
        'message_text': 'Uma semana completa! Isso demonstra seu compromisso com sua saúde. Você merece reconhecimento por esse esforço.',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_GENERAL_01',
        'context': 'general',
        'message_text': 'Obrigado por manter seu diário atualizado. Essas informações são valiosas para entender melhor sua dor e encontrar estratégias eficazes.',
        'language': 'pt'
    },
    {
        'message_id': 'MOT_GENERAL_02',
        'context': 'general',
        'message_text': 'Cada registro que você faz ajuda a construir um panorama mais completo do seu manejo da dor. Continue assim!',
        'language': 'pt'
    },
]


def seed_motivational_messages(db: Session):
    """Seed the database with default motivational messages"""
    for msg in DEFAULT_MOTIVATIONAL_MESSAGES:
        # Check if already exists
        existing = db.execute(
            select(motivational_messages)
            .where(motivational_messages.c.message_id == msg['message_id'])
        ).first()
        
        if not existing:
            db.execute(insert(motivational_messages).values(**msg))
    
    db.commit()

