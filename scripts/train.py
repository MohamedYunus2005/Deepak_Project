"""
Battery Assembly Vision - Training Script
Fine-tunes YOLOv8 on a battery component dataset.

USAGE:
  python scripts/train.py --data datasets/data.yaml --epochs 20 --model yolov8n.pt

BEFORE RUNNING:
  1. Download a battery component dataset from Roboflow Universe
     https://universe.roboflow.com/
     Recommended: search "battery components" or "EV battery"
  2. Export in YOLOv8 format
  3. Place in datasets/ and update datasets/data.yaml
  4. Run this script

NOTE: Training on CPU is slow. Use Google Colab (free GPU) for faster results.
"""

import argparse
import os
import sys
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

ROOT = Path(__file__).parent.parent


def check_cuda():
    try:
        import torch
        return torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    except ImportError:
        return False, "PyTorch not installed"


def train(
    data_yaml: str,
    model: str = "yolov8n.pt",
    epochs: int = 20,
    imgsz: int = 640,
    batch: int = 8,
    patience: int = 10,
    project: str = None,
    name: str = "battery_detector",
):
    cuda_available, device_name = check_cuda()
    device = "0" if cuda_available else "cpu"
    logger.info(f"Device: {device_name} ({'GPU' if cuda_available else 'CPU'})")
    logger.warning("CPU training is slow. Consider using Google Colab with GPU for faster results.") if not cuda_available else None

    if not os.path.exists(data_yaml):
        logger.error(f"Dataset YAML not found: {data_yaml}")
        logger.error("Please download a battery component dataset first.")
        sys.exit(1)

    try:
        from ultralytics import YOLO
    except ImportError:
        logger.error("Ultralytics not installed. Run: pip install ultralytics")
        sys.exit(1)

    logger.info(f"Loading base model: {model}")
    yolo = YOLO(model)

    if project is None:
        project = str(ROOT / "models" / "training_runs")

    logger.info(f"Starting training...")
    logger.info(f"  Data: {data_yaml}")
    logger.info(f"  Epochs: {epochs}")
    logger.info(f"  Image size: {imgsz}")
    logger.info(f"  Batch size: {batch}")
    logger.info(f"  Patience: {patience}")

    results = yolo.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        patience=patience,
        device=device,
        project=project,
        name=name,
        exist_ok=True,
        verbose=True,
    )

    # Copy best.pt to models/
    best_path = Path(project) / name / "weights" / "best.pt"
    target_path = ROOT / "models" / "best.pt"

    if best_path.exists():
        import shutil
        shutil.copy2(str(best_path), str(target_path))
        logger.info(f"✅ Best model saved to: {target_path}")
        logger.info("Restart the application to load the new model.")
    else:
        logger.warning(f"best.pt not found at expected path: {best_path}")

    logger.info("Training complete!")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLO on battery component dataset")
    parser.add_argument("--data", default="datasets/data.yaml", help="Path to data.yaml")
    parser.add_argument("--model", default="yolov8n.pt", help="Base model (yolov8n.pt, yolov8s.pt)")
    parser.add_argument("--epochs", type=int, default=20, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size")
    parser.add_argument("--batch", type=int, default=8, help="Batch size")
    parser.add_argument("--patience", type=int, default=10, help="Early stopping patience")
    parser.add_argument("--name", default="battery_detector", help="Run name")
    args = parser.parse_args()

    train(
        data_yaml=args.data,
        model=args.model,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        patience=args.patience,
        name=args.name,
    )
