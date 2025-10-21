"""
Digital Diary Manager Module
Handles daily pain diary entries and retrieval
"""
from typing import Dict, Any, List, Optional
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, insert, func, desc
from app.core.database import diary_entries, diary_summaries


def create_diary_entry(
    db: Session,
    session_id: int,
    entry_date: date,
    pain_intensity: Optional[int] = None,
    triggers: Optional[str] = None,
    activities: Optional[str] = None,
    mood: Optional[str] = None,
    notes: Optional[str] = None,
    sleep_quality: Optional[int] = None,
    medication_taken: bool = False
) -> int:
    """
    Create a new diary entry
    
    Returns:
        ID of the created diary entry
    """
    # Validate pain intensity
    if pain_intensity is not None and (pain_intensity < 0 or pain_intensity > 10):
        raise ValueError("Pain intensity must be between 0 and 10")
    
    # Validate sleep quality
    if sleep_quality is not None and (sleep_quality < 0 or sleep_quality > 10):
        raise ValueError("Sleep quality must be between 0 and 10")
    
    result = db.execute(
        insert(diary_entries).values(
            session_id=session_id,
            entry_date=entry_date,
            pain_intensity=pain_intensity,
            triggers=triggers,
            activities=activities,
            mood=mood,
            notes=notes,
            sleep_quality=sleep_quality,
            medication_taken=medication_taken
        ).returning(diary_entries.c.id)
    )
    
    return result.scalar_one()


def get_diary_entries(
    db: Session,
    session_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """
    Get diary entries for a session
    
    Args:
        db: Database session
        session_id: Session ID
        start_date: Optional start date filter
        end_date: Optional end date filter
        limit: Maximum number of entries to return
    
    Returns:
        List of diary entry dictionaries
    """
    query = select(diary_entries).where(
        diary_entries.c.session_id == session_id
    )
    
    if start_date:
        query = query.where(diary_entries.c.entry_date >= start_date)
    
    if end_date:
        query = query.where(diary_entries.c.entry_date <= end_date)
    
    query = query.order_by(desc(diary_entries.c.entry_date)).limit(limit)
    
    result = db.execute(query).mappings().all()
    return [dict(row) for row in result]


def get_entry_by_date(
    db: Session,
    session_id: int,
    entry_date: date
) -> Optional[Dict[str, Any]]:
    """Get a specific diary entry by date"""
    result = db.execute(
        select(diary_entries)
        .where(diary_entries.c.session_id == session_id)
        .where(diary_entries.c.entry_date == entry_date)
    ).mappings().first()
    
    return dict(result) if result else None


def calculate_statistics(
    db: Session,
    session_id: int,
    start_date: date,
    end_date: date
) -> Dict[str, Any]:
    """
    Calculate statistics for diary entries within a date range
    
    Returns:
        Dictionary with average values and counts
    """
    # Get all entries in range
    entries = get_diary_entries(db, session_id, start_date, end_date, limit=1000)
    
    if not entries:
        return {
            'total_entries': 0,
            'avg_pain_intensity': None,
            'avg_sleep_quality': None,
            'medication_days': 0,
            'common_triggers': [],
            'common_moods': []
        }
    
    # Calculate averages
    pain_values = [e['pain_intensity'] for e in entries if e.get('pain_intensity') is not None]
    sleep_values = [e['sleep_quality'] for e in entries if e.get('sleep_quality') is not None]
    medication_days = sum(1 for e in entries if e.get('medication_taken'))
    
    # Extract common triggers
    all_triggers = []
    for e in entries:
        if e.get('triggers'):
            all_triggers.extend([t.strip() for t in e['triggers'].split(',') if t.strip()])
    
    # Count trigger frequencies
    trigger_counts = {}
    for trigger in all_triggers:
        trigger_counts[trigger] = trigger_counts.get(trigger, 0) + 1
    
    common_triggers = sorted(trigger_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # Extract common moods
    moods = [e['mood'] for e in entries if e.get('mood')]
    mood_counts = {}
    for mood in moods:
        mood_counts[mood] = mood_counts.get(mood, 0) + 1
    
    common_moods = sorted(mood_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    
    return {
        'total_entries': len(entries),
        'avg_pain_intensity': round(sum(pain_values) / len(pain_values), 1) if pain_values else None,
        'avg_sleep_quality': round(sum(sleep_values) / len(sleep_values), 1) if sleep_values else None,
        'medication_days': medication_days,
        'common_triggers': [t[0] for t in common_triggers],
        'common_moods': [m[0] for m in common_moods],
        'entries_by_date': {str(e['entry_date']): e for e in entries}
    }


def get_last_seven_days_entries(db: Session, session_id: int) -> List[Dict[str, Any]]:
    """Get diary entries for the last 7 days"""
    end_date = date.today()
    start_date = end_date - timedelta(days=6)  # 6 days ago + today = 7 days
    
    return get_diary_entries(db, session_id, start_date, end_date, limit=7)


def has_entries_for_period(
    db: Session,
    session_id: int,
    days: int = 7
) -> bool:
    """Check if session has any diary entries in the last N days"""
    start_date = date.today() - timedelta(days=days-1)
    entries = get_diary_entries(db, session_id, start_date, date.today(), limit=1)
    return len(entries) > 0


def update_diary_entry(
    db: Session,
    entry_id: int,
    **kwargs
) -> bool:
    """
    Update an existing diary entry
    
    Args:
        db: Database session
        entry_id: Entry ID to update
        **kwargs: Fields to update
    
    Returns:
        True if updated successfully
    """
    from sqlalchemy import update
    
    # Filter out None values
    updates = {k: v for k, v in kwargs.items() if v is not None}
    
    if not updates:
        return False
    
    result = db.execute(
        update(diary_entries)
        .where(diary_entries.c.id == entry_id)
        .values(**updates)
    )
    
    return result.rowcount > 0

