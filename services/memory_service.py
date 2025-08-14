import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import hashlib

logger = logging.getLogger(__name__)

class MemoryService:
    def __init__(self):
        # In-memory storage for demo (use ChromaDB in production)
        self.consultations = {}
        self.patient_history = {}
        self.reminders = {}
        self.drug_interactions = {}
        
    async def store_consultation(self, patient_id: str, medications: List[Dict], analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Store consultation results"""
        try:
            consultation_id = str(uuid.uuid4())
            timestamp = datetime.now().isoformat()
            
            # Create consultation record
            consultation_record = {
                "consultation_id": consultation_id,
                "patient_id": patient_id,
                "timestamp": timestamp,
                "medications": medications,
                "analysis_results": analysis_results,
                "medication_count": len(medications)
            }
            
            # Store in consultations
            self.consultations[consultation_id] = consultation_record
            
            # Update patient history
            if patient_id not in self.patient_history:
                self.patient_history[patient_id] = []
            
            self.patient_history[patient_id].append({
                "consultation_id": consultation_id,
                "timestamp": timestamp,
                "medications": [med.get('name', '') for med in medications],
                "summary": f"Analysis of {len(medications)} medications"
            })
            
            return {
                "consultation_id": consultation_id,
                "stored_successfully": True,
                "timestamp": timestamp
            }
            
        except Exception as e:
            logger.error(f"Error storing consultation: {str(e)}")
            return {
                "consultation_id": None,
                "stored_successfully": False,
                "error": str(e)
            }
    
    async def get_patient_history(self, patient_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve patient's consultation history"""
        try:
            history = self.patient_history.get(patient_id, [])
            
            # Sort by timestamp (most recent first) and limit results
            sorted_history = sorted(history, key=lambda x: x['timestamp'], reverse=True)
            return sorted_history[:limit]
            
        except Exception as e:
            logger.error(f"Error retrieving patient history: {str(e)}")
            return []
    
    async def find_similar_cases(self, medications: List[str], patient_profile: Dict) -> List[Dict[str, Any]]:
        """Find similar patient cases for better recommendations"""
        try:
            similar_cases = []
            patient_age = patient_profile.get('age', 40)
            
            # Search through stored consultations
            for consultation_id, consultation in self.consultations.items():
                # Calculate similarity based on medications and age
                stored_meds = [med.get('name', '').lower() for med in consultation['medications']]
                input_meds = [med.lower() for med in medications]
                
                # Calculate medication overlap
                common_meds = set(stored_meds) & set(input_meds)
                similarity_score = len(common_meds) / max(len(stored_meds), len(input_meds), 1)
                
                # Age similarity factor
                stored_age = consultation.get('analysis_results', {}).get('patient_profile', {}).get('age', 40)
                age_similarity = 1 - abs(patient_age - stored_age) / 100
                
                # Combined similarity
                total_similarity = (similarity_score * 0.7) + (age_similarity * 0.3)
                
                if total_similarity > 0.3:  # Threshold for similarity
                    similar_cases.append({
                        "consultation_id": consultation_id,
                        "similarity_score": total_similarity,
                        "common_medications": list(common_meds),
                        "timestamp": consultation['timestamp']
                    })
            
            # Sort by similarity score
            similar_cases.sort(key=lambda x: x['similarity_score'], reverse=True)
            return similar_cases[:5]
            
        except Exception as e:
            logger.error(f"Error finding similar cases: {str(e)}")
            return []
    
    async def store_drug_interaction(self, drug1: str, drug2: str, interaction_data: Dict) -> bool:
        """Store drug interaction information"""
        try:
            interaction_key = tuple(sorted([drug1.lower(), drug2.lower()]))
            
            self.drug_interactions[interaction_key] = {
                **interaction_data,
                "timestamp": datetime.now().isoformat(),
                "drug1": drug1,
                "drug2": drug2
            }
            
            return True
            
        except Exception as e:
            logger.error(f"Error storing drug interaction: {str(e)}")
            return False
    
    async def get_stored_interactions(self, medications: List[str]) -> List[Dict[str, Any]]:
        """Get previously stored interaction data"""
        try:
            interactions = []
            
            # Check each pair of medications
            for i, drug1 in enumerate(medications):
                for drug2 in medications[i+1:]:
                    interaction_key = tuple(sorted([drug1.lower(), drug2.lower()]))
                    
                    if interaction_key in self.drug_interactions:
                        interaction_data = self.drug_interactions[interaction_key]
                        interactions.append({
                            "drug1": interaction_data['drug1'],
                            "drug2": interaction_data['drug2'],
                            "severity": interaction_data.get('severity'),
                            "mechanism": interaction_data.get('mechanism'),
                            "stored_timestamp": interaction_data.get('timestamp')
                        })
            
            return interactions
            
        except Exception as e:
            logger.error(f"Error retrieving stored interactions: {str(e)}")
            return []
    
    async def create_reminder_schedule(self, patient_id: str, medications: List[Dict], preferences: Dict = None) -> Dict[str, Any]:
        """Create optimized medication reminder schedule"""
        try:
            preferences = preferences or {}
            
            # Default preferences
            wake_time = preferences.get('wake_time', '07:00')
            sleep_time = preferences.get('sleep_time', '22:00')
            meal_times = preferences.get('meal_times', ['08:00', '13:00', '19:00'])
            
            schedule = {
                "patient_id": patient_id,
                "created_at": datetime.now().isoformat(),
                "reminders": []
            }
            
            for med in medications:
                med_name = med.get('name', '')
                frequency = med.get('frequency', 'once daily')
                dosage = med.get('dosage', '')
                
                # Calculate reminder times based on frequency
                reminder_times = self._calculate_reminder_times(frequency, wake_time, sleep_time, meal_times)
                
                for time in reminder_times:
                    schedule["reminders"].append({
                        "medication": med_name,
                        "dosage": dosage,
                        "time": time,
                        "instructions": f"Take {dosage} of {med_name}",
                        "enabled": True
                    })
            
            # Store schedule
            schedule_id = f"{patient_id}_schedule_{datetime.now().strftime('%Y%m%d')}"
            self.reminders[schedule_id] = schedule
            
            return schedule
            
        except Exception as e:
            logger.error(f"Error creating reminder schedule: {str(e)}")
            return {"error": str(e)}
    
    def _calculate_reminder_times(self, frequency_str: str, wake_time: str, sleep_time: str, meal_times: List[str]) -> List[str]:
        """Calculate optimal reminder times based on frequency"""
        try:
            frequency_lower = frequency_str.lower()
            
            if 'once' in frequency_lower or frequency_lower == 'daily':
                return [wake_time]
            elif 'twice' in frequency_lower:
                return [wake_time, "18:00"]
            elif 'three times' in frequency_lower:
                return meal_times
            elif 'four times' in frequency_lower:
                return ["07:00", "13:00", "19:00", "01:00"]
            else:
                return [wake_time]  # Default
                
        except Exception as e:
            logger.error(f"Error calculating reminder times: {str(e)}")
            return [wake_time]
    
    async def get_patient_reminders(self, patient_id: str) -> Dict[str, Any]:
        """Get current reminder schedule for patient"""
        try:
            # Find the most recent schedule for patient
            patient_schedules = {k: v for k, v in self.reminders.items() if v.get('patient_id') == patient_id}
            
            if patient_schedules:
                # Get most recent schedule
                latest_schedule = max(patient_schedules.values(), key=lambda x: x['created_at'])
                return {
                    "patient_id": patient_id,
                    "schedule_found": True,
                    "schedule": latest_schedule,
                    "reminder_count": len(latest_schedule.get('reminders', []))
                }
            
            return {
                "patient_id": patient_id,
                "schedule_found": False
            }
            
        except Exception as e:
            logger.error(f"Error getting patient reminders: {str(e)}")
            return {"error": str(e)}
    
    async def cleanup_old_data(self, days_to_keep: int = 90):
        """Clean up old consultation data"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            cleaned_count = 0
            
            # Clean up old consultations
            consultations_to_remove = []
            for consultation_id, consultation in self.consultations.items():
                consultation_date = datetime.fromisoformat(consultation['timestamp'])
                if consultation_date < cutoff_date:
                    consultations_to_remove.append(consultation_id)
            
            for consultation_id in consultations_to_remove:
                del self.consultations[consultation_id]
                cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} old consultations")
            
            return {
                "cleanup_successful": True,
                "records_cleaned": cleaned_count,
                "cutoff_date": cutoff_date.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error during cleanup: {str(e)}")
            return {"error": str(e)}
