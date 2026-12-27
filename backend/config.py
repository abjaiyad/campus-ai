"""Local configuration for the Campus AI API."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FAQ_PATH = PROJECT_ROOT / "data" / "faqs.json"
FRONTEND_RELEASE_VERSION = "V1.5"
ENGINE_VERSION = "V1.4.1"

DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
)
