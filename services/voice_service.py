import base64
import asyncio
import logging
from typing import Dict, Any, Optional
import tempfile
import os

logger = logging.getLogger(__name__)

class VoiceService:
    def __init__(self):
        # Language configuration for multilingual support
        self.supported_languages = {
            'english': 'en-US',
            'hindi': 'hi-IN',
            'tamil': 'ta-IN',
            'telugu': 'te-IN',
            'malayalam': 'ml-IN',
            'en': 'en-US',
            'hi': 'hi-IN',
            'ta': 'ta-IN',
            'te': 'te-IN',
            'ml': 'ml-IN'
        }
        
        # TTS voice configurations
        self.tts_voices = {
            'en-US': {'voice': 'en-US-AriaNeural', 'style': 'friendly'},
            'hi-IN': {'voice': 'hi-IN-SwaraNeural', 'style': 'friendly'},
            'ta-IN': {'voice': 'ta-IN-PallaviNeural', 'style': 'friendly'},
            'te-IN': {'voice': 'te-IN-ShrutiNeural', 'style': 'friendly'},
            'ml-IN': {'voice': 'ml-IN-SobhanaNeural', 'style': 'friendly'}
        }
    
    async def speech_to_text(self, audio_data: str, language: str = 'en') -> Dict[str, Any]:
        """Convert speech to text"""
        try:
            # Decode base64 audio data
            audio_bytes = base64.b64decode(audio_data)
            lang_code = self.supported_languages.get(language.lower(), 'en-US')
            
            # For hackathon demo, return mock transcription
            # In production, integrate with Deepgram, Google Speech-to-Text, etc.
            mock_responses = {
                'en-US': "I am taking Metformin 500mg twice daily and Lisinopril 10mg once daily. I am 45 years old and weigh 70 kilograms.",
                'hi-IN': "मैं मेटफॉर्मिन 500mg दिन में दो बार और लिसिनोप्रिल 10mg दिन में एक बार ले रहा हूं।",
                'ta-IN': "நான் மெட்ஃபார்மின் 500mg தினம் இரண்டு முறை மற்றும் லிசினோப்ரில் 10mg தினம் ஒரு முறை எடுத்துக்கொள்கிறேன்।",
                'te-IN': "నేను మెట్‌ఫార్మిన్ 500mg రోజుకు రెండుసార్లు మరియు లిసినోప్రిల్ 10mg రోజుకు ఒకసారి తీసుకుంటున్నాను।",
                'ml-IN': "ഞാൻ മെറ്റ്ഫോർമിൻ 500mg ദിവസത്തിൽ രണ്ടുതവണയും ലിസിനോപ്രിൽ 10mg ദിവസത്തിൽ ഒരിക്കലും എടുക്കുന്നു।"
            }
            
            transcript = mock_responses.get(lang_code, mock_responses['en-US'])
            
            # Simulate processing delay
            await asyncio.sleep(1)
            
            return {
                "transcribed_text": transcript,
                "confidence": 0.85,
                "language": lang_code,
                "word_count": len(transcript.split()),
                "processing_time": 1.0,
                "method": "mock_stt"
            }
            
        except Exception as e:
            logger.error(f"Error in speech to text conversion: {str(e)}")
            return {
                "transcribed_text": "",
                "confidence": 0.0,
                "language": language,
                "error": str(e)
            }
    
    async def text_to_speech(self, text: str, language: str = 'en', voice_speed: float = 1.0) -> Dict[str, Any]:
        """Convert text to speech"""
        try:
            lang_code = self.supported_languages.get(language.lower(), 'en-US')
            voice_config = self.tts_voices.get(lang_code, self.tts_voices['en-US'])
            
            # For demo purposes, return mock audio data
            # In production, integrate with Azure Speech Service, Google TTS, etc.
            mock_audio = f"MOCK_AUDIO_DATA_{lang_code}_{len(text)}_{voice_speed}"
            audio_data = base64.b64encode(mock_audio.encode()).decode()
            
            # Simulate processing delay
            await asyncio.sleep(0.5)
            
            return {
                "audio_data": audio_data,
                "language": lang_code,
                "voice": voice_config['voice'],
                "duration_seconds": len(text) * 0.1,
                "text_length": len(text),
                "success": True,
                "method": "mock_tts"
            }
            
        except Exception as e:
            logger.error(f"Error in text to speech conversion: {str(e)}")
            return {
                "audio_data": "",
                "language": language,
                "success": False,
                "error": str(e)
            }
    
    async def detect_language(self, audio_data: str) -> Dict[str, Any]:
        """Detect language from audio input"""
        try:
            # Mock language detection for demo
            await asyncio.sleep(0.5)
            
            return {
                "detected_language": "en-US",
                "confidence": 0.85,
                "supported": True,
                "alternatives": ["hi-IN", "ta-IN"],
                "method": "mock_detection"
            }
                
        except Exception as e:
            logger.error(f"Error in language detection: {str(e)}")
            return {
                "detected_language": "en-US",
                "confidence": 0.5,
                "error": str(e)
            }
    
    async def create_voice_reminder(self, reminder_text: str, language: str, patient_name: str = None) -> Dict[str, Any]:
        """Create personalized voice reminder for medication"""
        try:
            # Personalize reminder text
            greetings = {
                'en-US': "Hello",
                'hi-IN': "नमस्ते",
                'ta-IN': "வணக்கம்",
                'te-IN': "నమస్కారం",
                'ml-IN': "നമസ്കാരം"
            }
            
            lang_code = self.supported_languages.get(language.lower(), 'en-US')
            greeting = greetings.get(lang_code, "Hello")
            
            if patient_name:
                final_text = f"{greeting} {patient_name}, {reminder_text}"
            else:
                final_text = f"{greeting}, {reminder_text}"
            
            # Generate audio
            audio_result = await self.text_to_speech(final_text, language)
            
            return {
                "reminder_text": final_text,
                "audio_data": audio_result.get("audio_data"),
                "language": lang_code,
                "duration": audio_result.get("duration_seconds", 0),
                "success": audio_result.get("success", False)
            }
            
        except Exception as e:
            logger.error(f"Error creating voice reminder: {str(e)}")
            return {
                "reminder_text": reminder_text,
                "success": False,
                "error": str(e)
            }
