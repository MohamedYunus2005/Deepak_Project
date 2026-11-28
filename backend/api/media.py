"""
Battery Assembly Vision - Media (Image/Video) API
"""
import os
import uuid
import csv
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
import aiofiles

from ..detection.detector import run_image_detection
from ..detection.video_processor import create_video_job, get_job, stop_job
from ..detection.model_loader import get_model_loader
from ..services import history_service

logger = logging.getLogger(__name__)
router = APIRouter()

UPLOADS_DIR = Path(__file__).parent.parent.parent / "uploads"
OUTPUTS_DIR = Path(__file__).parent.parent.parent / "outputs"
REPORTS_DIR = Path(__file__).parent.parent.parent / "reports"

UPLOADS_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ALLOWED_VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv"}
MAX_FILE_SIZE_MB = 100


def _validate_file(filename: str, allowed_exts: set) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. Allowed: {', '.join(allowed_exts)}"
        )
    return ext


@router.get("/models")
async def list_models():
    loader = get_model_loader()
    return {
        "models": [
            {
                "name": loader.model_path or "none",
                "status": loader.model_type,
                "is_battery_model": loader.is_battery_model,
                "classes": loader.classes[:20],  # first 20 for display
                "total_classes": len(loader.classes),
                "warning": loader.warning_message,
                "status_label": loader.status_label,
            }
        ]
    }


@router.post("/v1/media/image")
async def inspect_image(
    file: UploadFile = File(...),
    confidence: float = Form(0.25),
    background_tasks: BackgroundTasks = None,
):
    _validate_file(file.filename, ALLOWED_IMAGE_EXTS)

    # Save upload
    ext = Path(file.filename).suffix.lower()
    upload_id = uuid.uuid4().hex[:8]
    upload_filename = f"upload_{upload_id}{ext}"
    upload_path = UPLOADS_DIR / upload_filename

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File too large. Max {MAX_FILE_SIZE_MB}MB.")

    async with aiofiles.open(str(upload_path), "wb") as f:
        await f.write(contents)

    # Run detection
    output_filename = f"annotated_{upload_id}.jpg"
    result = run_image_detection(
        str(upload_path),
        confidence_threshold=max(0.01, min(0.99, confidence)),
        output_filename=output_filename,
    )

    # Save to history
    loader = get_model_loader()
    # Build result_data WITHOUT inspection_id first (it doesn't exist yet)
    result_data_for_history = {**result, "input_file": file.filename}
    inspection_id = history_service.add_entry(
        input_file=file.filename,
        input_type="image",
        model_used=loader.model_path or "none",
        total_detections=result.get("total_detections", 0),
        processing_time_ms=result.get("processing_time_ms", 0),
        status=result.get("status", "failed"),
        class_counts=result.get("class_counts", {}),
        annotated_file=result.get("annotated_file"),
        result_data=result_data_for_history,
    )

    # Generate exports
    _export_results(inspection_id, result)

    return JSONResponse({
        "inspection_id": inspection_id,
        "timestamp": datetime.now().isoformat(),
        "input_file": file.filename,
        **result,
        "annotated_url": f"/api/v1/outputs/{result.get('annotated_file', '')}" if result.get("annotated_file") else None,
        "json_export_url": f"/api/v1/exports/{inspection_id}.json",
        "csv_export_url": f"/api/v1/exports/{inspection_id}.csv",
    })


@router.post("/v1/media/video")
async def inspect_video(
    file: UploadFile = File(...),
    frame_interval: int = Form(5),
    confidence: float = Form(0.25),
):
    _validate_file(file.filename, ALLOWED_VIDEO_EXTS)

    ext = Path(file.filename).suffix.lower()
    upload_id = uuid.uuid4().hex[:8]
    upload_filename = f"upload_{upload_id}{ext}"
    upload_path = UPLOADS_DIR / upload_filename

    # Stream file to disk
    async with aiofiles.open(str(upload_path), "wb") as f:
        while chunk := await file.read(1024 * 1024):  # 1MB chunks
            await f.write(chunk)

    # Start async video job
    job_id = create_video_job(
        str(upload_path),
        frame_interval=max(1, min(30, frame_interval)),
        confidence=max(0.01, min(0.99, confidence)),
    )

    return JSONResponse({
        "job_id": job_id,
        "status": "queued",
        "message": f"Video processing started. Poll /api/v1/media/jobs/{job_id} for status.",
        "input_file": file.filename,
    })


@router.get("/v1/media/jobs/{job_id}")
async def get_job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    result = job.to_dict()

    # If completed, add download URL
    if job.status == "completed" and job.output_path:
        result["annotated_video_url"] = f"/api/v1/outputs/{job.output_path}"

        # Save to history if not already done
        if not hasattr(job, "_history_saved"):
            loader = get_model_loader()
            inspection_id = history_service.add_entry(
                input_file=f"video_{job_id[:8]}",
                input_type="video",
                model_used=loader.model_path or "none",
                total_detections=job.total_detections,
                processing_time_ms=job.processing_time_ms,
                status="success",
                class_counts=job.class_counts,
                annotated_file=job.output_path,
            )
            job._history_saved = True
            result["inspection_id"] = inspection_id

    return JSONResponse(result)


@router.post("/v1/media/jobs/{job_id}/stop")
async def stop_video_job(job_id: str):
    if stop_job(job_id):
        return {"message": "Job stop requested"}
    raise HTTPException(status_code=404, detail="Job not found")


@router.get("/v1/outputs/{filename}")
async def get_output_file(filename: str):
    # Security: only allow simple filenames
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = OUTPUTS_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Output file not found")
    return FileResponse(str(path))


@router.get("/v1/exports/{filename}")
async def get_export_file(filename: str):
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = REPORTS_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Export file not found")
    return FileResponse(str(path))


def _export_results(inspection_id: str, result: dict):
    """Export detection results as JSON and CSV."""
    try:
        # JSON export
        json_path = REPORTS_DIR / f"{inspection_id}.json"
        with open(json_path, "w") as f:
            json.dump(result, f, indent=2, default=str)

        # CSV export
        csv_path = REPORTS_DIR / f"{inspection_id}.csv"
        detections = result.get("detections", [])
        if detections:
            with open(csv_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["class_name", "confidence", "x1", "y1", "x2", "y2"])
                writer.writeheader()
                for det in detections:
                    writer.writerow({
                        "class_name": det.get("class_name", ""),
                        "confidence": f"{det.get('confidence', 0):.4f}",
                        "x1": f"{det.get('x1', 0):.1f}",
                        "y1": f"{det.get('y1', 0):.1f}",
                        "x2": f"{det.get('x2', 0):.1f}",
                        "y2": f"{det.get('y2', 0):.1f}",
                    })
        else:
            # Write empty CSV with headers
            with open(csv_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["class_name", "confidence", "x1", "y1", "x2", "y2"])
                writer.writeheader()
    except Exception as e:
        logger.warning(f"Export failed: {e}")
