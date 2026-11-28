# Battery Assembly Vision Inspection - Dataset Information

## Recommended Dataset

**EV Battery Components Dataset**
Source: Roboflow Universe
URL: https://universe.roboflow.com/

### How to Download

1. Visit https://universe.roboflow.com/
2. Search for "battery components" or "EV battery"
3. Select a dataset with relevant classes
4. Export in **YOLOv8** format
5. Download and extract to `datasets/`

### Dataset Requirements

- Annotation format: YOLOv8 (txt files with normalized coordinates)
- Splits: train / valid / test (preserved from source)
- Minimum classes: battery_cell, connector, BMS board, casing

### data.yaml Template

After downloading, update `datasets/data.yaml`:

```yaml
path: ../datasets          # Root path
train: images/train        # Train images
val: images/valid          # Validation images
test: images/test          # Test images (optional)

nc: 7                      # Number of classes
names:
  0: battery_cell
  1: battery_casing
  2: battery_module
  3: connector
  4: busbar
  5: bms_board
  6: battery_tray
```

Adjust class names to match your actual dataset labels.

### License

Verify the exact license of your chosen dataset on Roboflow before use.
Many datasets on Roboflow Universe are licensed under CC BY 4.0.

CC BY 4.0 requires:
- Attribution to the original creators
- Link to the license
- Indication of any changes

### Training

After downloading:
```bash
python scripts/train.py --data datasets/data.yaml --epochs 20
```

The fine-tuned model will be saved to `models/best.pt`.

### Notes

- Do NOT mix images from different sources across train/val/test splits
- Preserve the original dataset splits
- Do not use augmented versions of the same source across splits
- Do not fabricate or claim performance metrics without measured evidence
