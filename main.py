from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
import asyncio
import logging
import json

from models.schemas import (
    PrescriptionAnalysisRequest, PrescriptionAnalysisResponse,
    AgentResponse, VoiceInput, ReminderRequest, DrugInteraction, 
    AlternativeMedication
)
from agents.pharmacist_agent import PharmacistAgent
from agents.medical_expert_agent import MedicalExpertAgent  
from agents.patient_advisor_agent import PatientAdvisorAgent
from services.nlp_service import NLPService
from services.voice_service import VoiceService
from services.memory_service import MemoryService
from services.drug_service import DrugService
from database.drug_interactions import DrugInteractionDB
from config import settings

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Multi-Agent Drug Advisory System with AI-powered analysis"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services and agents
try:
    pharmacist = PharmacistAgent()
    medical_expert = MedicalExpertAgent()
    patient_advisor = PatientAdvisorAgent()
    nlp_service = NLPService()
    voice_service = VoiceService()
    memory_service = MemoryService()
    drug_service = DrugService()
    drug_db = DrugInteractionDB()
    
    logger.info("All agents and services initialized successfully")
except Exception as e:
    logger.error(f"Error initializing services: {str(e)}")

@app.get("/")
async def root():
    return {
        "message": "Multi-Agent Drug Advisory System API", 
        "version": settings.VERSION,
        "status": "running",
        "agents": ["pharmacist", "medical_expert", "patient_advisor"],
        "services": ["nlp", "voice", "memory", "drug_analysis"],
        "endpoints": [
            "/analyze-prescription",
            "/process-voice-input", 
            "/process-prescription-image",
            "/setup-medication-reminders",
            "/patient-history/{patient_id}",
            "/find-nearby-pharmacies",
            "/health"
        ]
    }

@app.post("/analyze-prescription", response_model=PrescriptionAnalysisResponse)
async def analyze_prescription(request: PrescriptionAnalysisRequest):
    try:
        logger.info(f"Starting prescription analysis for {len(request.medications)} medications")
        
        # Convert to dictionaries for agent processing
        medications = [med.dict() for med in request.medications]
        patient_profile = request.patient_profile.dict()
        
        # Run agents in parallel for faster processing
        logger.info("Running multi-agent analysis...")
        pharmacist_task = pharmacist.analyze_drug_interactions(medications, patient_profile)
        medical_expert_task = medical_expert.calculate_dosages(medications, patient_profile)
        
        # Wait for both agents to complete
        pharmacist_results, medical_expert_results = await asyncio.gather(
            pharmacist_task, medical_expert_task
        )
        
        # Patient advisor uses results from other agents
        analysis_context = {
            "pharmacist": pharmacist_results,
            "medical_expert": medical_expert_results
        }
        patient_advisor_results = await patient_advisor.generate_patient_guidance(
            analysis_context, patient_profile
        )
        
        # Process drug interactions for response
        interactions = []
        pharmacist_interactions = pharmacist_results.get('interactions_found', [])
        for interaction in pharmacist_interactions:
            if isinstance(interaction, dict):
                interactions.append(DrugInteraction(
                    drug1=interaction.get('drug1', ''),
                    drug2=interaction.get('drug2', ''),
                    risk_level=interaction.get('severity', 'low'),
                    description=interaction.get('clinical_significance', ''),
                    recommendations=interaction.get('recommendations', [])
                ))
        
        # Process alternatives
        alternatives = []
        medical_alternatives = medical_expert_results.get('therapeutic_alternatives', [])
        for alt in medical_alternatives:
            if isinstance(alt, dict):
                alternatives.append(AlternativeMedication(
                    original_drug=alt.get('original', ''),
                    alternative_name=alt.get('alternative', ''),
                    safety_improvement=alt.get('rationale', ''),
                    price_difference=0.0  # Would be calculated by drug service
                ))
        
        # Calculate overall risk score
        risk_scores = []
        if 'overall_safety_score' in pharmacist_results:
            risk_scores.append(pharmacist_results['overall_safety_score'])
        if 'confidence_level' in medical_expert_results:
            risk_scores.append(medical_expert_results['confidence_level'])
            
        overall_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0.5
        
        # Store interaction in memory
        if memory_service:
            await memory_service.store_consultation(
                patient_profile.get('patient_id', 'anonymous'),
                medications,
                {
                    "pharmacist": pharmacist_results,
                    "medical_expert": medical_expert_results,
                    "patient_advisor": patient_advisor_results
                }
            )
        
        # Build response
        response = PrescriptionAnalysisResponse(
            pharmacist_response=AgentResponse(
                agent_name="Pharmacist",
                analysis=pharmacist_results,
                recommendations=pharmacist_results.get('recommendations', []),
                warnings=pharmacist_results.get('safety_warnings', []),
                confidence_score=pharmacist_results.get('agent_confidence', 0.85)
            ),
            medical_expert_response=AgentResponse(
                agent_name="Medical Expert",
                analysis=medical_expert_results,
                recommendations=[rec.get('rationale', '') for rec in medical_expert_results.get('dosage_recommendations', [])],
                warnings=[],
                confidence_score=medical_expert_results.get('confidence_level', 0.85)
            ),
            patient_advisor_response=AgentResponse(
                agent_name="Patient Advisor", 
                analysis=patient_advisor_results,
                recommendations=patient_advisor_results.get('adherence_tips', []),
                warnings=[],
                confidence_score=patient_advisor_results.get('agent_confidence', 0.85)
            ),
            interactions=interactions,
            alternatives=alternatives,
            overall_risk_score=overall_risk,
            summary=f"Multi-agent analysis completed for {len(medications)} medications. Risk level: {'HIGH' if overall_risk < 0.5 else 'MODERATE' if overall_risk < 0.8 else 'LOW'}"
        )
        
        logger.info("Prescription analysis completed successfully")
        return response
        
    except Exception as e:
        logger.error(f"Error in prescription analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/process-voice-input")
