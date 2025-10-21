"""
API Routes for Digital Diary
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date
from sqlalchemy import select
from app.core.database import SessionLocal, chat_sessions
from app.diary.manager import (
    create_diary_entry,
    get_diary_entries,
    get_entry_by_date,
    get_last_seven_days_entries,
    has_entries_for_period,
    update_diary_entry
)
from app.diary.summary import (
    generate_seven_day_summary,
    save_summary_to_db,
    get_latest_summary
)

router = APIRouter(prefix='/diary', tags=['diary'])


class DiaryEntryCreate(BaseModel):
    session_id: int
    entry_date: date
    pain_intensity: Optional[int] = Field(None, ge=0, le=10, description="Pain intensity 0-10")
    triggers: Optional[str] = None
    activities: Optional[str] = None
    mood: Optional[str] = None
    notes: Optional[str] = None
    sleep_quality: Optional[int] = Field(None, ge=0, le=10, description="Sleep quality 0-10")
    medication_taken: bool = False


class DiaryEntryUpdate(BaseModel):
    pain_intensity: Optional[int] = Field(None, ge=0, le=10)
    triggers: Optional[str] = None
    activities: Optional[str] = None
    mood: Optional[str] = None
    notes: Optional[str] = None
    sleep_quality: Optional[int] = Field(None, ge=0, le=10)
    medication_taken: Optional[bool] = None


@router.post('/entry')
def create_entry(body: DiaryEntryCreate):
    """Create a new diary entry"""
    with SessionLocal.begin() as db:
        # Verify session exists
        session_exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == body.session_id)
        ).scalar()
        
        if not session_exists:
            raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        # Check if entry for this date already exists
        existing = get_entry_by_date(db, body.session_id, body.entry_date)
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Já existe uma entrada para a data {body.entry_date}"
            )
        
        try:
            entry_id = create_diary_entry(
                db=db,
                session_id=body.session_id,
                entry_date=body.entry_date,
                pain_intensity=body.pain_intensity,
                triggers=body.triggers,
                activities=body.activities,
                mood=body.mood,
                notes=body.notes,
                sleep_quality=body.sleep_quality,
                medication_taken=body.medication_taken
            )
            
            return {
                'status': 'success',
                'entry_id': entry_id,
                'message': 'Entrada do diário criada com sucesso'
            }
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))


@router.get('/entries/{session_id}')
def get_entries(session_id: int, days: Optional[int] = 30):
    """Get diary entries for a session"""
    with SessionLocal() as db:
        # Verify session exists
        session_exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == session_id)
        ).scalar()
        
        if not session_exists:
            raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        if days == 7:
            entries = get_last_seven_days_entries(db, session_id)
        else:
            from datetime import timedelta
            start_date = date.today() - timedelta(days=days-1)
            entries = get_diary_entries(db, session_id, start_date=start_date)
        
        return {
            'status': 'success',
            'session_id': session_id,
            'total_entries': len(entries),
            'entries': entries
        }


@router.get('/entry/{session_id}/{entry_date}')
def get_entry(session_id: int, entry_date: date):
    """Get a specific diary entry by date"""
    with SessionLocal() as db:
        entry = get_entry_by_date(db, session_id, entry_date)
        
        if not entry:
            raise HTTPException(
                status_code=404,
                detail=f"Entrada não encontrada para a data {entry_date}"
            )
        
        return {
            'status': 'success',
            'entry': entry
        }


@router.put('/entry/{entry_id}')
def update_entry(entry_id: int, body: DiaryEntryUpdate):
    """Update an existing diary entry"""
    with SessionLocal.begin() as db:
        # Build update dict from non-None fields
        update_data = {}
        if body.pain_intensity is not None:
            update_data['pain_intensity'] = body.pain_intensity
        if body.triggers is not None:
            update_data['triggers'] = body.triggers
        if body.activities is not None:
            update_data['activities'] = body.activities
        if body.mood is not None:
            update_data['mood'] = body.mood
        if body.notes is not None:
            update_data['notes'] = body.notes
        if body.sleep_quality is not None:
            update_data['sleep_quality'] = body.sleep_quality
        if body.medication_taken is not None:
            update_data['medication_taken'] = body.medication_taken
        
        if not update_data:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")
        
        success = update_diary_entry(db, entry_id, **update_data)
        
        if not success:
            raise HTTPException(status_code=404, detail="Entrada não encontrada")
        
        return {
            'status': 'success',
            'message': 'Entrada atualizada com sucesso'
        }


@router.get('/summary/{session_id}')
def get_summary(session_id: int, days: int = 7, generate_new: bool = False):
    """
    Get or generate a diary summary
    
    Args:
        session_id: Session ID
        days: Number of days to summarize (default 7)
        generate_new: Force generation of new summary
    """
    with SessionLocal.begin() as db:
        # Verify session exists
        session_exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == session_id)
        ).scalar()
        
        if not session_exists:
            raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        # Check if there are entries
        if not has_entries_for_period(db, session_id, days):
            return {
                'status': 'no_entries',
                'message': f'Nenhuma entrada encontrada nos últimos {days} dias',
                'summary': None
            }
        
        # Get existing summary if not generating new
        if not generate_new and days == 7:
            existing = get_latest_summary(db, session_id)
            if existing:
                return {
                    'status': 'success',
                    'summary': existing,
                    'cached': True
                }
        
        # Generate new summary
        summary = generate_seven_day_summary(db, session_id, use_llm=True)
        
        # Save to database if 7-day summary
        if days == 7:
            summary_id = save_summary_to_db(db, session_id, summary)
            summary['id'] = summary_id
        
        return {
            'status': 'success',
            'summary': summary,
            'cached': False
        }


@router.get('/check/{session_id}')
def check_entries(session_id: int, days: int = 7):
    """Check if session has diary entries"""
    with SessionLocal() as db:
        has_entries = has_entries_for_period(db, session_id, days)
        
        return {
            'session_id': session_id,
            'has_entries': has_entries,
            'period_days': days
        }

