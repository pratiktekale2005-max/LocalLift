from datetime import datetime, timezone
from fastapi import APIRouter

from app.core.config import get_settings
from app.core.database import check_database_health

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", summary="Check API and dependency health")
def read_health() -> dict:
    """Return service status, environment, database connectivity, and AI readiness."""
    settings = get_settings()
    db_health = check_database_health()
    return {
        "data": {
            "service": settings.APP_NAME,
            "status": "ok",
            "environment": settings.APP_ENV,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": db_health,
            "ai_provider": {
                "provider": settings.AI_PROVIDER,
                "configured": settings.ai_configured,
            },
            "storage_provider": settings.STORAGE_PROVIDER,
        }
    }
