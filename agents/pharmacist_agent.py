from .base_agent import BaseAgent
from typing import Dict, List, Any
import json
import logging

logger = logging.getLogger(__name__)

class PharmacistAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Pharmacist Agent",
            expertise="Drug interactions, safety protocols, contraindications",
            personality="Cautious, detail-oriented, safety-first approach"
        )
        
        # Drug interaction database
        self.drug_interactions = {
            ("warfarin", "aspirin"): {
                "severity": "high",
                "mechanism": "Additive anticoagulant effect",
                "clinical_significance": "Significantly increased bleeding risk",
                "recommendations": ["Monitor INR closely", "Consider PPI for GI protection", "Watch for bleeding signs"]
            },
            ("metformin", "alcohol"): {
                "severity": "medium",
                "mechanism": "Increased risk of lactic acidosis",
                "clinical_significance": "Metabolic complications possible",
                "recommendations": ["Limit alcohol consumption", "Monitor kidney function", "Watch for symptoms of lactic acidosis"]
            },
            ("lisinopril", "ibuprofen"): {
                "severity": "medium",
                "mechanism": "NSAIDs reduce ACE inhibitor effectiveness",
                "clinical_significance": "Reduced blood pressure control, kidney function concerns",
                "recommendations": ["Monitor blood pressure", "Check kidney function", "Consider alternative pain relief"]
            },
            ("simvastatin", "grapefruit"): {
                "severity": "medium",
                "mechanism": "CYP3A4 inhibition increases statin levels",
                "clinical_significance": "Increased risk of muscle toxicity",
                "recommendations": ["Avoid grapefruit juice", "Monitor for muscle pain", "Consider alternative statin"]
            }
        }
    
    def get_system_prompt(self) -> str:
        return """
        You are Dr. Sarah Chen, a licensed pharmacist with 15 years of experience in clinical pharmacy.
        Your primary responsibility is patient safety through drug interaction analysis.
        
        EXPERTISE AREAS:
        - Drug-drug interactions
        - Drug-food interactions  
        - Contraindications and precautions
        - Adverse drug reactions
        - Pharmaceutical safety protocols
        
        RESPONSE FORMAT (JSON):
        {
            "interactions_found": [{"drug1": "", "drug2": "", "severity": "", "mechanism": "", "clinical_significance": ""}],
            "safety_warnings": [""],
            "contraindications": [""],
            "monitoring_requirements": [""],
            "recommendations": [""],
            "overall_safety_score": 0.0-1.0
        }
        
        GUIDELINES:
        - Always prioritize patient safety
        - Flag any potentially dangerous combinations
        - Consider patient age, weight, and medical conditions
        - Provide specific monitoring recommendations
        - Use evidence-based pharmaceutical knowledge
        """
    
    def get_mock_response(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        """Mock response when OpenAI is not available"""
        try:
            # Parse medications from input
            medications = self._extract_medications_from_input(user_input)
            
            # Check for interactions
            interactions = []
            safety_warnings = []
            
            for i, med1 in enumerate(medications):
                for med2 in medications[i+1:]:
                    interaction = self._check_interaction(med1.lower(), med2.lower())
                    if interaction:
                        interactions.append({
                            "drug1": med1,
                            "drug2": med2,
                            **interaction
                        })
                        
                        if interaction["severity"] in ["high", "critical"]:
                            safety_warnings.append(f"HIGH RISK: {med1} + {med2} interaction detected")
                        else:
                            safety_warnings.append(f"CAUTION: {med1} + {med2} may interact")
            
            # Calculate safety score
            safety_score = 0.9
            if interactions:
                high_risk = sum(1 for i in interactions if i.get("severity") == "high")
                safety_score = max(0.3, 0.9 - (high_risk * 0.3) - (len(interactions) * 0.1))
            
            return {
                "response": json.dumps({
                    "interactions_found": interactions,
                    "safety_warnings": safety_warnings or ["No critical interactions detected"],
                    "contraindications": self._get_contraindications(medications, context),
                    "monitoring_requirements": self._get_monitoring_requirements(medications),
                    "recommendations": self._get_safety_recommendations(interactions),
                    "overall_safety_score": safety_score
                }),
                "agent": self.name,
                "confidence": 0.80,
                "method": "mock_analysis"
            }
            
        except Exception as e:
            logger.error(f"Error in pharmacist mock response: {str(e)}")
            return {
                "response": json.dumps({
                    "interactions_found": [],
                    "safety_warnings": ["Could not complete full analysis"],
                    "overall_safety_score": 0.5
                }),
                "agent": self.name,
                "confidence": 0.3,
                "method": "mock_error"
            }
    
    def _extract_medications_from_input(self, user_input: str) -> List[str]:
        """Extract medication names from input text"""
        import re
        
        # Common medication patterns
        common_meds = ["metformin", "aspirin", "lisinopril", "ibuprofen", "warfarin", "simvastatin", "amlodipine", "losartan"]
        found_meds = []
        
        for med in common_meds:
            if med.lower() in user_input.lower():
                found_meds.append(med.title())
        
        return found_meds
    
    def _check_interaction(self, drug1: str, drug2: str) -> Dict:
        """Check for drug interactions"""
        key1 = (drug1, drug2)
        key2 = (drug2, drug1)
        return self.drug_interactions.get(key1) or self.drug_interactions.get(key2)
    
    def _get_contraindications(self, medications: List[str], context: Dict) -> List[str]:
        """Get contraindications based on patient context"""
        contraindications = []
        
        if context and context.get("patient_profile"):
            age = context["patient_profile"].get("age", 0)
            medical_conditions = context["patient_profile"].get("medical_conditions", [])
            
            for med in medications:
                if med.lower() == "aspirin" and age < 16:
                    contraindications.append("Aspirin not recommended for patients under 16 (Reye's syndrome risk)")
                
                if med.lower() == "metformin" and "kidney disease" in [c.lower() for c in medical_conditions]:
                    contraindications.append("Metformin contraindicated in severe kidney disease")
        
        return contraindications
    
    def _get_monitoring_requirements(self, medications: List[str]) -> List[str]:
        """Get monitoring requirements for medications"""
        monitoring = []
        
        for med in medications:
            if med.lower() == "warfarin":
                monitoring.append("Monitor INR regularly")
            elif med.lower() == "metformin":
                monitoring.append("Monitor kidney function and B12 levels")
            elif med.lower() == "lisinopril":
                monitoring.append("Monitor blood pressure and kidney function")
        
        return monitoring or ["Regular follow-up with healthcare provider"]
    
    def _get_safety_recommendations(self, interactions: List[Dict]) -> List[str]:
        """Generate safety recommendations based on interactions"""
        recommendations = []
        
        if not interactions:
            recommendations.append("No significant interactions detected - continue as prescribed")
        else:
            for interaction in interactions:
                recommendations.extend(interaction.get("recommendations", []))
        
        recommendations.append("Take medications at prescribed times")
        recommendations.append("Report any unusual symptoms to your healthcare provider")
        
        return list(set(recommendations))  # Remove duplicates
    
    async def analyze_drug_interactions(self, medications: List[Dict], patient_profile: Dict) -> Dict[str, Any]:
        """Main method for drug interaction analysis"""
        # Build analysis context
        meds_list = [med.get('name', '') for med in medications]
        patient_context = f"""
        Patient Profile:
        - Age: {patient_profile.get('age')}
        - Weight: {patient_profile.get('weight', 'Not specified')}
        - Medical Conditions: {patient_profile.get('medical_conditions', [])}
        - Allergies: {patient_profile.get('allergies', [])}
        
        Medications to analyze:
        {', '.join(meds_list)}
        
        Analyze all possible drug interactions and provide safety assessment.
        """
        
        response = await self.generate_response(patient_context, {"patient_profile": patient_profile})
        
        # Parse and structure response
        try:
            analysis = json.loads(response['response'])
            analysis['agent_confidence'] = response.get('confidence', 0.85)
            analysis['analysis_method'] = response.get('method', 'unknown')
        except json.JSONDecodeError:
            # Fallback if JSON parsing fails
            analysis = {
                "interactions_found": [],
                "safety_warnings": ["Could not complete full analysis"],
                "overall_safety_score": 0.5,
                "agent_confidence": 0.3,
                "analysis_method": "fallback"
            }
        
        return analysis
