import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"

APP_NAME = os.getenv("APP_NAME", "Dukan Shati")
ENV = os.getenv("ENV", "development")
DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "t")
PORT = int(os.getenv("PORT", "8000"))

DEFAULT_DEV_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def parse_cors_origins(raw_origins: str | None, env: str = "development") -> list[str]:
    """Parse and validate comma-separated CORS origins from environment configuration."""
    origins: list[str] = []
    if raw_origins:
        for item in raw_origins.split(","):
            cleaned = item.strip().rstrip("/")
            if not cleaned:
                continue
            if cleaned == "*":
                raise ValueError(
                    "Wildcard origin '*' is not permitted in CORS_ORIGINS when allow_credentials=True."
                )
            if cleaned not in origins:
                origins.append(cleaned)

    if not origins:
        if env.strip().lower() == "production":
            raise ValueError(
                "CORS_ORIGINS must be explicitly set when ENV=production."
            )
        return list(DEFAULT_DEV_CORS_ORIGINS)

    return origins


CORS_ORIGINS = parse_cors_origins(os.getenv("CORS_ORIGINS"), env=ENV)

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/dukan.db")

# Ensure SQLite data directory exists
if DATABASE_URL.startswith("sqlite"):
    db_path_str = DATABASE_URL.replace("sqlite:///", "")
    db_path = Path(db_path_str)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path_str
    db_path.parent.mkdir(parents=True, exist_ok=True)
