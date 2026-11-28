"""
Battery Assembly Vision Inspection - Model Loader
Handles YOLO model loading with graceful fallback.
"""
import os
import logging
from pathlib import Path
from typing import Optional, List, Tuple

logger = logging.getLogger(__name__)

# Battery-specific class names (for custom fine-tuned model)
BATTERY_CLASSES = [
    "battery_cell",
    "battery_casing",
    "battery_module",
    "connector",
    "busbar",
    "bms_board",
    "battery_tray",
]

# COCO classes that are relevant in electronics/battery context (fallback mapping)
COCO_RELEVANT_CLASSES = {
    0: "person",           # for scale reference
    39: "bottle",          # sometimes used as battery analog
    41: "cup",
    63: "laptop",
    64: "mouse",
    65: "remote",
    66: "keyboard",
    67: "cell_phone",
    72: "tv",
    73: "laptop",
    76: "scissors",
}

# COCO -> Battery component display label remapping for demo
COCO_TO_BATTERY_LABEL = {
    "laptop": "battery_module",
    "cell_phone": "battery_cell",
    "remote": "connector",
    "keyboard": "bms_board",
    "mouse": "connector",
    "scissors": "busbar",
    "bottle": "battery_casing",
}

MODELS_DIR = Path(__file__).parent.parent.parent / "models"


class ModelLoader:
    """
    Handles YOLO model loading with multi-tier fallback:
    1. Custom battery model (models/best.pt)
    2. YOLOv8n pretrained (auto-downloaded)
    3. No model (simulator only)
    """

    def __init__(self):
        self.model = None
        self.model_path: Optional[str] = None
        self.model_type: str = "none"  # "battery_model" | "fallback_coco" | "none"
        self.classes: List[str] = []
        self.is_battery_model: bool = False

    def load(self) -> Tuple[bool, str]:
        """
        Load a YOLO model. Returns (success, message).
        """
        # Try custom battery model first
        custom_path = MODELS_DIR / "best.pt"
        if custom_path.exists():
            return self._load_custom(str(custom_path))

        # Try YOLOv8n as fallback
        return self._load_yolov8n_fallback()

    def _load_custom(self, path: str) -> Tuple[bool, str]:
        try:
            from ultralytics import YOLO
            logger.info(f"Loading custom battery model from: {path}")
            self.model = YOLO(path)
            self.model_path = path
            self.model_type = "battery_model"
            # Try to get class names from model
            if hasattr(self.model, 'names') and self.model.names:
                self.classes = list(self.model.names.values())
            else:
                self.classes = BATTERY_CLASSES
            self.is_battery_model = True
            msg = f"Custom battery model loaded: {Path(path).name} ({len(self.classes)} classes)"
            logger.info(msg)
            return True, msg
        except Exception as e:
            logger.warning(f"Custom model load failed: {e}. Trying fallback.")
            return self._load_yolov8n_fallback()

    def _load_yolov8n_fallback(self) -> Tuple[bool, str]:
        try:
            from ultralytics import YOLO
            logger.info("Loading YOLOv8n pretrained (COCO fallback)...")
            self.model = YOLO("yolov8n.pt")
            self.model_path = "yolov8n.pt"
            self.model_type = "fallback_coco"
            self.classes = list(self.model.names.values()) if hasattr(self.model, 'names') else []
            self.is_battery_model = False
            msg = "YOLOv8n COCO pretrained loaded as fallback. For battery-specific detection, place a fine-tuned model at models/best.pt"
            logger.info(msg)
            return True, msg
        except Exception as e:
            logger.error(f"Fallback model load failed: {e}")
            self.model_type = "none"
            self.classes = []
            return False, f"Model loading failed: {e}"

    def load_from_path(self, path: str) -> Tuple[bool, str]:
        """Load a specific model checkpoint."""
        if not os.path.exists(path):
            return False, f"Model file not found: {path}"
        return self._load_custom(path)

    @property
    def is_loaded(self) -> bool:
        return self.model is not None

    @property
    def status_label(self) -> str:
        if self.model_type == "battery_model":
            return "Battery Model Loaded"
        elif self.model_type == "fallback_coco":
            return "COCO Fallback (No Battery Model)"
        return "No Model Loaded"

    @property
    def warning_message(self) -> Optional[str]:
        if self.model_type == "fallback_coco":
            return (
                "⚠️ FALLBACK MODE: Using YOLOv8n COCO pretrained model. "
                "This model was NOT trained on battery components. "
                "For accurate battery detection, place a fine-tuned model at models/best.pt. "
                "Current detections are for demonstration purposes only."
            )
        elif self.model_type == "none":
            return "⚠️ NO MODEL: Object detection unavailable. Use simulator mode."
        return None


# Global singleton
_loader: Optional[ModelLoader] = None


def get_model_loader() -> ModelLoader:
    global _loader
    if _loader is None:
        _loader = ModelLoader()
    return _loader


def initialize_model() -> Tuple[bool, str]:
    loader = get_model_loader()
    return loader.load()
