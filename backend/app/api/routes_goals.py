"""
API Routes for SMART Goals
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy import select
from app.core.database import SessionLocal, chat_sessions, smart_goals
from app.goals.smart_composer import (
    compose_smart_goal_from_treatment,
    create_smart_goal_for_session,
    update_goal_status,
    generate_personalized_smart_goal
)

router = APIRouter(prefix='/goals', tags=['goals'])


class SmartGoalCreate(BaseModel):
    session_id: int
    treatment_id: str
    narrative_id: Optional[str] = None
    patient_context: Optional[str] = ""
    use_personalization: bool = False


class SmartGoalUpdate(BaseModel):
    status: str  # 'active', 'completed', 'abandoned'


class SmartGoalGenerate(BaseModel):
    treatment_id: str
    patient_name: str = "Paciente"
    pain_context: str = ""


@router.post('/create')
def create_goal(body: SmartGoalCreate):
    """Create a new SMART goal for a session"""
    with SessionLocal.begin() as db:
        # Verify session exists
        session_exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == body.session_id)
        ).scalar()
        
        if not session_exists:
            raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        try:
            goal_id = create_smart_goal_for_session(
                db=db,
                session_id=body.session_id,
                treatment_id=body.treatment_id,
                narrative_id=body.narrative_id,
                patient_context=body.patient_context
            )
            
            # Get the created goal
            goal = db.execute(
                select(smart_goals).where(smart_goals.c.id == goal_id)
            ).mappings().first()
            
            return {
                'status': 'success',
                'goal_id': goal_id,
                'goal': dict(goal),
                'message': 'Meta SMART criada com sucesso'
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erro ao criar meta: {str(e)}")


@router.get('/session/{session_id}')
def get_session_goals(session_id: int, status: Optional[str] = None):
    """Get all SMART goals for a session"""
    with SessionLocal() as db:
        # Verify session exists
        session_exists = db.execute(
            select(chat_sessions.c.id).where(chat_sessions.c.id == session_id)
        ).scalar()
        
        if not session_exists:
            raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        # Build query
        query = select(smart_goals).where(smart_goals.c.session_id == session_id)
        
        if status:
            query = query.where(smart_goals.c.status == status)
        
        query = query.order_by(smart_goals.c.created_at.desc())
        
        goals = db.execute(query).mappings().all()
        
        return {
            'status': 'success',
            'session_id': session_id,
            'total_goals': len(goals),
            'goals': [dict(g) for g in goals]
        }


@router.get('/goal/{goal_id}')
def get_goal(goal_id: int):
    """Get a specific SMART goal"""
    with SessionLocal() as db:
        goal = db.execute(
            select(smart_goals).where(smart_goals.c.id == goal_id)
        ).mappings().first()
        
        if not goal:
            raise HTTPException(status_code=404, detail="Meta não encontrada")
        
        return {
            'status': 'success',
            'goal': dict(goal)
        }


@router.put('/goal/{goal_id}')
def update_goal(goal_id: int, body: SmartGoalUpdate):
    """Update a SMART goal's status"""
    valid_statuses = ['active', 'completed', 'abandoned']
    if body.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Status inválido. Deve ser um de: {', '.join(valid_statuses)}"
        )
    
    with SessionLocal.begin() as db:
        # Check if goal exists
        goal = db.execute(
            select(smart_goals).where(smart_goals.c.id == goal_id)
        ).first()
        
        if not goal:
            raise HTTPException(status_code=404, detail="Meta não encontrada")
        
        update_goal_status(db, goal_id, body.status)
        
        return {
            'status': 'success',
            'message': f'Status da meta atualizado para {body.status}'
        }


@router.post('/generate')
def generate_goal(body: SmartGoalGenerate):
    """Generate a personalized SMART goal using LLM"""
    try:
        goal_text = generate_personalized_smart_goal(
            treatment_id=body.treatment_id,
            patient_name=body.patient_name,
            pain_context=body.pain_context,
            use_llm=True
        )
        
        return {
            'status': 'success',
            'treatment_id': body.treatment_id,
            'goal_text': goal_text
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar meta: {str(e)}")


@router.post('/compose')
def compose_goal(treatment_id: str, patient_context: str = ""):
    """Compose a SMART goal from a treatment card without saving"""
    with SessionLocal() as db:
        try:
            goal_data = compose_smart_goal_from_treatment(
                treatment_id=treatment_id,
                patient_context=patient_context,
                db=db
            )
            
            return {
                'status': 'success',
                'goal': goal_data
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erro ao compor meta: {str(e)}")


@router.get('/statistics/{session_id}')
def get_goal_statistics(session_id: int):
    """Get statistics about SMART goals for a session"""
    with SessionLocal() as db:
        # Get all goals
        all_goals = db.execute(
            select(smart_goals).where(smart_goals.c.session_id == session_id)
        ).mappings().all()
        
        if not all_goals:
            return {
                'status': 'success',
                'session_id': session_id,
                'statistics': {
                    'total': 0,
                    'active': 0,
                    'completed': 0,
                    'abandoned': 0,
                    'completion_rate': 0.0
                }
            }
        
        # Calculate statistics
        total = len(all_goals)
        active = sum(1 for g in all_goals if g['status'] == 'active')
        completed = sum(1 for g in all_goals if g['status'] == 'completed')
        abandoned = sum(1 for g in all_goals if g['status'] == 'abandoned')
        
        completion_rate = (completed / total * 100) if total > 0 else 0.0
        
        return {
            'status': 'success',
            'session_id': session_id,
            'statistics': {
                'total': total,
                'active': active,
                'completed': completed,
                'abandoned': abandoned,
                'completion_rate': round(completion_rate, 1)
            }
        }

