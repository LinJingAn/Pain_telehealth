from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import uuid
from datetime import datetime

from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
    initialize_conversation_state
)
from app.schemas import (
    PainProfile,
    ConversationStateEnum,
    AssessmentStartRequest,
    AssessmentStartResponse,
    QuickReply
)


router = APIRouter(prefix="/assessment", tags=["pain-assessment"])


class StartAssessmentRequest(BaseModel):
    language: str = "pt"


class AssessmentMessageRequest(BaseModel):
    message: str
    conversation_state: Optional[Dict[str, Any]] = None


class AssessmentResponse(BaseModel):
    message: str
    conversation_state: Dict[str, Any]
    requires_input: bool
    assessment_complete: bool = False
    profile: Optional[Dict[str, Any]] = None
    alert_type: Optional[str] = None


class TriageRequest(BaseModel):
    user_input: str
    language: str = "pt"


class TriageResponse(BaseModel):
    dt_scores: Dict[str, float]
    iasp_scores: Dict[str, float]
    top_category: str
    top_mechanism: str
    red_flags: List[str]


class ProfileExportRequest(BaseModel):
    profile: Dict[str, Any]
    format: str = "text"  # "text", "html", or "json"


@router.post("/start", response_model=AssessmentStartResponse)
def start_assessment(request: AssessmentStartRequest):
    try:
        # Initialize new conversation state
        state = initialize_conversation_state()
        orchestrator = ConversationOrchestrator(request.language)
        
        # Get initial greeting and transition to first sequence
        result = orchestrator.process_message("", state)
        
        # Convert quick replies to proper format
        quick_replies = [
            QuickReply(id=qr.get("id", str(i)), text=qr.get("text", ""))
            for i, qr in enumerate(result.get("quick_replies", []))
        ]
        
        session_id = request.session_id or str(uuid.uuid4())
        
        return AssessmentStartResponse(
            session_id=session_id,
            initial_message=result["response"],
            quick_replies=quick_replies,
            current_state=ConversationStateEnum(result["state"])
        )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error starting assessment: {str(e)}"
        )


@router.post("/message", response_model=AssessmentResponse)
def process_assessment_message(request: AssessmentMessageRequest):
    try:
        # Use the conversation orchestrator
        orchestrator = ConversationOrchestrator("pt")  # Default to PT
        
        result = orchestrator.process_message(
            request.message,
            request.conversation_state or {}
        )
        
        # Determine if input is still required
        requires_input = result["state"] not in [
            ConversationStateEnum.COMPLETED,
            ConversationStateEnum.REPORT_READY
        ]
        
        return AssessmentResponse(
            message=result["response"],
            conversation_state=result,
            requires_input=requires_input,
            assessment_complete=result.get("assessment_complete", False),
            profile=result.get("pain_profile"),
            alert_type="safety" if result.get("safety_alert") else None
        )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing message: {str(e)}"
        )


@router.post("/triage", response_model=TriageResponse)
def quick_triage(request: TriageRequest):
    """Quick triage endpoint - simplified for new architecture"""
    try:
        # Use orchestrator to check for red flags
        orchestrator = ConversationOrchestrator(request.language)
        safety_check = orchestrator.state_machine.check_safety_triggers(request.user_input)
        
        red_flags = []
        if safety_check:
            red_flags.append(safety_check.get("trigger", "safety_concern"))
        
        # For now, return simplified triage response
        return TriageResponse(
            dt_scores={},
            iasp_scores={},
            top_category="pain_assessment",
            top_mechanism="undetermined",
            red_flags=red_flags
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in triage: {str(e)}")


@router.post("/profile/export")
def export_profile(request: ProfileExportRequest):
    """Export pain profile in different formats"""
    try:
        from app.services.pain_profile_generator import get_profile_generator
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
            raise HTTPException(
                status_code=400, detail=f"Invalid format: {export_format}"
            )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error exporting profile: {str(e)}"
        )


# Legacy endpoints - simplified or deprecated

@router.get("/profile/{session_id}")
def get_pain_profile(session_id: str):
    """Get generated pain profile for a session"""
    try:
        # This would normally retrieve from database
        # For now, return a placeholder
        return {
            "session_id": session_id,
            "profile_available": False,
            "message": "Complete assessment to generate profile"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error getting profile: {str(e)}"
        )


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Pain Assessment System",
        "components": {
            "decision_tree": "operational",
            "iasp_engine": "operational",
            "profile_generator": "operational",
            "treatment_recommender": "operational",
        },
    }
