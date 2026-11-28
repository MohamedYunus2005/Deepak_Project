"""
Battery Assembly Vision Inspection - Pydantic Schemas
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class DetectionBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    class_id: int
    class_name: str
    confidence: float


class DetectionResult(BaseModel):
    inspection_id: str
    timestamp: str
    input_file: str
    input_type: str  # "image" | "video" | "webcam" | "simulator"
    model_used: str
    model_status: str  # "battery_model" | "fallback_coco" | "simulator"
    total_detections: int
    class_counts: Dict[str, int]
    detections: List[DetectionBox]
    processing_time_ms: float
    fps: Optional[float] = None
    annotated_file: Optional[str] = None
    status: str  # "success" | "failed" | "partial"
    warning: Optional[str] = None


class VideoJobStatus(BaseModel):
    job_id: str
    status: str  # "queued" | "processing" | "completed" | "failed"
    progress: float  # 0.0 - 1.0
    frames_processed: int
    total_frames: int
    fps: Optional[float] = None
    result: Optional[DetectionResult] = None
    error: Optional[str] = None


class SimulatorScenario(BaseModel):
    scenario: str  # "normal" | "missing_component" | "rotated" | "wrong_sequence"
    seed: Optional[int] = None


class ModelInfo(BaseModel):
    name: str
    path: str
    status: str  # "loaded" | "unavailable" | "fallback"
    classes: List[str]
    description: str


class HistoryEntry(BaseModel):
    inspection_id: str
    timestamp: str
    input_file: str
    input_type: str
    model_used: str
    total_detections: int
    processing_time_ms: float
    status: str


class ReportSummary(BaseModel):
    total_inspections: int
    total_images: int
    total_videos: int
    total_detections: int
    class_distribution: Dict[str, int]
    average_processing_time_ms: float
    success_rate: float
