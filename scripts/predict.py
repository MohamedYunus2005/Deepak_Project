"""
Battery Assembly Vision - Prediction Script
Run detection on a single image or directory of images.

USAGE:
  python scripts/predict.py --source path/to/image.jpg
  python scripts/predict.py --source path/to/images/ --conf 0.3
"""
import argparse
import sys
import os
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def predict(source: str, model_path: str = None, conf: float = 0.25, output_dir: str = None):
    from backend.detection.model_loader import ModelLoader, MODELS_DIR

    loader = ModelLoader()

    if model_path:
        success, msg = loader.load_from_path(model_path)
    else:
        custom = MODELS_DIR / "best.pt"
        if custom.exists():
            success, msg = loader.load_from_path(str(custom))
        else:
            success, msg = loader._load_yolov8n_fallback()

    print(f"Model: {msg}")
    if not success:
        print("ERROR: Could not load model.")
        sys.exit(1)

    if output_dir is None:
        output_dir = str(ROOT / "outputs")
    os.makedirs(output_dir, exist_ok=True)

    # Collect files
    source_path = Path(source)
    if source_path.is_file():
        files = [source_path]
    elif source_path.is_dir():
        files = list(source_path.glob("*.jpg")) + list(source_path.glob("*.jpeg")) + list(source_path.glob("*.png"))
    else:
        print(f"ERROR: Source not found: {source}")
        sys.exit(1)

    print(f"Processing {len(files)} file(s)...")

    from backend.detection.detector import run_image_detection
    for f in files:
        result = run_image_detection(str(f), confidence_threshold=conf)
        print(f"  {f.name}: {result.get('total_detections', 0)} detections | "
              f"{result.get('processing_time_ms', 0):.0f}ms | "
              f"status={result.get('status', '?')}")
        if result.get("annotated_file"):
            print(f"    -> outputs/{result['annotated_file']}")

    print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run battery component detection")
    parser.add_argument("--source", required=True, help="Path to image or directory")
    parser.add_argument("--model", default=None, help="Path to model .pt file")
    parser.add_argument("--conf", type=float, default=0.25, help="Confidence threshold")
    parser.add_argument("--output", default=None, help="Output directory")
    args = parser.parse_args()

    predict(args.source, args.model, args.conf, args.output)
