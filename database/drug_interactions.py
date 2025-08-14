from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)

class DrugInteractionDB:
    def __init__(self):
        # High-risk interactions database
        self.interactions = {
            # High-risk interactions
            ("warfarin", "aspirin"): {
                "severity": "high",
                "mechanism": "Additive anticoagulant effect",
                "clinical_significance": "Significantly increased bleeding risk",
                "recommendations": ["Monitor INR closely", "Consider PPI for GI protection", "Watch for bleeding signs"],
                "onset": "Immediate",
                "documentation": "Well-established"
            },
            ("metformin", "contrast_dye"): {
                "severity": "high", 
                "mechanism": "Increased risk of lactic acidosis",
                "clinical_significance": "Potentially fatal metabolic complication",
                "recommendations": ["Hold metformin 48h before contrast", "Check kidney function", "Resume after normal creatinine"],
                "onset": "Delayed",
                "documentation": "Well-established"
            },
            
            # Medium-risk interactions
            ("lisinopril", "ibuprofen"): {
                "severity": "medium",
                "mechanism": "NSAIDs reduce ACE inhibitor effectiveness",
                "clinical_significance": "Reduced blood pressure control, kidney function concerns",
                "recommendations": ["Monitor blood pressure", "Check kidney function", "Consider alternative pain relief"],
                "onset": "1-2 weeks",
                "documentation": "Probable"
            },
            ("simvastatin", "grapefruit"): {
                "severity": "medium",
                "mechanism": "CYP3A4 inhibition increases statin levels",
                "clinical_significance": "Increased risk of muscle toxicity",
                "recommendations": ["Avoid grapefruit juice", "Monitor for muscle pain", "Consider alternative statin"],
                "onset": "1-7 days",
                "documentation": "Well-established"
            },
            ("metformin", "alcohol"): {
                "severity": "medium",
                "mechanism": "Increased risk of lactic acidosis",
                "clinical_significance": "Metabolic complications, especially with kidney impairment",
                "recommendations": ["Limit alcohol consumption", "Monitor kidney function", "Educate on lactic acidosis symptoms"],
                "onset": "Variable",
                "documentation": "Probable"
            }
        }
        
        # Age-based dosage adjustments
        self.age_dosage_adjustments = {
            "aspirin": {
                "pediatric": {
                    "dose": "Not recommended under 16",
                    "reason": "Risk of Reye's syndrome",
                    "alternatives": ["Acetaminophen", "Ibuprofen (>6 months)"]
                },
                "adult": {
                    "dose": "325-650mg every 4-6 hours",
                    "max_daily": "4000mg",
                    "notes": "Take with food to reduce GI irritation"
                },
                "geriatric": {
                    "dose": "81-325mg daily",
                    "reason": "Increased bleeding risk, slower metabolism",
                    "monitoring": "Watch for GI bleeding, bruising"
                }
            },
            "metformin": {
                "adult": {
                    "dose": "500-1000mg twice daily with meals",
                    "max_daily": "2550mg",
                    "notes": "Start low, titrate up to minimize GI effects"
                },
                "geriatric": {
                    "dose": "500mg twice daily initially",
                    "reason": "Decreased kidney function, increased lactic acidosis risk",
                    "monitoring": "Kidney function every 6 months"
                }
            },
            "lisinopril": {
                "adult": {
                    "dose": "5-40mg once daily",
                    "starting_dose": "5-10mg daily",
                    "notes": "Start low, titrate based on blood pressure response"
                },
                "geriatric": {
                    "dose": "2.5-5mg daily initially",
                    "reason": "Increased hypotension risk, slower drug clearance",
                    "monitoring": "Blood pressure, kidney function"
                }
            }
        }
    
    def check_interaction(self, drug1: str, drug2: str) -> Optional[Dict]:
        """Check for interaction between two drugs"""
        key1 = (drug1.lower().strip(), drug2.lower().strip())
        key2 = (drug2.lower().strip(), drug1.lower().strip())
        return self.interactions.get(key1) or self.interactions.get(key2)
    
    def get_all_interactions(self, medications: List[str]) -> List[Dict]:
        """Get all interactions for a list of medications"""
        interactions = []
        medications = [med.strip() for med in medications if med.strip()]
        
        for i, drug1 in enumerate(medications):
            for drug2 in medications[i+1:]:
                interaction = self.check_interaction(drug1, drug2)
                if interaction:
                    interactions.append({
                        "drug1": drug1,
                        "drug2": drug2,
                        **interaction
                    })
        return interactions
    
    def get_age_appropriate_dosage(self, medication: str, age: int) -> Dict[str, Any]:
        """Get age-appropriate dosage for medication"""
        drug_info = self.age_dosage_adjustments.get(medication.lower().strip(), {})
        
        if age < 18:
            category = "pediatric"
        elif age > 65:
            category = "geriatric"
        else:
            category = "adult"
        
        dosage_info = drug_info.get(category, {
            "dose": "Consult physician for appropriate dosing",
            "reason": "Age-specific dosing information not available",
            "monitoring": "Regular clinical follow-up recommended"
        })
        
        return {
            "medication": medication,
            "age_category": category,
            "patient_age": age,
            **dosage_info
        }
    
    def get_severity_statistics(self, medications: List[str]) -> Dict[str, Any]:
        """Get statistics about interaction severity"""
        interactions = self.get_all_interactions(medications)
        
        severity_counts = {"high": 0, "medium": 0, "low": 0}
        for interaction in interactions:
            severity = interaction.get("severity", "unknown")
            if severity in severity_counts:
                severity_counts[severity] += 1
        
        total_interactions = len(interactions)
        total_possible = len(medications) * (len(medications) - 1) // 2  # Combinations
        
        return {
            "total_medications": len(medications),
            "total_interactions_found": total_interactions,
            "total_possible_interactions": total_possible,
            "interaction_rate": total_interactions / total_possible if total_possible > 0 else 0,
            "severity_breakdown": severity_counts,
            "risk_level": self._calculate_overall_risk(severity_counts)
        }
    
    def _calculate_overall_risk(self, severity_counts: Dict[str, int]) -> str:
        """Calculate overall risk level"""
        if severity_counts["high"] > 0:
            return "high"
        elif severity_counts["medium"] > 1:
            return "medium"
        elif severity_counts["medium"] > 0 or severity_counts["low"] > 2:
            return "low"
        else:
            return "minimal"
