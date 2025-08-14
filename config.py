import os
from dotenv import load_dotenv
import logging

load_dotenv()

class Settings:
    # API Keys
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY") 
    DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
    IBM_WATSON_API_KEY = os.getenv("IBM_WATSON_API_KEY")
    IBM_WATSON_URL = os.getenv("IBM_WATSON_URL")
    
    # Database
    CHROMA_PERSIST_DIRECTORY = "./chroma_db"
    
    # App Settings
    APP_NAME = "Multi-Agent Drug Advisory System"
    VERSION = "1.0.0"
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    
    def validate_required_keys(self):
        """Validate that required API keys are present"""
        required_keys = {
            "OPENAI_API_KEY": self.OPENAI_API_KEY,
            "GOOGLE_API_KEY": self.GOOGLE_API_KEY,
            "DEEPGRAM_API_KEY": self.DEEPGRAM_API_KEY
        }
        
        missing_keys = [key for key, value in required_keys.items() if not value]
        
        if missing_keys:
            logging.warning(f"Missing API keys: {', '.join(missing_keys)}")
            logging.info("Some features may not work without these keys")
        else:
            logging.info("All required API keys are configured")
        
        return len(missing_keys) == 0

settings = Settings()

# Validate configuration on import
if __name__ == "__main__":
    settings.validate_required_keys()