async def process_voice_input(voice_input: VoiceInput):
    try:
        logger.info("Processing voice input...")
        
        # Convert voice to text
        text_result = await voice_service.speech_to_text(
            voice_input.audio_data, 
            voice_input.language
        )
        
        extracted_text = text_result.get('transcribed_text', '')
        
        # Extract medications using NLP
        if extracted_text:
            extracted_data = await nlp_service.extract_medications_from_text(
                extracted_text, voice_input.language
            )
        else:
            extracted_data = {"medications": [], "patient_info": {}}
        
        return {
            "success": True,
            "transcribed_text": extracted_text,
            "confidence": text_result.get('confidence', 0.0),
            "extracted_medications": extracted_data.get('medications', []),
            "patient_info": extracted_data.get('patient_info', {}),
            "language": voice_input.language,
            "processing_method": text_result.get('method', 'unknown')
        }
        
    except Exception as e:
        logger.error(f"Voice processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {str(e)}")

@app.post("/process-prescription-image")
async def process_prescription_image(file: UploadFile = File(...)):
    try:
        logger.info(f"Processing prescription image: {file.filename}")
        
        # Read image file
        image_data = await file.read()
        
        # Extract text from image using OCR
        extracted_text = await nlp_service.extract_text_from_image(image_data)
        
        # Extract medications from text
        if extracted_text:
            extracted_data = await nlp_service.extract_medications_from_text(extracted_text)
        else:
            extracted_data = {"medications": [], "patient_info": {}}
        
        return {
            "success": True,
            "filename": file.filename,
            "extracted_text": extracted_text,
            "extracted_medications": extracted_data.get('medications', []),
            "patient_info": extracted_data.get('patient_info', {}),
            "extraction_confidence": extracted_data.get('extraction_confidence', 0.0),
            "processing_method": extracted_data.get('extraction_method', 'ocr')
        }
        
    except Exception as e:
        logger.error(f"Image processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Image processing failed: {str(e)}")

