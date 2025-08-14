import asyncio
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class DrugService:
    def __init__(self):
        # Alternative drug database with cost information
        self.alternative_drugs = {
            "aspirin": [
                {
                    "name": "Ibuprofen",
                    "generic_name": "Ibuprofen",
                    "price_difference": -15.0,
                    "safety_profile": "Similar NSAID with different GI risk profile",
                    "availability": "OTC",
                    "cost_per_month": 8.50
                },
                {
                    "name": "Acetaminophen", 
                    "generic_name": "Paracetamol",
                    "price_difference": -25.0,
                    "safety_profile": "Safer for stomach, less anti-inflammatory effect",
                    "availability": "OTC",
                    "cost_per_month": 6.00
                }
            ],
            "metformin": [
                {
                    "name": "Glipizide",
                    "generic_name": "Glipizide",
                    "price_difference": 10.0,
                    "safety_profile": "Different mechanism, may cause hypoglycemia",
                    "availability": "Prescription",
                    "cost_per_month": 22.00
                }
            ],
            "lisinopril": [
                {
                    "name": "Losartan",
                    "generic_name": "Losartan",
                    "price_difference": 15.0,
                    "safety_profile": "ARB, no cough side effect",
                    "availability": "Prescription",
                    "cost_per_month": 18.00
                },
                {
                    "name": "Amlodipine",
                    "generic_name": "Amlodipine",
                    "price_difference": -5.0,
                    "safety_profile": "Calcium channel blocker, ankle swelling possible",
                    "availability": "Prescription", 
                    "cost_per_month": 12.00
                }
            ]
        }
        
        # Disease-drug compatibility database
        self.disease_drug_compatibility = {
            "diabetes": {
                "beneficial": ["metformin", "insulin", "glipizide"],
                "contraindicated": ["prednisone", "thiazide_diuretics"],
                "caution": ["beta_blockers", "ace_inhibitors"]
            },
            "hypertension": {
                "beneficial": ["lisinopril", "amlodipine", "losartan"],
                "contraindicated": ["nsaids", "decongestants"],
                "caution": ["beta_blockers_in_asthma"]
            },
            "heart_disease": {
                "beneficial": ["aspirin", "beta_blockers", "ace_inhibitors", "statins"],
                "contraindicated": ["nsaids", "thiazolidinediones"],
                "caution": ["calcium_channel_blockers"]
            }
        }
    
    async def find_drug_alternatives(self, medication: str, patient_profile: Dict) -> List[Dict[str, Any]]:
        """Find safer and cheaper alternatives for a medication"""
        try:
            alternatives = self.alternative_drugs.get(medication.lower(), [])
            
            # Filter alternatives based on patient conditions
            medical_conditions = patient_profile.get('medical_conditions', [])
            filtered_alternatives = []
            
            for alt in alternatives:
                is_safe = True
                safety_notes = []
                
                # Check compatibility with medical conditions
                for condition in medical_conditions:
                    condition_info = self.disease_drug_compatibility.get(condition.lower(), {})
                    
                    if alt['generic_name'].lower() in condition_info.get('contraindicated', []):
                        is_safe = False
                        safety_notes.append(f"Contraindicated in {condition}")
                    elif alt['generic_name'].lower() in condition_info.get('caution', []):
                        safety_notes.append(f"Use with caution in {condition}")
                
                if is_safe:
                    alt_copy = alt.copy()
                    alt_copy['safety_notes'] = safety_notes
                    alt_copy['suitability_score'] = self._calculate_suitability_score(alt, patient_profile)
                    filtered_alternatives.append(alt_copy)
            
            # Sort by suitability score
            filtered_alternatives.sort(key=lambda x: x['suitability_score'], reverse=True)
            
            return filtered_alternatives
            
        except Exception as e:
            logger.error(f"Error finding alternatives for {medication}: {str(e)}")
            return []
    
    def _calculate_suitability_score(self, alternative: Dict, patient_profile: Dict) -> float:
        """Calculate suitability score based on cost, safety, and patient factors"""
        score = 0.5  # Base score
        
        # Cost factor (cheaper is better)
        price_diff = alternative.get('price_difference', 0)
        if price_diff < 0:  # Cheaper
            score += abs(price_diff) / 100 * 0.3
        else:  # More expensive
            score -= price_diff / 100 * 0.2
        
        # Availability factor
        if alternative.get('availability') == 'OTC':
            score += 0.1
        
        # Age considerations
        patient_age = patient_profile.get('age', 40)
        if patient_age > 65:
            if 'safer' in alternative.get('safety_profile', '').lower():
                score += 0.2
        
        return min(max(score, 0), 1)
    
    async def verify_drug_disease_compatibility(self, medications: List[str], diseases: List[str]) -> Dict[str, Any]:
        """Verify if medications are appropriate for patient's diseases"""
        try:
            compatibility_results = {
                "compatible": [],
                "contraindicated": [],
                "caution_required": [],
                "recommendations": []
            }
            
            for medication in medications:
                med_lower = medication.lower()
                
                for disease in diseases:
                    disease_lower = disease.lower()
                    disease_info = self.disease_drug_compatibility.get(disease_lower, {})
                    
                    if med_lower in disease_info.get('beneficial', []):
                        compatibility_results["compatible"].append({
                            "medication": medication,
                            "disease": disease,
                            "status": "Beneficial for condition"
                        })
                    elif med_lower in disease_info.get('contraindicated', []):
                        compatibility_results["contraindicated"].append({
                            "medication": medication,
                            "disease": disease,
                            "status": "Contraindicated",
                            "action": "Consider alternative"
                        })
                    elif med_lower in disease_info.get('caution', []):
                        compatibility_results["caution_required"].append({
                            "medication": medication,
                            "disease": disease,
                            "status": "Use with caution",
                            "action": "Monitor closely"
                        })
            
            # Generate recommendations
            if compatibility_results["contraindicated"]:
                compatibility_results["recommendations"].append(
                    "Some medications are contraindicated for patient's conditions."
                )
            
            if compatibility_results["caution_required"]:
                compatibility_results["recommendations"].append(
                    "Some medications require careful monitoring."
                )
            
            return compatibility_results
            
        except Exception as e:
            logger.error(f"Error verifying drug-disease compatibility: {str(e)}")
            return {"error": str(e)}
    
    async def find_nearby_pharmacies(self, user_location: Dict[str, float], medications: List[str], radius_km: float = 10) -> List[Dict[str, Any]]:
        """Find nearby pharmacies with medication availability"""
        try:
            # Mock pharmacy data for demo
            nearby_pharmacies = [
                {
                    "name": "Apollo Pharmacy",
                    "address": "123 Main Street, City Center",
                    "phone": "+91-9876543210",
                    "hours": "9 AM - 10 PM",
                    "rating": 4.5,
                    "distance_km": 1.2,
                    "estimated_time_minutes": 15,
                    "availability": {}
                },
                {
                    "name": "MedPlus",
                    "address": "456 Park Avenue, Downtown",
                    "phone": "+91-9876543211", 
                    "hours": "24 Hours",
                    "rating": 4.2,
                    "distance_km": 2.5,
                    "estimated_time_minutes": 20,
                    "availability": {}
                },
                {
                    "name": "1mg Store",
                    "address": "789 Health Plaza, Medical District",
                    "phone": "+91-9876543212",
                    "hours": "8 AM - 11 PM",
                    "rating": 4.7,
                    "distance_km": 3.1,
                    "estimated_time_minutes": 25,
                    "availability": {}
                }
            ]
            
            # Add medication availability and pricing
            for pharmacy in nearby_pharmacies:
                for med in medications:
                    base_price = self._get_mock_price(med)
                    pharmacy['availability'][med] = {
                        "available": True,
                        "price": base_price,
                        "generic_available": True,
                        "generic_price": base_price * 0.7,
                        "stock_level": "In Stock"
                    }
            
            # Filter by radius and sort by distance
            filtered_pharmacies = [p for p in nearby_pharmacies if p['distance_km'] <= radius_km]
            filtered_pharmacies.sort(key=lambda x: x['distance_km'])
            
            return filtered_pharmacies
            
        except Exception as e:
            logger.error(f"Error finding nearby pharmacies: {str(e)}")
            return []
    
    def _get_mock_price(self, medication: str) -> float:
        """Generate mock pricing for medications"""
        base_prices = {
            "aspirin": 12.50,
            "metformin": 18.00,
            "lisinopril": 15.00,
            "ibuprofen": 10.00,
            "acetaminophen": 8.00,
            "losartan": 20.00,
            "amlodipine": 14.00
        }
        return base_prices.get(medication.lower(), 15.00)
    
    async def get_drug_pricing_comparison(self, medications: List[str], location: Dict[str, float]) -> Dict[str, Any]:
        """Compare drug prices across different options"""
        try:
            pricing_data = {}
            
            for medication in medications:
                brand_price = self._get_mock_price(medication)
                generic_price = brand_price * 0.7
                
                pricing_data[medication] = {
                    "brand_price": brand_price,
                    "generic_price": generic_price,
                    "savings_with_generic": brand_price - generic_price,
                    "percentage_savings": 30,
                    "pharmacy_comparison": [
                        {"pharmacy": "Apollo", "price": brand_price, "generic_price": generic_price},
                        {"pharmacy": "MedPlus", "price": brand_price * 0.95, "generic_price": generic_price * 0.9},
                        {"pharmacy": "1mg", "price": brand_price * 0.92, "generic_price": generic_price * 0.85}
                    ]
                }
            
            # Calculate total savings
            total_brand_cost = sum(pricing_data[med]["brand_price"] for med in medications)
            total_generic_cost = sum(pricing_data[med]["generic_price"] for med in medications)
            
            return {
                "individual_medications": pricing_data,
                "total_monthly_cost": {
                    "brand_total": total_brand_cost,
                    "generic_total": total_generic_cost,
                    "total_savings": total_brand_cost - total_generic_cost,
                    "percentage_savings": ((total_brand_cost - total_generic_cost) / total_brand_cost) * 100
                },
                "recommendations": [
                    "Consider generic alternatives to save money",
                    "Compare prices across different pharmacies"
                ]
            }
            
        except Exception as e:
            logger.error(f"Error calculating drug pricing: {str(e)}")
            return {"error": str(e)}
