"""
Battery Assembly Vision - Health Check API
"""
from fastapi import APIRouter
from datetime import datetime
import sys

from ..detection.model_loader import get_model_loader

router = APIRouter()


@router.get("/health")
async def health_check():
    loader = get_model_loader()
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "python_version": sys.version.split()[0],
        "model_status": loader.model_type,
        "model_loaded": loader.is_loaded,
        "service": "Battery Assembly Vision Inspection API v1.0",
        "project_id": "PRJ-202611-CSE-001",
    }
