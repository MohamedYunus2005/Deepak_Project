"""
Battery Assembly Vision Inspection - Core Detector
Runs YOLO inference on images and returns structured results.
"""
import uuid
import time
import logging
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple

import cv2
from PIL import Image

from .model_loader import get_model_loader, BATTERY_CLASSES, COCO_TO_BATTERY_LABEL

logger = logging.getLogger(__name__)

# Color palette for bounding boxes (BGR for OpenCV)
CLASS_COLORS = [
    (0, 212, 180),   # teal
    (0, 150, 255),   # blue-orange
    (255, 100, 0),   # orange
    (0, 255, 100),   # green
    (200, 0, 255),   # purple
    (255, 200, 0),   # yellow
    (0, 100, 255),   # blue
    (255, 50, 150),  # pink
    (100, 255, 200), # light teal
    (255, 255, 0),   # yellow
]

OUTPUTS_DIR = Path(__file__).parent.parent.parent / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)


def _get_color(class_id: int) -> Tuple[int, int, int]:
    return CLASS_COLORS[class_id % len(CLASS_COLORS)]


def _remap_class_name(name: str, is_battery_model: bool) -> str:
    """For COCO fallback, remap to battery-like names where applicable."""
    if is_battery_model:
        return name
    return COCO_TO_BATTERY_LABEL.get(name, name)


def _draw_detections(image: np.ndarray, detections: List[Dict], is_battery_model: bool) -> np.ndarray:
    """Draw bounding boxes, labels, and confidence scores on image."""
    img = image.copy()
    h, w = img.shape[:2]

    # Draw semi-transparent overlay header
    overlay = img.copy()

    for det in detections:
        x1, y1, x2, y2 = int(det["x1"]), int(det["y1"]), int(det["x2"]), int(det["y2"])
        cls_id = det["class_id"]
        label = det["class_name"]
        conf = det["confidence"]
        color = _get_color(cls_id)

        # Draw bounding box with thickness based on image size
        thickness = max(2, int(min(h, w) / 300))
        cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)

        # Prepare label text
        display_label = f"{label}: {conf:.1%}"

        # Calculate text size
        font = cv2.FONT_HERSHEY_DUPLEX
        font_scale = max(0.4, min(0.7, min(h, w) / 800))
        txt_thickness = max(1, thickness - 1)
        (tw, th), baseline = cv2.getTextSize(display_label, font, font_scale, txt_thickness)

        # Label background
        pad = 4
        lx1, ly1 = x1, y1 - th - 2 * pad
        lx2, ly2 = x1 + tw + 2 * pad, y1

        # Clip to image bounds
        ly1 = max(0, ly1)
        ly2 = max(th + 2 * pad, ly2)

        # Draw filled rectangle for label background
        cv2.rectangle(img, (lx1, ly1), (lx2, ly2), color, -1)

        # Draw label text in dark color for readability
        cv2.putText(
            img, display_label,
            (lx1 + pad, ly2 - pad),
            font, font_scale,
            (10, 10, 10), txt_thickness, cv2.LINE_AA
        )

    # Watermark / header bar
    bar_h = max(40, h // 20)
    cv2.rectangle(img, (0, 0), (w, bar_h), (13, 20, 35), -1)
    cv2.putText(
        img, f"Battery Assembly Vision Inspection | Detections: {len(detections)}",
        (10, bar_h - 10),
        cv2.FONT_HERSHEY_DUPLEX, max(0.4, bar_h / 60),
        (0, 212, 180), 1, cv2.LINE_AA
    )
    if not is_battery_model:
        cv2.putText(
            img, "COCO FALLBACK - Not battery-trained",
            (w - 350, bar_h - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4,
            (0, 165, 255), 1, cv2.LINE_AA
        )

    return img


def run_image_detection(
    image_path: str,
    confidence_threshold: float = 0.25,
    output_filename: Optional[str] = None
) -> Dict:
    """
    Run YOLO detection on an image file.
    Returns structured detection result dict.
    """
    loader = get_model_loader()

    if not loader.is_loaded:
        return {
            "status": "failed",
            "error": "No model loaded. Use simulator mode.",
            "detections": [],
            "total_detections": 0,
        }

    try:
        t_start = time.perf_counter()

        # Read image
        img_bgr = cv2.imread(image_path)
        if img_bgr is None:
            return {"status": "failed", "error": "Could not read image file", "detections": [], "total_detections": 0}

        h, w = img_bgr.shape[:2]

        # Run YOLO inference
        results = loader.model(image_path, conf=confidence_threshold, verbose=False)

        detections = []
        class_counts: Dict[str, int] = {}

        for result in results:
            if result.boxes is None:
                continue
            boxes = result.boxes.xyxy.cpu().numpy()
            confs = result.boxes.conf.cpu().numpy()
            cls_ids = result.boxes.cls.cpu().numpy().astype(int)

            for box, conf, cls_id in zip(boxes, confs, cls_ids):
                x1, y1, x2, y2 = box.tolist()
                # Get raw class name
                raw_name = loader.model.names.get(cls_id, f"class_{cls_id}") if hasattr(loader.model, 'names') else f"class_{cls_id}"
                # Remap for display
                display_name = _remap_class_name(raw_name, loader.is_battery_model)

                det = {
                    "x1": float(x1),
                    "y1": float(y1),
                    "x2": float(x2),
                    "y2": float(y2),
                    "class_id": int(cls_id),
                    "class_name": display_name,
                    "confidence": float(conf),
                }
                detections.append(det)
                class_counts[display_name] = class_counts.get(display_name, 0) + 1

        # Draw annotated image
        annotated = _draw_detections(img_bgr, detections, loader.is_battery_model)

        # Save annotated output
        if output_filename is None:
            output_filename = f"annotated_{uuid.uuid4().hex[:8]}.jpg"
        output_path = OUTPUTS_DIR / output_filename
        cv2.imwrite(str(output_path), annotated)

        t_end = time.perf_counter()
        processing_ms = (t_end - t_start) * 1000

        result_dict = {
            "status": "success",
            "detections": detections,
            "total_detections": len(detections),
            "class_counts": class_counts,
            "processing_time_ms": processing_ms,
            "annotated_file": output_filename,
            "model_type": loader.model_type,
            "warning": loader.warning_message,
        }
        return result_dict

    except Exception as e:
        logger.exception(f"Detection failed: {e}")
        return {
            "status": "failed",
            "error": str(e),
            "detections": [],
            "total_detections": 0,
        }
