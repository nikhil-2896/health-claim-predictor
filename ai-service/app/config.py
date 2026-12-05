import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_FALLBACK_MODELS = [
    m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()
]
GEMINI_BASE_URL = os.getenv(
    "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
).strip()
LLM_MIN_INTERVAL_SECONDS = float(os.getenv("LLM_MIN_INTERVAL_SECONDS", "6"))
# Folder for cached LLM answers. Set LLM_CACHE_DIR= (empty) in .env to disable caching.
LLM_CACHE_DIR = os.getenv("LLM_CACHE_DIR", ".llm_cache").strip()
# Optional shared secret for X-API-Key header when the AI service is reachable beyond localhost.
AI_SERVICE_API_KEY = os.getenv("AI_SERVICE_API_KEY", "").strip()