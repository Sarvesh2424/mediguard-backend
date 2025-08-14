from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
import openai
from config import settings
import logging

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    def __init__(self, name: str, expertise: str, personality: str):
        self.name = name
        self.expertise = expertise
        self.personality = personality
        
        # Initialize OpenAI client if API key is available
        if settings.OPENAI_API_KEY:
            self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            self.openai_available = True
        else:
            self.client = None
            self.openai_available = False
            logger.warning(f"{name}: OpenAI API key not available, using mock responses")
        
    @abstractmethod
    def get_system_prompt(self) -> str:
        pass
    
    @abstractmethod
    def get_mock_response(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        """Mock response for when OpenAI API is not available"""
        pass
    
    async def generate_response(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        if self.openai_available:
            try:
                return await self._openai_response(user_input, context)
            except Exception as e:
                logger.error(f"{self.name} OpenAI error: {str(e)}, falling back to mock")
                return self.get_mock_response(user_input, context)
        else:
            return self.get_mock_response(user_input, context)
    
    async def _openai_response(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        system_prompt = self.get_system_prompt()
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        
        if context:
            context_str = f"Additional context: {context}"
            messages.insert(-1, {"role": "system", "content": context_str})
        
        response = self.client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.3,
            max_tokens=1500
        )
        
        return {
            "response": response.choices[0].message.content,
            "agent": self.name,
            "confidence": 0.85,
            "method": "openai"
        }
