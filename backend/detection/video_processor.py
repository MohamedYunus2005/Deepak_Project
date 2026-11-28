"""
Battery Assembly Vision - Video Processor
Processes videos frame-by-frame without loading entire file into RAM.
"""
import cv2
import uuid
import time
import logging
import threading
from pathlib import Path
from typing import Dict, Optional, Callable

from .detector import _draw_detections, _remap_class_name
from .model_loader import get_model_loader

logger = logging.getLogger(__name__)

OUTPUTS_DIR = Path(__file__).parent.parent.parent / "outputs"


class VideoProcessingJob:
    """Tracks the state of a video processing job."""

    def __init__(self, job_id: str, input_path: str, frame_interval: int = 1, confidence: float = 0.25):
        self.job_id = job_id
        self.input_path = input_path
        self.frame_interval = frame_interval
        self.confidence = confidence
        self.status = "queued"
        self.progress = 0.0
        self.frames_processed = 0
        self.total_frames = 0
        self.fps_measured = 0.0
        self.output_path: Optional[str] = None
        self.all_detections = []
        self.class_counts: Dict[str, int] = {}
        self.total_detections = 0
        self.processing_time_ms = 0.0
        self.error: Optional[str] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def start(self):
        self._thread = threading.Thread(target=self._process, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def _process(self):
        self.status = "processing"
        t_start = time.perf_counter()

        loader = get_model_loader()
        if not loader.is_loaded:
            self.status = "failed"
            self.error = "No model loaded"
            return

        cap = cv2.VideoCapture(self.input_path)
        if not cap.isOpened():
            self.status = "failed"
            self.error = "Cannot open video file"
            return

        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        in_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        in_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        in_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Output video writer
        out_filename = f"annotated_video_{self.job_id[:8]}.mp4"
        out_path = OUTPUTS_DIR / out_filename
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_path), fourcc, in_fps / max(1, self.frame_interval), (in_w, in_h))

        frame_idx = 0
        frame_detections = []

        try:
            while not self._stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % self.frame_interval == 0:
                    # Run detection
                    results = loader.model(frame, conf=self.confidence, verbose=False)
                    dets = []

                    for result in results:
                        if result.boxes is None:
                            continue
                        boxes = result.boxes.xyxy.cpu().numpy()
                        confs = result.boxes.conf.cpu().numpy()
                        cls_ids = result.boxes.cls.cpu().numpy().astype(int)

                        for box, conf, cls_id in zip(boxes, confs, cls_ids):
                            x1, y1, x2, y2 = box.tolist()
                            raw_name = loader.model.names.get(cls_id, f"class_{cls_id}")
                            display_name = _remap_class_name(raw_name, loader.is_battery_model)
                            det = {
                                "frame": frame_idx,
                                "x1": float(x1), "y1": float(y1),
                                "x2": float(x2), "y2": float(y2),
                                "class_id": int(cls_id),
                                "class_name": display_name,
                                "confidence": float(conf),
                            }
                            dets.append(det)
                            self.class_counts[display_name] = self.class_counts.get(display_name, 0) + 1

                    self.all_detections.extend(dets)
                    self.total_detections += len(dets)
                    frame_detections = dets

                    annotated_frame = _draw_detections(frame, frame_detections, loader.is_battery_model)
                    writer.write(annotated_frame)
                    self.frames_processed += 1

                frame_idx += 1
                if self.total_frames > 0:
                    self.progress = frame_idx / self.total_frames

        finally:
            cap.release()
            writer.release()

        t_end = time.perf_counter()
        self.processing_time_ms = (t_end - t_start) * 1000
        self.fps_measured = (self.frames_processed / (t_end - t_start)) if (t_end - t_start) > 0 else 0
        self.output_path = out_filename
        self.progress = 1.0

        if self._stop_event.is_set():
            self.status = "stopped"
        else:
            self.status = "completed"

    def to_dict(self) -> Dict:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "progress": self.progress,
            "frames_processed": self.frames_processed,
            "total_frames": self.total_frames,
            "fps_measured": round(self.fps_measured, 2),
            "output_path": self.output_path,
            "total_detections": self.total_detections,
            "class_counts": self.class_counts,
            "processing_time_ms": round(self.processing_time_ms, 2),
            "error": self.error,
        }


# Global job store
_jobs: Dict[str, VideoProcessingJob] = {}


def create_video_job(input_path: str, frame_interval: int = 1, confidence: float = 0.25) -> str:
    job_id = str(uuid.uuid4())
    job = VideoProcessingJob(job_id, input_path, frame_interval, confidence)
    _jobs[job_id] = job
    job.start()
    return job_id


def get_job(job_id: str) -> Optional[VideoProcessingJob]:
    return _jobs.get(job_id)


def stop_job(job_id: str) -> bool:
    job = _jobs.get(job_id)
    if job:
        job.stop()
        return True
    return False
