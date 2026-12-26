"""Settings read from the environment (.env in development)."""
import os

from dotenv import load_dotenv

load_dotenv()

FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "https://readmegenrator.vercel.app").split(",") if o.strip()]
RATE_LIMIT_PER_DAY = int(os.getenv("RATE_LIMIT_PER_DAY", "10"))

GITHUB_TOKEN = os.getenv("GITHUB_ACCESS_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
LLM_CACHE_DIR = os.getenv("LLM_CACHE_DIR", "/tmp/llm-cache")

# Free-tier prompts are small: keep the repo context well under the per-minute token limits.
MAX_FILES = int(os.getenv("MAX_FILES", "20"))
MAX_FILE_CHARS = int(os.getenv("MAX_FILE_CHARS", "12000"))
MAX_TOTAL_CHARS = int(os.getenv("MAX_TOTAL_CHARS", "30000"))

# GitHub App that opens README pull requests. The key is the PEM text or a path to it.
GITHUB_APP_ID = os.getenv("GITHUB_APP_ID", "")
GITHUB_APP_PRIVATE_KEY = os.getenv("GITHUB_APP_PRIVATE_KEY", "")
PR_ALLOWED_REPOS = {r.strip().lower() for r in os.getenv("PR_ALLOWED_REPOS", "").split(",") if r.strip()}
