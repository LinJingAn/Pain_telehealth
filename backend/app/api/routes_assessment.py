"""
Pain Telehealth - Pain Assessment Routes
New endpoints for D-01 to D-08 + IASP complete assessment system
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any, List

from app.core.database import get_db
from app.services.complete_pain_assessment import get_complete_assessment
from app.services.decision_tree import get_decision_tree_engine
from app.services.iasp_scoring_engine import get_iasp_engine
from app.services.pain_profile_generator import get_profile_generator
from app.services.treatment_recommender import get_treatment_recommender


router = APIRouter(prefix="/assessment", tags=["pain-assessment"])


# ============================================================================
# Request/Response Models
# ============================================================================

class StartAssessmentRequest(BaseModel):
    """Request to start new assessment"""
    language: str = "pt"


class AssessmentMessageRequest(BaseModel):
    """User message in assessment conversation"""
    message: str
    conversation_state: Optional[Dict[str, Any]] = None


class AssessmentResponse(BaseModel):
    """Response from assessment system"""
    message: str
    conversation_state: Dict[str, Any]
    requires_input: bool
    assessment_complete: bool = False
    profile: Optional[Dict[str, Any]] = None
    alert_type: Optional[str] = None


class TriageRequest(BaseModel):
    """Request for quick triage"""
    user_input: str
    language: str = "pt"


class TriageResponse(BaseModel):
    """Quick triage response"""
    dt_scores: Dict[str, float]
    iasp_scores: Dict[str, float]
    top_category: str
    top_mechanism: str
    red_flags: List[str]


class ProfileExportRequest(BaseModel):
    """Request to export profile"""
    profile: Dict[str, Any]
    format: str = "text"  # "text", "html", or "json"


# ============================================================================
# Complete Assessment Flow
# ============================================================================

@router.post("/start", response_model=AssessmentResponse)
def start_assessment(request: StartAssessmentRequest):
    """
    Start a new complete pain assessment.
    
    Returns initial greeting and starts conversation flow.
    """
    try:
        assessment = get_complete_assessment()
        result = assessment.start_new_assessment(language=request.language)
        
        return AssessmentResponse(
            message=result['message'],
            conversation_state=result['state'],
            requires_input=result['requires_input'],
            assessment_complete=False
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting assessment: {str(e)}")


@router.post("/message", response_model=AssessmentResponse)
def process_assessment_message(request: AssessmentMessageRequest):
    """
    Process user message in assessment conversation.
    
    Handles:
    - Initial triage
    - Red flag detection
    - IASP questions
    - Decision Tree questions
    - Profile generation
    """
    try:
        assessment = get_complete_assessment()
        
        result = assessment.process_user_message(
            request.message,
            request.conversation_state
        )
        
        return AssessmentResponse(
            message=result['message'],
            conversation_state=result['state'],
            requires_input=result.get('requires_input', True),
            assessment_complete=result.get('assessment_complete', False),
            profile=result.get('profile'),
            alert_type=result.get('alert_type')
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


# ============================================================================
# Quick Triage (Standalone)
# ============================================================================

@router.post("/triage", response_model=TriageResponse)
def quick_triage(request: TriageRequest):
    """
    Quick triage without full conversation.
    
    Returns immediate scoring from both D-01 to D-08 and IASP engines.
    Useful for quick assessment or testing.
    """
    try:
        dt_engine = get_decision_tree_engine()
        iasp_engine = get_iasp_engine()
        
        # Score with Decision Tree
        dt_scores = dt_engine.score_initial_triage(request.user_input)
        top_categories = dt_engine.get_top_categories(1)
        top_category = top_categories[0][0] if top_categories else "Unknown"
        
        # Check red flags
        red_flags_detected = dt_engine.check_red_flags(request.user_input)
        red_flag_list = [f['flag'] for f in red_flags_detected]
        
        # Get IASP scores (would need to ask questions in real flow)
        iasp_scores = iasp_engine.get_current_scores()
        dominant_mech, _ = iasp_engine.get_dominant_mechanism()
        
        return TriageResponse(
            dt_scores=dt_scores,
            iasp_scores=iasp_scores,
            top_category=top_category,
            top_mechanism=dominant_mech,
            red_flags=red_flag_list
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in triage: {str(e)}")


# ============================================================================
# Profile Operations
# ============================================================================

@router.post("/profile/export")
def export_profile(request: ProfileExportRequest):
    """
    Export pain profile in different formats.
    
    Formats:
    - text: Plain text format
    - html: HTML format for web display
    - json: JSON format for storage/processing
    """
    try:
        profile_gen = get_profile_generator()
        profile = request.profile
        export_format = request.format.lower()
        
        if export_format == "text":
            output = profile_gen.format_as_text(profile)
            return {"format": "text", "content": output}
        
        elif export_format == "html":
            output = profile_gen.format_as_html(profile)
            return {"format": "html", "content": output}
        
        elif export_format == "json":
            return {"format": "json", "content": profile}
        
        else:
            raise HTTPException(status_code=400, detail=f"Invalid format: {export_format}")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting profile: {str(e)}")


# ============================================================================
# Decision Tree Operations (Standalone)
# ============================================================================

@router.post("/dt/score")
def score_decision_tree(request: TriageRequest):
    """
    Score user input against D-01 to D-08 categories.
    """
    try:
        dt_engine = get_decision_tree_engine()
        scores = dt_engine.score_initial_triage(request.user_input)
        top_categories = dt_engine.get_top_categories(3)
        
        return {
            "scores": scores,
            "top_categories": [
                {"id": cat_id, "score": score}
                for cat_id, score in top_categories
            ]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error scoring: {str(e)}")


@router.get("/dt/questions/{category_id}")
def get_dt_questions(category_id: str):
    """
    Get questions for a specific D-xx category.
    """
    try:
        dt_engine = get_decision_tree_engine()
        category = dt_engine.get_category_by_id(category_id)
        
        if not category:
            raise HTTPException(status_code=404, detail=f"Category {category_id} not found")
        
        return {
            "category_id": category_id,
            "name": category.get('name_pt', ''),
            "questions": category.get('questions', [])
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting questions: {str(e)}")


# ============================================================================
# IASP Operations (Standalone)
# ============================================================================

@router.get("/iasp/questions/layer1")
def get_iasp_layer1_questions(language: str = "pt"):
    """
    Get Layer 1 hook questions for IASP assessment.
    """
    try:
        iasp_engine = get_iasp_engine()
        questions = iasp_engine.get_layer1_hook_questions(language)
        
        return {
            "layer": 1,
            "questions": questions
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting questions: {str(e)}")


@router.post("/iasp/answer")
def process_iasp_answer(
    question_id: str,
    answer: Any,
    question_data: Optional[Dict] = None
):
    """
    Process an IASP question answer and get updated scores.
    """
    try:
        iasp_engine = get_iasp_engine()
        result = iasp_engine.process_answer(question_id, answer, question_data)
        scores = iasp_engine.get_current_scores()
        
        return {
            "result": result,
            "scores": scores,
            "is_mixed": iasp_engine.is_mixed_pain()
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing answer: {str(e)}")


@router.get("/iasp/assessment")
def get_iasp_assessment(language: str = "pt"):
    """
    Get current IASP assessment based on accumulated answers.
    """
    try:
        iasp_engine = get_iasp_engine()
        assessment = iasp_engine.generate_iasp_assessment(language)
        
        return assessment
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating assessment: {str(e)}")


# ============================================================================
# Treatment Recommendations
# ============================================================================

@router.post("/treatment/recommend")
def get_treatment_recommendations(
    dt_assessment: Dict[str, Any],
    iasp_assessment: Dict[str, Any],
    language: str = "pt"
):
    """
    Get treatment recommendations based on assessments.
    """
    try:
        recommender = get_treatment_recommender()
        recommendations = recommender.get_recommendations(
            dt_assessment,
            iasp_assessment,
            language
        )
        
        return recommendations
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting recommendations: {str(e)}")


@router.get("/treatment/cards/{card_id}")
def get_treatment_card(card_id: str, language: str = "pt"):
    """
    Get details about a specific treatment card.
    """
    try:
        recommender = get_treatment_recommender()
        card = recommender.get_treatment_card_details(card_id, language)
        
        if not card:
            raise HTTPException(status_code=404, detail=f"Treatment card {card_id} not found")
        
        return card
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting card: {str(e)}")


# ============================================================================
# Health Check
# ============================================================================

@router.get("/health")
def health_check():
    """Health check for assessment system"""
    return {
        "status": "healthy",
        "service": "Pain Assessment System",
        "components": {
            "decision_tree": "operational",
            "iasp_engine": "operational",
            "profile_generator": "operational",
            "treatment_recommender": "operational"
        }
    }

