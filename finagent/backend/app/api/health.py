"""
app/api/health.py
"""

from fastapi import APIRouter
from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "env": settings.app_env,
        "version": "1.0.0",
    }
