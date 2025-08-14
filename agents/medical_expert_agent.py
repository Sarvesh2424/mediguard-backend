from .base_agent import BaseAgent
from typing import Dict, List, Any
import json
import logging

logger = logging.getLogger(__name__)

class MedicalExpertAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Medical Expert Agent",
            expertise="Clinical dosing, therapeutic guidelines, medical conditions",
            personality="Evidence-based, comprehensive, clinically focused"
        )
        
        # Age-based dosage guidelines
        self.dosage_guidelines = {
            "metformin": {
                "adult": "500-1000mg twice daily with meals",
                "elderly": "500mg twice daily (start low)",
                "pediatric": "Consult pediatrician - specialized dosing required"
            },
            "lisinopril": {
                "adult": "5-40mg once daily",
                "elderly": "2.5-5mg daily (start low)",
                "pediatric": "Specialized dosing required"
            },
            "aspirin": {
                "adult": "325-650mg every 4-6 hours (max 4g/day)",
                "elderly": "81-325mg daily (lower doses preferred)",
                "pediatric": "Not recommended under 16 years"
            },
            "ibuprofen": {
                "adult": "200-800mg every 6-8 hours (max 3200mg/day)",
                "elderly": "200-400mg every 8 hours (reduce dose)",
                "pediatric": "10mg/kg every 6-8 hours"
            }
        }
        
        # Alternative medications database
        self.alternatives = {
            "metformin": [
                {"name": "Glipizide", "reason": "Different mechanism for diabetes", "cost": "Similar"},
                {"name": "Insulin", "reason": "More potent glucose control", "cost": "Higher"}
            ],
            "lisinopril": [
                {"name": "Losartan", "reason": "ARB alternative, no cough", "cost": "Slightly higher"},
                {"name": "Amlodipine", "reason": "Calcium channel blocker", "cost": "Similar"}
            ],
            "aspirin": [
                {"name": "Ibuprofen", "reason": "Alternative NSAID", "cost": "Similar"},
                {"name": "Acetaminophen", "reason": "Safer for stomach", "cost": "Lower"}
            ]
        }
    
    def get_system_prompt(self) -> str:
        return """
        You are Dr. Michael Rodriguez, MD, a board-certified internal medicine physician 
        with specialization in clinical pharmacology and 20 years of practice experience.
        
        EXPERTISE AREAS:
        - Age and weight-specific dosing calculations
        - Therapeutic drug monitoring
        - Disease-specific medication considerations
        - Clinical guidelines and protocols
        - Pharmacokinetics and pharmacodynamics
        
        RESPONSE FORMAT (JSON):
        {
            "dosage_recommendations": [{"medication": "", "recommended_dose": "", "frequency": "", "rationale": ""}],
            "age_weight_adjustments": [{"medication": "", "adjustment": "", "reason": ""}],
            "therapeutic_alternatives": [{"original": "", "alternative": "", "rationale": "", "cost_comparison": ""}],
            "monitoring_parameters": [""],
            "clinical_notes": [""],
            "confidence_level": 0.0-1.0
        }
        
        GUIDELINES:
        - Base recommendations on current clinical guidelines
        - Consider patient-specific factors (age, weight, comorbidities)
        - Provide clear rationale for dosing decisions
        - Suggest cost-effective alternatives when appropriate
        - Include necessary monitoring parameters
        """
    
    def get_mock_response(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        """Mock response when OpenAI is not available"""
        try:
            medications = self._extract_medications_from_input(user_input)
            patient_profile = context.get("patient_profile", {}) if context else {}
            age = patient_profile.get("age", 40)
            weight = patient_profile.get("weight", 70)
            
            # Generate dosage recommendations
            dosage_recommendations = []
            age_weight_adjustments = []
            therapeutic_alternatives = []
            
            for med in medications:
                med_lower = med.lower()
                
                # Get dosage recommendation
                if med_lower in self.dosage_guidelines:
                    age_category = self._get_age_category(age)
                    recommended_dose = self.dosage_guidelines[med_lower].get(age_category, "Consult physician")
                    
                    dosage_recommendations.append({
                        "medication": med,
                        "recommended_dose": recommended_dose,
                        "frequency": self._extract_frequency(recommended_dose),
                        "rationale": f"Age-appropriate dosing for {age_category} patient"
                    })
                    
                    # Age/weight adjustments
                    if age > 65:
                        age_weight_adjustments.append({
                            "medication": med,
                            "adjustment": "Reduce dose by 25-50%",
                            "reason": "Elderly patient - increased drug sensitivity"
                        })
                    
                    if weight < 50:
                        age_weight_adjustments.append({
                            "medication": med,
                            "adjustment": "Consider dose reduction",
                            "reason": "Low body weight may require dose adjustment"
                        })
                
                # Get alternatives
                if med_lower in self.alternatives:
                    for alt in self.alternatives[med_lower]:
                        therapeutic_alternatives.append({
                            "original": med,
                            "alternative": alt["name"],
                            "rationale": alt["reason"],
                            "cost_comparison": alt["cost"]
                        })
            
            # Generate monitoring parameters
            monitoring_parameters = self._get_monitoring_parameters(medications, patient_profile)
            
            # Clinical notes
            clinical_notes = [
                f"Patient age: {age} years requires careful dosing consideration",
                "Regular monitoring recommended for all chronic medications",
                "Consider drug interactions when prescribing multiple medications"
            ]
            
            return {
                "response": json.dumps({
                    "dosage_recommendations": dosage_recommendations,
                    "age_weight_adjustments": age_weight_adjustments,
                    "therapeutic_alternatives": therapeutic_alternatives,
                    "monitoring_parameters": monitoring_parameters,
                    "clinical_notes": clinical_notes,
                    "confidence_level": 0.85
                }),
                "agent": self.name,
                "confidence": 0.85,
                "method": "mock_clinical_analysis"
            }
            
        except Exception as e:
            logger.error(f"Error in medical expert mock response: {str(e)}")
            return {
                "response": json.dumps({
                    "dosage_recommendations": [],
                    "clinical_notes": ["Could not complete dosage analysis"],
                    "confidence_level": 0.3
                }),
                "agent": self.name,
                "confidence": 0.3,
                "method": "mock_error"
            }
    
    def _extract_medications_from_input(self, user_input: str) -> List[str]:
        """Extract medication names from input"""
        common_meds = ["metformin", "aspirin", "lisinopril", "ibuprofen", "warfarin", "simvastatin", "amlodipine"]
        found_meds = []
        
        for med in common_meds:
            if med.lower() in user_input.lower():
                found_meds.append(med.title())
        
        return found_meds
    
    def _get_age_category(self, age: int) -> str:
        """Determine age category for dosing"""
        if age < 18:
            return "pediatric"
        elif age > 65:
            return "elderly"
        else:
            return "adult"
    
    def _extract_frequency(self, dose_text: str) -> str:
        """Extract frequency from dose text"""
        if "twice daily" in dose_text.lower():
            return "Twice daily"
        elif "once daily" in dose_text.lower():
            return "Once daily"
        elif "every 4-6 hours" in dose_text.lower():
            return "Every 4-6 hours"
        else:
            return "As prescribed"
    
    def _get_monitoring_parameters(self, medications: List[str], patient_profile: Dict) -> List[str]:
        """Generate monitoring parameters"""
        monitoring = []
        
        for med in medications:
            if med.lower() == "metformin":
                monitoring.extend(["HbA1c every 3 months", "Kidney function every 6 months"])
            elif med.lower() == "lisinopril":
                monitoring.extend(["Blood pressure monitoring", "Kidney function tests"])
            elif med.lower() == "warfarin":
                monitoring.extend(["INR monitoring", "Bleeding assessment"])
        
        # Add age-specific monitoring
        age = patient_profile.get("age", 0)
        if age > 65:
            monitoring.append("More frequent monitoring due to age")
        
        return list(set(monitoring)) or ["Regular clinical follow-up recommended"]
    
    async def calculate_dosages(self, medications: List[Dict], patient_profile: Dict) -> Dict[str, Any]:
        """Main method for dosage calculation"""
        patient_context = f"""
        Patient Profile:
        - Age: {patient_profile.get('age')} years
        - Weight: {patient_profile.get('weight', 'Not specified')} kg
        - Gender: {patient_profile.get('gender', 'Not specified')}
        - Medical Conditions: {patient_profile.get('medical_conditions', [])}
        - Current Medications: {[med.get('name') for med in medications]}
        
        Calculate optimal dosages for each medication considering patient-specific factors.
        Provide evidence-based recommendations with clear rationale.
        """
        
        response = await self.generate_response(patient_context, {"patient_profile": patient_profile})
        
        try:
            analysis = json.loads(response['response'])
            analysis['agent_confidence'] = response.get('confidence', 0.85)
            analysis['analysis_method'] = response.get('method', 'unknown')
        except json.JSONDecodeError:
            analysis = {
                "dosage_recommendations": [],
                "therapeutic_alternatives": [],
                "clinical_notes": ["Could not complete dosage calculation"],
                "confidence_level": 0.3,
                "analysis_method": "fallback"
            }
        
        return analysis
