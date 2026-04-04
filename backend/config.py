import os
import ast
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration management."""
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Limits
    MAX_FILES = int(os.getenv("MAX_FILES", 20))
    MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 50485760))
    MAX_TOTAL_SIZE = int(os.getenv("MAX_TOTAL_SIZE", 92428800))

    # APIs
    GITHUB_TOKEN = os.getenv("GITHUB_ACCESS_TOKEN")
    GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY")

    # Models List Loading
    try:
        val = os.getenv("AVAILABLE_MODELS", "{}")
        AVAILABLE_MODELS = ast.literal_eval(val) if val else {}
    except Exception as e:
        logging.error(f"Failed to parse AVAILABLE_MODELS: {e}")
        AVAILABLE_MODELS = {}

    @classmethod
    def get_template(cls) -> str:
        try:
            with open('template.txt', 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logging.error(f"Error reading template.txt: {e}")
            return ""