@app.post("/setup-medication-reminders")
async def setup_medication_reminders(reminder_request: ReminderRequest):
    try:
        logger.info(f"Setting up reminders for patient: {reminder_request.patient_id}")
        
        # Generate optimal reminder schedule
        schedule = await memory_service.create_reminder_schedule(
            reminder_request.patient_id,
            [med.dict() for med in reminder_request.medications],
            reminder_request.preferences
        )
        
        return {
            "success": True,
            "patient_id": reminder_request.patient_id,
            "reminder_schedule": schedule,
            "status": "Reminders configured successfully"
        }
        
    except Exception as e:
        logger.error(f"Reminder setup error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Reminder setup failed: {str(e)}")

@app.get("/patient-history/{patient_id}")
async def get_patient_history(patient_id: str):
    try:
        logger.info(f"Retrieving history for patient: {patient_id}")
        
        history = await memory_service.get_patient_history(patient_id)
        return {
            "success": True,
            "patient_id": patient_id, 
            "history": history,
            "total_consultations": len(history)
        }
    except Exception as e:
        logger.error(f"History retrieval error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"History retrieval failed: {str(e)}")

@app.post("/find-nearby-pharmacies")
async def find_nearby_pharmacies(request: Dict[str, Any]):
    try:
        user_location = request.get("location", {})
        medications = request.get("medications", [])
        radius_km = request.get("radius_km", 10)
        
        pharmacies = await drug_service.find_nearby_pharmacies(
            user_location, medications, radius_km
        )
        
        return {
            "success": True,
            "pharmacies": pharmacies,
            "search_radius_km": radius_km,
            "medications_searched": medications
        }
        
    except Exception as e:
        logger.error(f"Pharmacy search error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Pharmacy search failed: {str(e)}")

@app.get("/drug-alternatives/{medication}")
async def get_drug_alternatives(medication: str, age: int = 40):
    try:
        patient_profile = {"age": age, "medical_conditions": []}
        alternatives = await drug_service.find_drug_alternatives(medication, patient_profile)
        
        return {
            "success": True,
            "original_medication": medication,
            "alternatives": alternatives,
            "patient_age": age
        }
        
    except Exception as e:
        logger.error(f"Alternatives search error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Alternatives search failed: {str(e)}")

@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "agents": {
            "pharmacist": "operational",
            "medical_expert": "operational", 
            "patient_advisor": "operational"
        },
        "services": {
            "nlp": "operational",
            "voice": "operational",
            "memory": "operational",
            "drug_analysis": "operational"
        },
        "database": {
            "drug_interactions": "loaded",
            "memory_store": "connected"
        },
        "version": settings.VERSION
    }

@app.get("/test-agents")
async def test_agents():
    """Test endpoint to verify all agents are working"""
    test_medications = [{"name": "Metformin"}, {"name": "Lisinopril"}]
    test_patient = {
        "age": 45,
        "weight": 70,
        "medical_conditions": ["diabetes", "hypertension"],
        "knowledge_level": "beginner"
    }
    
    try:
        # Test pharmacist agent
        pharmacist_result = await pharmacist.analyze_drug_interactions(test_medications, test_patient)
        
        # Test medical expert agent  
        medical_result = await medical_expert.calculate_dosages(test_medications, test_patient)
        
        # Test patient advisor agent
        advisor_result = await patient_advisor.generate_patient_guidance(
            {"pharmacist": pharmacist_result, "medical_expert": medical_result}, 
            test_patient
        )
        
        return {
            "test_status": "success",
            "agents_tested": 3,
            "pharmacist_confidence": pharmacist_result.get('agent_confidence', 0),
            "medical_expert_confidence": medical_result.get('confidence_level', 0),
            "patient_advisor_confidence": advisor_result.get('agent_confidence', 0),
            "test_scenario": "2 medications, 45-year-old patient with diabetes and hypertension"
        }
        
    except Exception as e:
        return {
            "test_status": "failed",
            "error": str(e),
            "message": "Some agents may not be functioning properly"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=settings.DEBUG)
