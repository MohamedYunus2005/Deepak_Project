"""
Battery Assembly Vision Inspection System
Main FastAPI Application

Project ID: PRJ-202611-CSE-001
"""
import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize model on startup."""
    logger.info("=" * 60)
    logger.info("Battery Assembly Vision Inspection System Starting...")
    logger.info("Project ID: PRJ-202611-CSE-001")
    logger.info("=" * 60)

    # Initialize model
    from .detection.model_loader import initialize_model
    success, msg = initialize_model()
    if success:
        logger.info(f"✅ Model: {msg}")
    else:
        logger.warning(f"⚠️  Model: {msg}")

    logger.info("✅ Application ready. Navigate to http://localhost:8000")
    yield
    logger.info("Shutting down Battery Assembly Vision Inspection System...")


# Create FastAPI app
app = FastAPI(
    title="Battery Assembly Vision Inspection API",
    description="AI-powered computer vision system for battery assembly inspection",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
from .api.health import router as health_router
from .api.media import router as media_router
from .api.history import router as history_router
from .api.reports import router as reports_router
from .api.simulator import router as simulator_router

app.include_router(health_router, prefix="/api")
app.include_router(media_router, prefix="/api")
app.include_router(history_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(simulator_router, prefix="/api")

# Serve static frontend files
if FRONTEND_DIR.exists():
    # Mount static assets
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    async def serve_frontend():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{path:path}")
    async def serve_spa(path: str):
        """Serve SPA - fall back to index.html for client-side routing."""
        file_path = FRONTEND_DIR / path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))

else:
    @app.get("/")
    async def root():
        return {
            "message": "Battery Assembly Vision Inspection API",
            "docs": "/docs",
            "health": "/api/health",
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )
