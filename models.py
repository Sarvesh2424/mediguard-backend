from pydantic import BaseModel
from typing import List, Optional

class PatientProfile(BaseModel):
    age: int
    weight: Optional[float] = None
    pregnancy_status: Optional[bool] = False
    medical_knowledge_level: Optional[str] = "beginner"

class DrugEntry(BaseModel):
    name: str
    dosage_mg: Optional[float] = None
    frequency: Optional[str] = None

class PrescriptionText(BaseModel):
    text: str
    language: str = "English"

class Location(BaseModel):
    latitude: float
    longitude: float
    
class InteractionCheckRequest(BaseModel):
    drugs: List[DrugEntry]
    patient: PatientProfile

class InteractionResult(BaseModel):
    drug1: str
    drug2: str
    severity: str
    description: str
    recommendation: str
    symptoms: List[str]