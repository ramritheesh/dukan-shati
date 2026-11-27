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

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/dukan.db")

# Ensure SQLite data directory exists
if DATABASE_URL.startswith("sqlite"):
    db_path_str = DATABASE_URL.replace("sqlite:///", "")
    db_path = Path(db_path_str)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path_str
    db_path.parent.mkdir(parents=True, exist_ok=True)
