import re
import json
from typing import Dict, List, Any, Optional
from PIL import Image
import io
import logging

# Add these imports for Granite model support
try:
    from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
    import torch
    GRANITE_AVAILABLE = True
except ImportError:
    GRANITE_AVAILABLE = False

logger = logging.getLogger(__name__)


class NLPService:
    def __init__(self):
        # Initialize Granite model from Hugging Face
        self.granite_model_name = "ibm-granite/granite-3.2-2b-instruct"  # Latest Granite model[11]
        self.granite_available = False
        
        # Try to load IBM Granite model
        if GRANITE_AVAILABLE:
            try:
                logger.info("Loading IBM Granite model from Hugging Face...")
                self.tokenizer = AutoTokenizer.from_pretrained(self.granite_model_name)
                
                # Check if CUDA is available for GPU acceleration
                device_map = "auto" if torch.cuda.is_available() else None
                torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32
                
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.granite_model_name,
                    torch_dtype=torch_dtype,
                    device_map=device_map,
                    trust_remote_code=True
                )
                
                # Create text generation pipeline for Granite[22]
                self.granite_pipeline = pipeline(
                    "text-generation",
                    model=self.model,
                    tokenizer=self.tokenizer,
                    max_new_tokens=512,
                    temperature=0.1,
                    do_sample=True,
                    return_full_text=False,
                    pad_token_id=self.tokenizer.eos_token_id
                )
                
                self.granite_available = True
                logger.info("IBM Granite model loaded successfully from Hugging Face!")
                
            except Exception as e:
                logger.error(f"Failed to load IBM Granite model: {str(e)}")
                self.granite_available = False
        else:
            logger.warning("Transformers or PyTorch not available, Granite model disabled")
        
        # Remove translator dependency for hackathon
        self.translator = None
        
        # Comprehensive medication extraction patterns (keep your existing patterns)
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
    
    async def extract_medications_with_granite(self, text: str) -> Dict[str, Any]:
        """Use IBM Granite model to intelligently extract medication information"""
        try:
            if not self.granite_available:
                # Fallback to regex-based extraction
                return await self._extract_with_regex(text)
            
            # Create a structured prompt for IBM Granite[6][16]
            granite_prompt = f"""You are a medical AI assistant specialized in extracting medication information.

Text: "{text}"

Please extract medication information and return it in JSON format:
{{
    "medications": [
        {{
            "name": "medication_name",
            "dosage": "amount_with_unit",
            "frequency": "how_often",
            "instructions": "additional_notes"
        }}
    ],
    "patient_info": {{
        "age": number_or_null,
        "weight": number_or_null,
        "gender": "male/female/null"
    }},
    "confidence": 0.0_to_1.0
}}

Return only valid JSON without additional text."""
            
            # Generate response using IBM Granite
            logger.info("Using IBM Granite model for medication extraction...")
            response = self.granite_pipeline(granite_prompt)
            granite_output = response[0]['generated_text'].strip()
            
            # Try to parse JSON from Granite's response
            try:
                # Find JSON in the response
                json_start = granite_output.find('{')
                json_end = granite_output.rfind('}') + 1
                
                if json_start != -1 and json_end != 0:
                    json_str = granite_output[json_start:json_end]
                    extracted_data = json.loads(json_str)
                    
                    # Enhance with confidence and method info
                    extracted_data.update({
                        "extraction_method": "granite_ai",
                        "model_used": self.granite_model_name,
                        "granite_confidence": extracted_data.get('confidence', 0.85)
                    })
                    
                    return extracted_data
                else:
                    # Fallback if JSON parsing fails
                    logger.warning("Could not parse JSON from Granite response, falling back to regex")
                    return await self._extract_with_regex(text)
                    
            except json.JSONDecodeError as e:
                logger.warning(f"Granite JSON parsing failed: {str(e)}, falling back to regex")
                return await self._extract_with_regex(text)
            
        except Exception as e:
            logger.error(f"Error with Granite extraction: {str(e)}")
            # Always fallback to regex-based extraction
            return await self._extract_with_regex(text)
    
    async def extract_medications_from_text(self, text: str, language: str = 'en') -> Dict[str, Any]:
        """Extract comprehensive medication information from text using IBM Granite + regex backup"""
        try:
            # Skip translation for hackathon - work with original text
            original_text = text
            processed_text = self._normalize_text(text)
            
            # Use IBM Granite model for intelligent extraction if available
            if self.granite_available:
                granite_result = await self.extract_medications_with_granite(processed_text)
                
                # If Granite extraction was successful, use it
                if granite_result.get("extraction_method") == "granite_ai":
                    granite_result.update({
                        "original_text": original_text,
                        "processed_text": processed_text,
                        "language_detected": language,
                        "status_message": self.multilingual_responses.get(language, self.multilingual_responses['en']),
                        "translation_available": False,
                        "granite_model_used": True
                    })
                    return granite_result
            
            # Fallback to regex-based extraction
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
                "translation_available": False,
                "extraction_method": "regex_fallback",
                "granite_model_used": self.granite_available
            }
            
        except Exception as e:
            logger.error(f"Error extracting medications from text: {str(e)}")
            return {
                "medications": [],
                "patient_info": {},
                "error": str(e),
                "extraction_confidence": 0.0,
                "granite_model_used": False
            }
    
    async def _extract_with_regex(self, text: str) -> Dict[str, Any]:
        """Fallback regex-based extraction"""
        medications = []
        
        # Extract medications using patterns
        for pattern in self.medication_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                med_info = self._parse_medication_match(match)
                if med_info:
                    medications.append(med_info)
        
        # Remove duplicates
        medications = self._deduplicate_medications(medications)
        
        # Extract patient information
        patient_info = self._extract_patient_info(text)
        
        return {
            "medications": medications,
            "patient_info": patient_info,
            "extraction_method": "regex_fallback",
            "extraction_confidence": self._calculate_extraction_confidence(medications, text)
        }
    
    # Keep all your existing helper methods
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
