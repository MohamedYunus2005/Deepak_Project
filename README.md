# Battery Assembly Vision Inspection System

## AI Object Detection for Battery Assembly & Maintenance

**Project ID:** PRJ-202611-CSE-001  
**Technology Stack:** Python 3.11 · FastAPI · Ultralytics YOLO · OpenCV · Vanilla JS

---

## Overview

An AI-powered computer vision system for battery assembly quality inspection. The system uses YOLO-based object detection to identify battery components in images and videos, draws annotated bounding boxes, and provides detailed reports.

> **Model Note:** The system uses YOLOv8n (COCO pretrained) as a baseline fallback. For accurate battery-component detection, train or download a custom model and place it at `models/best.pt`. See the Training section below.

---

## Features

| Feature | Status |
|---|---|
| Image inspection with YOLO detection | ✅ Implemented |
| Annotated image output | ✅ Implemented |
| Bounding boxes + confidence display | ✅ Implemented |
| JSON + CSV export | ✅ Implemented |
| Video frame-by-frame processing | ✅ Implemented |
| Annotated video output | ✅ Implemented |
| Processing progress tracking | ✅ Implemented |
| Detection history | ✅ Implemented |
| Reports & analytics | ✅ Implemented |
| Assembly simulator (4 scenarios) | ✅ Implemented |
| Live webcam inspection (Beta) | ✅ Implemented |
| Custom battery model loading | ✅ Implemented |
| COCO fallback when no battery model | ✅ Implemented |
| Fine-tuning training script | ✅ Provided |
| Model evaluation script | ✅ Provided |

---

## Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
cd "d:\Immanual\Deepak project\battery-assembly-vision"
pip install -r requirements.txt
```

### Run (Windows)

```bat
run.bat
```

Or manually:

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### Access

| URL | Description |
|---|---|
| http://localhost:8000 | Main Dashboard |
| http://localhost:8000/docs | FastAPI Swagger UI |
| http://localhost:8000/api/health | Health Check |

---

## Project Structure

```
battery-assembly-vision/
├── backend/
│   ├── main.py                  # FastAPI application
│   ├── api/                     # API route handlers
│   │   ├── health.py
│   │   ├── media.py             # Image/video inspection
│   │   ├── history.py
│   │   ├── reports.py
│   │   └── simulator.py
│   ├── detection/
│   │   ├── detector.py          # YOLO inference + annotation
│   │   ├── model_loader.py      # Model loading with fallback
│   │   └── video_processor.py  # Threaded video processing
│   ├── simulator/
│   │   └── assembly_simulator.py
│   └── services/
│       └── history_service.py
├── frontend/                    # Web dashboard (Vanilla HTML/CSS/JS)
│   ├── index.html
│   ├── css/style.css
│   └── js/
├── datasets/                    # Dataset files and config
├── models/                      # Place custom models here (best.pt)
├── uploads/                     # Temporary uploaded files
├── outputs/                     # Annotated output images/videos
├── reports/                     # Detection history and exports
├── scripts/
│   ├── train.py                 # Fine-tuning script
│   ├── predict.py               # CLI prediction
│   └── evaluate.py              # Evaluation metrics
├── requirements.txt
├── run.bat                      # Windows launcher
└── README.md
```

---

## AI Model

### Model Loading Priority

1. **Custom battery model** (`models/best.pt`) — highest accuracy for battery components
2. **YOLOv8n COCO pretrained** — fallback; general object detector, NOT battery-specific
3. **Simulator mode** — synthetic data only, no real AI inference

### Getting a Battery-Specific Model

**Option 1: Download from Roboflow**
1. Go to https://universe.roboflow.com/
2. Search "battery components" or "EV battery inspection"
3. Download a dataset with YOLO annotations
4. Train using `scripts/train.py`

**Option 2: Use a provided checkpoint**
- Place `best.pt` in the `models/` folder
- Restart the application

### Training

```bash
# Download dataset from Roboflow, then:
python scripts/train.py --data datasets/data.yaml --epochs 20
```

The fine-tuned model is automatically saved to `models/best.pt`.

For faster training, use Google Colab (free GPU) with the same training script.

### Evaluation

```bash
python scripts/evaluate.py --data datasets/data.yaml --model models/best.pt
```

Reports: Precision, Recall, mAP50, mAP50-95, per-class metrics.

> **Note:** Evaluation requires labeled test data. Do not report mAP metrics without a properly labeled test split.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | System health and model status |
| GET | `/api/models` | List loaded models |
| POST | `/api/v1/media/image` | Upload and inspect image |
| POST | `/api/v1/media/video` | Upload and process video |
| GET | `/api/v1/media/jobs/{id}` | Video job status |
| POST | `/api/v1/media/jobs/{id}/stop` | Stop video job |
| GET | `/api/v1/outputs/{filename}` | Download output file |
| GET | `/api/v1/history` | Inspection history |
| GET | `/api/v1/reports` | Aggregate statistics |
| GET | `/api/v1/reports/export/json` | Export full report as JSON |
| GET | `/api/v1/reports/export/csv` | Export history as CSV |
| GET | `/api/v1/simulator/scenarios` | List simulator scenarios |
| POST | `/api/v1/simulator/run` | Run simulation |

Full interactive API docs: http://localhost:8000/docs

---

## Image Inspection

1. Navigate to **Image Inspection**
2. Upload a JPG, JPEG, or PNG image
3. Adjust confidence threshold (default 25%)
4. Click **Run AI Detection**
5. View annotated image with bounding boxes
6. Download annotated image, JSON, or CSV export

**Test image suggestions:**
- Smartphone photos of battery packs
- Online images of Li-ion cell arrays
- EV battery module photos
- Sample images from Roboflow dataset

---

## Video Inspection

1. Navigate to **Video Inspection**
2. Upload MP4, AVI, MOV, or MKV file
3. Set frame sampling interval (5 = process every 5th frame)
4. Click **Start Processing**
5. Watch real-time progress
6. Download annotated video when complete

---

## Live Webcam Inspection

1. Navigate to **Live Inspection**
2. Click **Start Camera** (grant browser camera permissions)
3. Hold battery components in front of webcam
4. View live detections in real-time
5. Click **Stop Camera** to end session

> **Note:** Webcam detection sends frames to the backend at ~2 FPS. Performance depends on hardware and model.

---

## Assembly Simulator

The simulator generates **synthetic** battery assembly scenarios for testing and demonstration. It is NOT real AI inference.

Scenarios:
- **Normal Assembly** — all components present
- **Missing Component** — BMS board absent
- **Rotated Component** — battery cell at wrong angle
- **Incorrect Sequence** — connector installed before battery module

All simulator results are clearly labeled as SIMULATED.

---

## Limitations

1. **COCO fallback accuracy:** The default YOLOv8n model is not trained on battery components. Use a custom model for accurate results.
2. **CPU inference speed:** Without GPU, detection takes 100–500ms per image. Training on CPU is very slow.
3. **Webcam rate:** Live detection is capped at ~2 FPS due to network round-trips to backend.
4. **No assembly verification:** Detecting a component does not confirm it is correctly installed, properly connected, or at correct polarity.
5. **No production deployment:** This is an academic prototype. Additional security hardening, authentication, and testing would be required for production use.

---

## Future Enhancements

- Fine-tuned battery component model (requires labeled dataset)
- Multi-class segmentation
- Defect detection (cracks, dents, corrosion)
- Polarity detection (requires depth camera or specific training data)
- Multi-camera support
- REST API authentication
- Docker deployment
- Database-backed history (replace JSON)

---

## Demonstration Script (5 Minutes)

**[0:00-0:30]** Open browser at http://localhost:8000. Show dashboard. Explain system overview.

**[0:30-1:30]** Navigate to Image Inspection. Upload a battery or electronics image. Set confidence to 25%. Click Run AI Detection. Show annotated output with bounding boxes, class names, confidence scores.

**[1:30-2:00]** Show JSON and CSV export downloads. Explain the data format.

**[2:00-3:00]** Navigate to Assembly Simulator. Select "Missing Component". Click Run Simulation. Show the canvas diagram with detected/missing components and PASS/FAIL status.

**[3:00-3:30]** Navigate to Detection History. Show previous inspection records. Click CSV export.

**[3:30-4:00]** Navigate to Reports & Analytics. Show class distribution chart and performance metrics.

**[4:00-4:30]** Navigate to API Docs (http://localhost:8000/docs). Show Swagger UI. Demonstrate /api/health endpoint.

**[4:30-5:00]** Q&A. Discuss model limitations, training workflow, and future improvements.

---

## Credits

- **Ultralytics YOLOv8:** Joseph Nelson et al., Ultralytics Inc.
- **FastAPI:** Sebastián Ramírez
- **OpenCV:** Intel Corporation
- **Dataset:** EV Battery Components Dataset, Roboflow Universe (CC BY 4.0)
