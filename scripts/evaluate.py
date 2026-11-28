"""
Battery Assembly Vision - Model Evaluation Script

Evaluates a YOLO model on a labeled test dataset and reports:
  - Precision, Recall, mAP50, mAP50-95
  - Per-class performance
  - Inference latency
  - FPS

USAGE:
  python scripts/evaluate.py --data datasets/data.yaml --model models/best.pt

REQUIREMENTS:
  - Labeled test dataset in YOLOv8 format
  - Valid data.yaml pointing to train/val/test splits
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


def evaluate(data_yaml: str, model_path: str, split: str = "test", imgsz: int = 640):
    if not Path(model_path).exists():
        print(f"ERROR: Model not found: {model_path}")
        print("       Download or train a model first. See scripts/train.py")
        sys.exit(1)

    if not Path(data_yaml).exists():
        print(f"ERROR: Data YAML not found: {data_yaml}")
        print("       Download a battery dataset and create datasets/data.yaml")
        sys.exit(1)

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics not installed. Run: pip install ultralytics")
        sys.exit(1)

    try:
        import torch
        device = "0" if torch.cuda.is_available() else "cpu"
    except ImportError:
        device = "cpu"

    print(f"Evaluating model: {model_path}")
    print(f"Dataset: {data_yaml}")
    print(f"Split: {split}")
    print(f"Device: {device}")
    print("=" * 60)

    model = YOLO(model_path)

    t_start = time.time()
    metrics = model.val(
        data=data_yaml,
        split=split,
        imgsz=imgsz,
        device=device,
        verbose=True,
    )
    t_elapsed = time.time() - t_start

    print("\n" + "=" * 60)
    print("EVALUATION RESULTS")
    print("=" * 60)
    print(f"Precision (P):   {metrics.box.p.mean():.4f}")
    print(f"Recall    (R):   {metrics.box.r.mean():.4f}")
    print(f"mAP50:           {metrics.box.map50:.4f}")
    print(f"mAP50-95:        {metrics.box.map:.4f}")
    print(f"Total time:      {t_elapsed:.1f}s")
    print("=" * 60)
    print("\nIMPORTANT: These metrics are only valid for labeled test data.")
    print("Do not report these as production accuracy without proper validation.")
    print("=" * 60)

    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate YOLO model on labeled test data")
    parser.add_argument("--data", default="datasets/data.yaml", help="Path to data.yaml")
    parser.add_argument("--model", default="models/best.pt", help="Path to .pt model")
    parser.add_argument("--split", default="test", choices=["train", "val", "test"])
    parser.add_argument("--imgsz", type=int, default=640, help="Image size")
    args = parser.parse_args()

    evaluate(args.data, args.model, args.split, args.imgsz)
