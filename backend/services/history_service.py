"""
Battery Assembly Vision - History Service
Maintains local JSON-based inspection history.
"""
import json
import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

HISTORY_FILE = Path(__file__).parent.parent.parent / "reports" / "history.json"
HISTORY_FILE.parent.mkdir(exist_ok=True)


def _load_history() -> List[Dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Failed to load history: {e}")
        return []


def _save_history(history: List[Dict]):
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2, default=str)
    except Exception as e:
        logger.error(f"Failed to save history: {e}")


def add_entry(
    input_file: str,
    input_type: str,
    model_used: str,
    total_detections: int,
    processing_time_ms: float,
    status: str,
    class_counts: Optional[Dict] = None,
    annotated_file: Optional[str] = None,
    result_data: Optional[Dict] = None,
) -> str:
    """Add an inspection result to history. Returns the inspection_id."""
    inspection_id = str(uuid.uuid4())[:12]
    history = _load_history()

    entry = {
        "inspection_id": inspection_id,
        "timestamp": datetime.now().isoformat(),
        "input_file": input_file,
        "input_type": input_type,
        "model_used": model_used,
        "total_detections": total_detections,
        "processing_time_ms": round(processing_time_ms, 2),
        "status": status,
        "class_counts": class_counts or {},
        "annotated_file": annotated_file,
    }

    # Store full result separately for retrieval
    if result_data:
        result_file = HISTORY_FILE.parent / f"result_{inspection_id}.json"
        try:
            with open(result_file, "w") as f:
                json.dump(result_data, f, indent=2, default=str)
            entry["result_file"] = str(result_file)
        except Exception as e:
            logger.warning(f"Could not save result data: {e}")

    history.insert(0, entry)  # newest first
    # Keep last 500 entries
    history = history[:500]
    _save_history(history)
    return inspection_id


def get_history(limit: int = 100, offset: int = 0) -> List[Dict]:
    history = _load_history()
    return history[offset:offset + limit]


def get_entry(inspection_id: str) -> Optional[Dict]:
    history = _load_history()
    for entry in history:
        if entry.get("inspection_id") == inspection_id:
            return entry
    return None


def get_result(inspection_id: str) -> Optional[Dict]:
    """Get the full result data for an inspection."""
    entry = get_entry(inspection_id)
    if not entry:
        return None
    result_file = entry.get("result_file")
    if result_file and Path(result_file).exists():
        try:
            with open(result_file, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return entry


def get_summary() -> Dict:
    """Get aggregate statistics across all inspections."""
    history = _load_history()

    total = len(history)
    total_images = sum(1 for e in history if e.get("input_type") == "image")
    total_videos = sum(1 for e in history if e.get("input_type") == "video")
    total_sims = sum(1 for e in history if e.get("input_type") == "simulator")
    total_detections = sum(e.get("total_detections", 0) for e in history)
    success_count = sum(1 for e in history if e.get("status") == "success")

    # Aggregate class distribution
    class_distribution: Dict[str, int] = {}
    for e in history:
        for cls, cnt in e.get("class_counts", {}).items():
            class_distribution[cls] = class_distribution.get(cls, 0) + cnt

    # Average processing time
    times = [e.get("processing_time_ms", 0) for e in history if e.get("processing_time_ms", 0) > 0]
    avg_time = sum(times) / len(times) if times else 0

    return {
        "total_inspections": total,
        "total_images": total_images,
        "total_videos": total_videos,
        "total_simulations": total_sims,
        "total_detections": total_detections,
        "class_distribution": class_distribution,
        "average_processing_time_ms": round(avg_time, 2),
        "success_rate": round(success_count / total * 100, 1) if total > 0 else 0,
    }
