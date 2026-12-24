"""Environment-driven configuration for RetailMind AI."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    BASE_DIR = BASE_DIR
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    PORT = int(os.getenv("PORT", "5000"))
    JWT_SECRET = os.getenv("JWT_SECRET", "retailmind-ai-dev-secret-change-in-production-2026")
    JWT_EXPIRY_HOURS = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
    READONLY_DATABASE_URL = os.getenv("READONLY_DATABASE_URL", "").strip()
    SQLITE_PATH = str(BASE_DIR / os.getenv("SQLITE_PATH", "database/retailmind_local.db"))
    ALLOW_SQLITE_FALLBACK = os.getenv("ALLOW_SQLITE_FALLBACK", "true").lower() in ("1", "true", "yes")

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

    AI_SQL_TIMEOUT_MS = int(os.getenv("AI_SQL_TIMEOUT_MS", "5000"))
    AI_SQL_MAX_ROWS = int(os.getenv("AI_SQL_MAX_ROWS", "200"))

    MODELS_DIR = BASE_DIR / "models"
    FRONTEND_DIR = BASE_DIR / "frontend"
    DATABASE_DIR = BASE_DIR / "database"

    @classmethod
    def gemini_configured(cls) -> bool:
        return bool(cls.GEMINI_API_KEY and not cls.GEMINI_API_KEY.startswith("your-"))
