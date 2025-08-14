import re
import json
from typing import Dict, List, Any, Optional
from PIL import Image
import io
import logging

logger = logging.getLogger(__name__)

class NLPService:
    def __init__(self):
        # Remove translator dependency for hackathon
        self.translator = None
        
        # Comprehensive medication extraction patterns
        self.medication_patterns = [
            # Standard format: Drug name + dosage + unit + frequency
            r'(\w+(?:\s+\w+)*)\s+(\d+(?:\.\d+)?)\s*(mg|g|ml|mcg|µg|units?|iu|cc)\s*(?:(\d+)\s*times?\s*(?:per\s+)?(?:day|daily|week|weekly|month|monthly))',
            
            # With "every X hours" format
            r'(\w+(?:\s+\w+)*)\s+(\d+(?:\.\d+)?)\s*(mg|g|ml|mcg|µg|units?|iu|cc)\s*every\s+(\d+)\s*hours?',
            
            # Simple dosage format
            r'(\w+(?:\s+\w+)*)\s*[-–]\s*(\d+(?:\.\d+)?)\s*(mg|g|ml|mcg|µg|units?|iu|cc)',
            
            # Tablet/capsule format
            r'(\w+(?:\s+\w+)*)\s+(\d+)\s*(tablet|capsule|cap|tab)s?\s*(?:(\d+)\s*times?\s*(?:per\s+)?(?:day|daily))?'
        ]
        
        # Common medical abbreviations
        self.medical_abbreviations = {
            'bid': 'twice daily',
            'tid': 'three times daily', 
            'qid': 'four times daily',
            'qd': 'once daily',
            'od': 'once daily',
            'prn': 'as needed'
        }
        
        # Multilingual responses (pre-defined for demo)
        self.multilingual_responses = {
            'en': "Medication analysis completed successfully",
            'hi': "दवा विश्लेषण सफलतापूर्वक पूरा हुआ",
            'ta': "மருந்து பகுப்பாய்வு வெற்றிகரமாக முடிந்தது",
            'te': "మందుల విశ్లేషణ విజయవంతంగా పూర్తయింది",
            'ml': "മരുന്ന് വിശകലനം വിജയകരമായി പൂർത്തിയായി"
        }
    
    async def extract_medications_from_text(self, text: str, language: str = 'en') -> Dict[str, Any]:
        """Extract comprehensive medication information from text"""
        try:
            # Skip translation for hackathon - work with original text
            original_text = text
            processed_text = self._normalize_text(text)
            
            medications = []
            
            # Extract medications using patterns
            for pattern in self.medication_patterns:
                matches = re.finditer(pattern, processed_text, re.IGNORECASE)
                for match in matches:
                    med_info = self._parse_medication_match(match)
                    if med_info:
                        medications.append(med_info)
            
            # Remove duplicates
            medications = self._deduplicate_medications(medications)
            
            # Extract patient information
            patient_info = self._extract_patient_info(processed_text)
            
            # Add simple multilingual support
            response_message = self.multilingual_responses.get(language, self.multilingual_responses['en'])
            
            return {
                "medications": medications,
                "patient_info": patient_info,
                "original_text": original_text,
                "processed_text": processed_text,
                "language_detected": language,
                "extraction_confidence": self._calculate_extraction_confidence(medications, processed_text),
                "status_message": response_message,
                "translation_available": False  # Indicate translation is disabled
            }
            
        except Exception as e:
            logger.error(f"Error extracting medications from text: {str(e)}")
            return {
                "medications": [],
                "patient_info": {},
                "error": str(e),
                "extraction_confidence": 0.0
            }
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for better extraction"""
        # Replace common abbreviations
        for abbr, full_form in self.medical_abbreviations.items():
            text = re.sub(r'\b' + abbr + r'\b', full_form, text, flags=re.IGNORECASE)
        
        # Clean up spacing
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def _parse_medication_match(self, match) -> Optional[Dict[str, Any]]:
        """Parse medication information from regex match"""
        try:
            groups = match.groups()
            med_name = groups[0].strip().title()
            
            # Skip if not a likely medication name
            if len(med_name) < 3:
                return None
            
            dosage = groups[1] if len(groups) > 1 else None
            unit = groups[2] if len(groups) > 2 else None
            frequency = groups[3] if len(groups) > 3 else "As prescribed"
            
            # Build dosage string
            dosage_str = f"{dosage}{unit}" if dosage and unit else str(dosage) if dosage else ""
            
            return {
                "name": med_name,
                "dosage": dosage_str,
                "frequency": frequency or "As prescribed",
                "instructions": match.group(0),
                "confidence": 0.8
            }
            
        except Exception as e:
            logger.error(f"Error parsing medication match: {str(e)}")
            return None
    
    def _deduplicate_medications(self, medications: List[Dict]) -> List[Dict]:
        """Remove duplicate medications"""
        unique_meds = {}
        for med in medications:
            name = med.get('name', '').lower()
            if name not in unique_meds:
                unique_meds[name] = med
        return list(unique_meds.values())
    
    def _extract_patient_info(self, text: str) -> Dict[str, Any]:
        """Extract patient demographic information"""
        patient_info = {}
        
        # Age patterns
        age_match = re.search(r'(?:age|aged?)\s*:?\s*(\d+)', text, re.IGNORECASE)
        if age_match:
            patient_info['age'] = int(age_match.group(1))
        
        # Weight patterns
        weight_match = re.search(r'(?:weight|wt\.?)\s*:?\s*(\d+(?:\.\d+)?)\s*(?:kg|kilograms?)', text, re.IGNORECASE)
        if weight_match:
            patient_info['weight'] = float(weight_match.group(1))
        
        return patient_info
    
    def _calculate_extraction_confidence(self, medications: List[Dict], text: str) -> float:
        """Calculate confidence score for extraction"""
        if not medications:
            return 0.0
        
        base_confidence = 0.6
        med_count_factor = min(len(medications) * 0.1, 0.3)
        text_quality = 0.1 if len(text) > 50 else 0.05
        
        return min(base_confidence + med_count_factor + text_quality, 1.0)
    
    async def extract_text_from_image(self, image_data: bytes) -> str:
        """Extract text from prescription image"""
        try:
            # Mock OCR for hackathon demo
            mock_text = "Sample prescription: Metformin 500mg twice daily with meals, Lisinopril 10mg once daily. Patient: Age 45, Weight 70kg"
            return mock_text
        except Exception as e:
            logger.error(f"Error extracting text from image: {str(e)}")
            return "Mock prescription text for demo"
    
    async def translate_text(self, text: str, target_language: str) -> Dict[str, str]:
        """Mock translation for demo (translation service disabled for hackathon)"""
        return {
            "translated_text": text,
            "source_language": "en", 
            "target_language": target_language,
            "confidence": 0.5,
            "note": "Translation temporarily disabled for hackathon demo"
        }
