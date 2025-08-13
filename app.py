from fastapi import FastAPI, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware

from typing import List
from models import PatientProfile, InteractionCheckRequest, PrescriptionText
from ocr_utils import extract_text_from_image
from nlp_utils import extract_drug_info_from_text
from interaction_utils import check_drug_interactions
from translation_utils import translate_text
from pharmacy_utils import find_nearby_pharmacies

app = FastAPI(title="MediGen Backend")

# CORS setup so Flutter can call
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: restrict in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/upload-prescription/")
async def upload_prescription(file: UploadFile = File(...)):
    text = extract_text_from_image(file)
    return {"extracted_text": text}

@app.post("/extract-drug-info/")
async def extract_drug_info(prescription: PrescriptionText):
    drugs = extract_drug_info_from_text(prescription.text)
    return {"extracted_drugs": drugs}

@app.post("/check-interactions/")
async def check_interactions(request: InteractionCheckRequest):
    results = check_drug_interactions(request.drugs, request.patient)
    return {"results": [r.dict() for r in results]}

@app.post("/suggest-alternatives/")
async def suggest_alternatives(drug_name: str, patient: PatientProfile):
    from interaction_utils import drug_db
    alternatives = drug_db.get(drug_name, {}).get("alternatives", [])
    return {"alternatives": alternatives}

@app.post("/explain-prescription/")
async def explain_prescription(prescription: PrescriptionText):
    explanation = f"Take medicines as prescribed: {prescription.text}"
    translated = translate_text(explanation, prescription.language)
    return {"explanation": translated}

@app.get("/nearest-pharmacies/")
async def nearest_pharmacies(latitude: float = Query(...), longitude: float = Query(...), radius_km: float = 5.0):
    pharmacies = find_nearby_pharmacies(latitude, longitude, radius_km)
    return {"pharmacies": pharmacies}
