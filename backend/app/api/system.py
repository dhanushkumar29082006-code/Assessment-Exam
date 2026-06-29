from fastapi import APIRouter, Depends
from ..api.deps import require_role
from ..core.config import settings

router = APIRouter()


@router.get("/status")
def system_status(user=Depends(require_role("ADMIN"))):
    warnings = settings.validation_warnings()
    return {
        "status": "demo_mode" if warnings else "ready",
        "demo_mode": bool(warnings),
        "warnings": warnings,
        "cors_origins": settings.CORS_ORIGINS,
        "supabase_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_KEY),
        "database_configured": bool(settings.DATABASE_URL and "user:password@db.host" not in settings.DATABASE_URL),
        "openai_configured": bool(settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("sk-...")),
    }
