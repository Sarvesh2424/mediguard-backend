from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class KnowledgeLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate" 
    ADVANCED = "advanced"

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class PatientProfile(BaseModel):
    age: int = Field(..., ge=0, le=150)
    weight: Optional[float] = Field(None, ge=0)
    gender: Optional[str] = None
    medical_conditions: List[str] = []
    allergies: List[str] = []
    knowledge_level: KnowledgeLevel = KnowledgeLevel.BEGINNER

class Medication(BaseModel):
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None

class DrugInteraction(BaseModel):
    drug1: str
    drug2: str
    risk_level: RiskLevel
    description: str
    recommendations: List[str] = []

class AlternativeMedication(BaseModel):
    original_drug: str
    alternative_name: str
    price_difference: Optional[float] = None
    safety_improvement: str
    availability: str = "Available"

class AgentResponse(BaseModel):
    agent_name: str
    analysis: Dict[str, Any]
    recommendations: List[str]
    warnings: List[str] = []
    confidence_score: float = Field(..., ge=0.0, le=1.0)

class PrescriptionAnalysisRequest(BaseModel):
    medications: List[Medication]
    patient_profile: PatientProfile
    language: str = "en"
    input_type: str = "text"

class PrescriptionAnalysisResponse(BaseModel):
    pharmacist_response: AgentResponse
    medical_expert_response: AgentResponse
    patient_advisor_response: AgentResponse
    interactions: List[DrugInteraction]
    alternatives: List[AlternativeMedication]
    overall_risk_score: float
    summary: str

class VoiceInput(BaseModel):
    audio_data: str
    language: str = "en"

class ReminderRequest(BaseModel):
    patient_id: str
    medications: List[Medication]
    preferences: Dict[str, Any] = {}
