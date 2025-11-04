"""
Data Models and Schemas for Pain Telehealth Conversation System
Based on implementation document specifications
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum


# Enums
class ConversationStateEnum(str, Enum):
    """Conversation states as per implementation document"""
    GREETING = "greeting"
    SEQ1_CAUSE_SPREAD = "seq1_cause_spread"
    SEQ2_HYPERSENSITIVITY = "seq2_hypersensitivity"
    SEQ3_MODULATION = "seq3_modulation"
    REPORT_READY = "report_ready"
    EDUCATION_CONSENT = "education_consent"
    EDUCATION = "education"
    SAFETY_INTERRUPT = "safety_interrupt"
    COMPLETED = "completed"


class MessageRole(str, Enum):
    """Message roles"""
    USER = "user"
    BOT = "bot"


class SafetyEventType(str, Enum):
    """Safety event types"""
    RED_FLAG = "red_flag"
    DISTRESS = "distress"


class UrgencyLevel(str, Enum):
    """Urgency levels for safety events"""
    HIGH = "high"
    MEDIUM = "medium"


class DurationCategory(str, Enum):
    """Pain duration categories"""
    LT_1W = "lt_1w"  # Less than 1 week
    W_1_4 = "1_4w"    # 1-4 weeks
    M_1_3 = "1_3m"    # 1-3 months
    GT_3M = "gt_3m"   # Greater than 3 months
    EPISODIC = "episodic"
    UNKNOWN = "unknown"


class Frequency(str, Enum):
    """Pain frequency"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    VARIABLE = "variable"
    UNKNOWN = "unknown"


class PainDriverType(str, Enum):
    """Pain driver hypothesis types"""
    NOCICEPTIVE = "nociceptive"
    NEUROPATHIC = "neuropathic"
    NOCIPLASTIC = "nociplastic"
    MIXED = "mixed"
    UNDETERMINED = "undetermined"


# Quick Reply Models
class QuickReply(BaseModel):
    """Quick reply option"""
    id: str = Field(..., description="Unique identifier for the quick reply")
    text: str = Field(..., description="Display text for the quick reply")


# Pain Profile Schema (as per document line 504-523)
class ModulationData(BaseModel):
    """Modulation factors for pain"""
    stress_related: bool = Field(False, description="Whether stress affects pain")
    sleep_related: bool = Field(False, description="Whether sleep affects pain")


class PainProfile(BaseModel):
    """Complete pain profile schema"""
    location: str = Field(..., description="Primary pain location")
    spread_pattern: str = Field(..., description="How pain spreads")
    quality_descriptors: List[str] = Field(default_factory=list, description="Pain quality descriptors")
    hypersensitivity: bool = Field(False, description="Presence of hypersensitivity")
    modulation: ModulationData = Field(default_factory=ModulationData)
    relief_factors: List[str] = Field(default_factory=list, description="Factors that provide relief")
    pain_driver_hypothesis: PainDriverType = Field(..., description="Hypothesized pain mechanism")
    duration_category: DurationCategory = Field(..., description="Duration of pain")
    frequency: Optional[Frequency] = Field(None, description="Frequency of pain episodes")
    first_noticed_date: Optional[datetime] = Field(None, description="When pain first noticed")
    timestamp: datetime = Field(default_factory=datetime.now, description="Profile generation timestamp")


# Message Logging Schema (as per document line 525-541)
class Message(BaseModel):
    """Message logging schema"""
    conversation_id: str = Field(..., description="UUID for conversation")
    role: MessageRole = Field(..., description="Message sender role")
    text: str = Field(..., description="Message content")
    quick_replies: List[str] = Field(default_factory=list, description="Quick reply options shown")
    safety_flag: bool = Field(False, description="Whether safety concern detected")
    triage_category: Optional[str] = Field(None, description="Triage category if applicable")
    sequence_state: ConversationStateEnum = Field(..., description="Current conversation state")
    collected_fields: Dict[str, Any] = Field(default_factory=dict, description="Data collected in this turn")
    timestamp: datetime = Field(default_factory=datetime.now, description="Message timestamp")


# Safety Event Schema (as per document line 543-553)
class SafetyEvent(BaseModel):
    """Safety event schema"""
    type: SafetyEventType = Field(..., description="Type of safety event")
    description: str = Field(..., description="Description of the event")
    trigger_phrase: str = Field(..., description="Phrase that triggered the event")
    urgency: UrgencyLevel = Field(..., description="Urgency level")
    handled: bool = Field(False, description="Whether event was handled")


# Complete Conversation State
class ConversationData(BaseModel):
    """Complete conversation state data"""
    session_id: str = Field(..., description="Session identifier")
    language: str = Field("pt", description="Conversation language")
    current_state: ConversationStateEnum = Field(ConversationStateEnum.GREETING)
    pain_profile: Optional[PainProfile] = None
    messages: List[Message] = Field(default_factory=list)
    safety_events: List[SafetyEvent] = Field(default_factory=list)
    diagnostic_sequences: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    timestamp_start: datetime = Field(default_factory=datetime.now)
    timestamp_end: Optional[datetime] = None
    assessment_complete: bool = Field(False)


# Request/Response Models for API
class ChatRequest(BaseModel):
    """Chat API request"""
    session_id: str
    message: str
    language: str = Field("pt", description="Language code (pt/en)")


class ChatResponse(BaseModel):
    """Chat API response"""
    session_id: str
    bot_message: str
    quick_replies: List[QuickReply] = Field(default_factory=list)
    current_state: ConversationStateEnum
    safety_alert: Optional[SafetyEvent] = None
    pain_profile: Optional[PainProfile] = None
    assessment_complete: bool = Field(False)


class AssessmentStartRequest(BaseModel):
    """Start assessment request"""
    language: str = Field("pt", description="Language code (pt/en)")
    session_id: Optional[str] = None


class AssessmentStartResponse(BaseModel):
    """Start assessment response"""
    session_id: str
    initial_message: str
    quick_replies: List[QuickReply]
    current_state: ConversationStateEnum


# Export all models
__all__ = [
    "ConversationStateEnum",
    "MessageRole", 
    "SafetyEventType",
    "UrgencyLevel",
    "DurationCategory",
    "Frequency",
    "PainDriverType",
    "QuickReply",
    "ModulationData",
    "PainProfile",
    "Message",
    "SafetyEvent",
    "ConversationData",
    "ChatRequest",
    "ChatResponse",
    "AssessmentStartRequest",
    "AssessmentStartResponse"
]
