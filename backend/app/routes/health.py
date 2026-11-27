from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import HealthResponse
from app import config

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
@router.get("/api/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """
    Checks service status and verifies active SQLite database connectivity.
    """
    try:
        # Execute test query against SQLite
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connectivity check failed: {str(exc)}",
        )

    return HealthResponse(
        status="ok",
        database=db_status,
        app_name=config.APP_NAME,
        version="1.0.0",
        timestamp=datetime.utcnow().isoformat(),
    )
