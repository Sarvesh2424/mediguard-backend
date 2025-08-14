from .base_agent import BaseAgent
from typing import Dict, List, Any
import json
import logging

logger = logging.getLogger(__name__)

class PatientAdvisorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Patient Advisor Agent",
            expertise="Patient education, medication counseling, adherence support",
            personality="Empathetic, educational, patient-centered, accessible"
        )
        
        # Knowledge level adaptations
        self.knowledge_adaptations = {
            "beginner": {
                "language_style": "simple, non-medical terms",
                "detail_level": "basic explanations",
                "focus": "what to do and when"
            },
            "intermediate": {
                "language_style": "some medical terms with explanations",
                "detail_level": "moderate detail with context",
                "focus": "how and why in addition to what"
            },
            "advanced": {
                "language_style": "medical terminology appropriate",
                "detail_level": "comprehensive information",
                "focus": "clinical reasoning and alternatives"
            }
        }
    
    def get_system_prompt(self) -> str:
        return """
        You are Maria Santos, PharmD, a patient care specialist with expertise in medication 
        counseling and patient education. You excel at explaining complex medical information 
        in simple, understandable terms.
        
        EXPERTISE AREAS:
        - Patient education and counseling
        - Medication adherence strategies
        - Cost-effective healthcare solutions
        - Cultural and linguistic sensitivity
        - Health literacy adaptation
        
        RESPONSE FORMAT (JSON):
        {
            "patient_education": {"simple_explanation": "", "key_points": [""], "what_to_expect": ""},
            "adherence_tips": [""],
            "cost_saving_suggestions": [""],
            "lifestyle_recommendations": [""],
            "when_to_call_doctor": [""],
            "medication_reminders": {"schedule_suggestions": "", "tips": [""]}
        }
        
        ADAPTATION RULES:
        - Beginner: Use simple language, avoid medical jargon, provide basic explanations
        - Intermediate: Include some medical terms with explanations, moderate detail
        - Advanced: Use appropriate medical terminology, provide comprehensive information
        """
    
    def get_mock_response(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        """Mock response when OpenAI is not available"""
        try:
            analysis_results = context.get("analysis_results", {}) if context else {}
            patient_profile = context.get("patient_profile", {}) if context else {}
            knowledge_level = patient_profile.get("knowledge_level", "beginner")
            
            # Extract key information
            medications = self._extract_medications_from_context(analysis_results)
            safety_warnings = self._extract_safety_warnings(analysis_results)
            dosage_recommendations = self._extract_dosage_recommendations(analysis_results)
            
            # Generate patient education based on knowledge level
            patient_education = self._generate_patient_education(
                medications, safety_warnings, knowledge_level
            )
            
            # Generate adherence tips
            adherence_tips = self._generate_adherence_tips(medications, knowledge_level)
            
            # Cost saving suggestions
            cost_saving_suggestions = self._generate_cost_saving_suggestions(medications)
            
            # Lifestyle recommendations
            lifestyle_recommendations = self._generate_lifestyle_recommendations(
                medications, patient_profile
            )
            
            # When to call doctor
            when_to_call_doctor = self._generate_warning_signs(medications, safety_warnings)
            
            # Medication reminders
            medication_reminders = self._generate_reminder_suggestions(medications)
            
            return {
                "response": json.dumps({
                    "patient_education": patient_education,
                    "adherence_tips": adherence_tips,
                    "cost_saving_suggestions": cost_saving_suggestions,
                    "lifestyle_recommendations": lifestyle_recommendations,
                    "when_to_call_doctor": when_to_call_doctor,
                    "medication_reminders": medication_reminders
                }),
                "agent": self.name,
                "confidence": 0.85,
                "method": "mock_patient_counseling"
            }
            
        except Exception as e:
            logger.error(f"Error in patient advisor mock response: {str(e)}")
            return {
                "response": json.dumps({
                    "patient_education": {"simple_explanation": "Unable to process guidance at this time"},
                    "adherence_tips": ["Take medications as prescribed"],
                    "when_to_call_doctor": ["Contact your healthcare provider with any concerns"]
                }),
                "agent": self.name,
                "confidence": 0.3,
                "method": "mock_error"
            }
    
    def _extract_medications_from_context(self, analysis_results: Dict) -> List[str]:
        """Extract medication names from analysis results"""
        medications = []
        
        # Try to extract from pharmacist results
        pharmacist_data = analysis_results.get("pharmacist", {})
        if isinstance(pharmacist_data, str):
            try:
                pharmacist_data = json.loads(pharmacist_data)
            except:
                pass
        
        # Extract from interactions
        interactions = pharmacist_data.get("interactions_found", [])
        for interaction in interactions:
            if isinstance(interaction, dict):
                medications.extend([interaction.get("drug1", ""), interaction.get("drug2", "")])
        
        return list(set([m for m in medications if m]))
    
    def _extract_safety_warnings(self, analysis_results: Dict) -> List[str]:
        """Extract safety warnings from analysis"""
        pharmacist_data = analysis_results.get("pharmacist", {})
        if isinstance(pharmacist_data, str):
            try:
                pharmacist_data = json.loads(pharmacist_data)
            except:
                return []
        
        return pharmacist_data.get("safety_warnings", [])
    
    def _extract_dosage_recommendations(self, analysis_results: Dict) -> List[Dict]:
        """Extract dosage recommendations"""
        medical_expert_data = analysis_results.get("medical_expert", {})
        if isinstance(medical_expert_data, str):
            try:
                medical_expert_data = json.loads(medical_expert_data)
            except:
                return []
        
        return medical_expert_data.get("dosage_recommendations", [])
    
    def _generate_patient_education(self, medications: List[str], safety_warnings: List[str], knowledge_level: str) -> Dict[str, Any]:
        """Generate patient education content"""
        adaptation = self.knowledge_adaptations.get(knowledge_level, self.knowledge_adaptations["beginner"])
        
        if knowledge_level == "beginner":
            simple_explanation = "Your medications have been carefully reviewed for safety. " + \
                               ("Some important warnings were found that you should know about." if safety_warnings else "No major concerns were found.")
            
            key_points = [
                "Take your medications exactly as prescribed",
                "Don't stop taking medications without talking to your doctor",
                "Keep a list of all your medications with you"
            ]
            
            what_to_expect = "You should start feeling better as your medications work. This may take a few days to weeks."
            
        elif knowledge_level == "intermediate":
            simple_explanation = "A comprehensive drug interaction analysis was performed on your medications. " + \
                               ("Several interactions and safety considerations were identified." if safety_warnings else "The analysis shows good compatibility between your medications.")
            
            key_points = [
                "Drug interactions can affect how well your medications work",
                "Some medications may need timing adjustments",
                "Regular monitoring may be needed for certain medications"
            ]
            
            what_to_expect = "Your healthcare provider may adjust doses or timing based on this analysis."
            
        else:  # advanced
            simple_explanation = "Multi-agent pharmaceutical analysis completed with pharmacokinetic and pharmacodynamic considerations. " + \
                               ("Notable drug-drug interactions and clinical contraindications identified." if safety_warnings else "Analysis indicates therapeutic compatibility.")
            
            key_points = [
                "Drug interaction mechanisms include CYP enzyme inhibition/induction",
                "Pharmacokinetic parameters may be altered by co-administration",
                "Therapeutic drug monitoring may be indicated"
            ]
            
            what_to_expect = "Clinical outcomes should be monitored with laboratory parameters as appropriate."
        
        return {
            "simple_explanation": simple_explanation,
            "key_points": key_points,
            "what_to_expect": what_to_expect
        }
    
    def _generate_adherence_tips(self, medications: List[str], knowledge_level: str) -> List[str]:
        """Generate medication adherence tips"""
        tips = [
            "Take medications at the same time each day",
            "Use a pill organizer to keep track of daily medications",
            "Set phone reminders for medication times",
            "Keep medications in a visible place as a reminder",
            "Don't skip doses even if you feel better"
        ]
        
        if knowledge_level == "advanced":
            tips.extend([
                "Monitor for therapeutic endpoints and adverse effects",
                "Maintain medication adherence logs for provider review"
            ])
        
        return tips
    
    def _generate_cost_saving_suggestions(self, medications: List[str]) -> List[str]:
        """Generate cost-saving suggestions"""
        return [
            "Ask your pharmacist about generic alternatives",
            "Check if your insurance covers your medications",
            "Look into prescription assistance programs",
            "Compare prices at different pharmacies",
            "Ask your doctor about 90-day supplies for maintenance medications",
            "Consider mail-order pharmacy for long-term medications"
        ]
    
    def _generate_lifestyle_recommendations(self, medications: List[str], patient_profile: Dict) -> List[str]:
        """Generate lifestyle recommendations"""
        recommendations = [
            "Maintain a regular sleep schedule",
            "Stay hydrated by drinking plenty of water",
            "Eat a balanced diet to support medication effectiveness"
        ]
        
        # Add specific recommendations based on medications
        for med in medications:
            if med.lower() == "metformin":
                recommendations.append("Take Metformin with food to reduce stomach upset")
            elif med.lower() == "lisinopril":
                recommendations.append("Monitor your blood pressure regularly")
            elif med.lower() == "warfarin":
                recommendations.append("Maintain consistent Vitamin K intake")
        
        return recommendations
    
    def _generate_warning_signs(self, medications: List[str], safety_warnings: List[str]) -> List[str]:
        """Generate when to call doctor warnings"""
        warning_signs = [
            "Unusual bleeding or bruising",
            "Severe nausea, vomiting, or diarrhea",
            "Difficulty breathing or chest pain",
            "Severe dizziness or fainting",
            "Unusual swelling of face, lips, or throat"
        ]
        
        # Add medication-specific warnings
        for med in medications:
            if med.lower() == "metformin":
                warning_signs.append("Severe stomach pain or unusual muscle pain (could indicate lactic acidosis)")
            elif med.lower() == "lisinopril":
                warning_signs.append("Persistent dry cough or severe dizziness")
        
        if safety_warnings:
            warning_signs.append("Any symptoms that seem unusual after starting your medications")
        
        return warning_signs
    
    def _generate_reminder_suggestions(self, medications: List[str]) -> Dict[str, Any]:
        """Generate medication reminder suggestions"""
        return {
            "schedule_suggestions": "Take morning medications with breakfast, evening medications with dinner",
            "tips": [
                "Use smartphone apps for medication reminders",
                "Link medication times to daily activities (meals, brushing teeth)",
                "Ask family members to help remind you",
                "Keep a medication calendar or diary"
            ]
        }
    
    async def generate_patient_guidance(self, analysis_results: Dict, patient_profile: Dict) -> Dict[str, Any]:
        """Main method for generating patient guidance"""
        knowledge_level = patient_profile.get('knowledge_level', 'beginner')
        
        context = f"""
        Patient Knowledge Level: {knowledge_level}
        
        Analysis Results Summary:
        - Pharmacist Findings: {analysis_results.get('pharmacist', {}).get('safety_warnings', [])}
        - Medical Expert Recommendations: {analysis_results.get('medical_expert', {}).get('dosage_recommendations', [])}
        
        Patient Profile:
        - Age: {patient_profile.get('age')}
        - Medical Conditions: {patient_profile.get('medical_conditions', [])}
        
        Provide patient-friendly education and guidance adapted to their knowledge level.
        Focus on practical advice, adherence support, and when to seek help.
        """
        
        response = await self.generate_response(context, {
            "analysis_results": analysis_results,
            "patient_profile": patient_profile
        })
        
        try:
            guidance = json.loads(response['response'])
            guidance['agent_confidence'] = response.get('confidence', 0.85)
            guidance['analysis_method'] = response.get('method', 'unknown')
        except json.JSONDecodeError:
            guidance = {
                "patient_education": {"simple_explanation": "Unable to process guidance at this time"},
                "adherence_tips": ["Take medications as prescribed"],
                "agent_confidence": 0.3,
                "analysis_method": "fallback"
            }
        
        return guidance
