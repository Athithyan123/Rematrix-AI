# ReMatriX AI - Electronic Component Identification & ML Engine

Standalone Python + PyTorch + Ultralytics YOLO + OpenCV + Scikit-learn + SHAP/LIME package.

---

## Target Component Detection Classes (10 Classes)

Defined in `ai_engine/config.py` and `configs/dataset.yaml`:

| Class ID | Category Name |
| :---: | :--- |
| `0` | `RAM` |
| `1` | `CPU` |
| `2` | `Motherboard` |
| `3` | `Capacitor` |
| `4` | `Resistor` |
| `5` | `Circuit board` |
| `6` | `Power supply component` |
| `7` | `Storage device` |
| `8` | `Connector` |
| `9` | `Electronic cable` |

---

## 1. Dataset Structure & Preparation

Place annotated images (`.jpg`, `.jpeg`, `.png`, `.webp`) and matching YOLO `.txt` label files (`class_id x_center y_center width height`, normalized `[0, 1]`) in raw folders, then run:

```powershell
cd ai_engine
python scripts/prepare_dataset.py `
  --raw-images ../datasets/raw/images `
  --raw-labels ../datasets/raw/labels `
  --output-dir ../datasets/circuitrevive_components `
  --quarantine-invalid
```

This creates:
```text
datasets/circuitrevive_components/
├── dataset.yaml
├── images/{train,val,test}/
├── labels/{train,val,test}/
└── quarantine/          # Any corrupt, duplicate, or malformed pairs
```

---

## 2. Dataset Cleaning, Preprocessing & Augmentation

- **Dataset Cleaning** (`ai_engine/datasets/cleaner.py`): Verifies image decoding via OpenCV, checks matching labels, validates class IDs `0..9` and normalized box bounds, and detects SHA-256 duplicates.
- **Image Preprocessing** (`ai_engine/preprocessing/image_processor.py`): Aspect-preserving resize, LAB-space CLAHE specular reflection reduction, Gaussian denoise, and PyTorch RGB tensor normalization.
- **Data Augmentation** (`ai_engine/datasets/augmentation.py` & `configs/yolo_components.yaml`): Offline bbox-preserving flips/lighting/noise + online YOLO `hsv_*`, `degrees`, `translate`, `scale`, `flipud`, `fliplr`, `mosaic`, and `mixup`.

---

## 3. Model Training Pipeline

Install full AI dependencies first:
```powershell
pip install -r ai_engine/requirements.txt
```

Train YOLO on GPU (or CPU fallback):
```powershell
cd ai_engine
python scripts/train_yolo.py `
  --data ../datasets/circuitrevive_components/dataset.yaml `
  --cfg configs/yolo_components.yaml `
  --weights-out weights/pcb_yolo_best.pt
```

Best weights are exported to `ai_engine/weights/pcb_yolo_best.pt`, and actual recorded metrics are saved to `runs/component_detection/circuitrevive_yolo/training_summary.json`.

---

## 4. Model Validation

Evaluate real precision, recall, `mAP@0.50`, `mAP@0.50:0.95`, and per-class AP on `val` or `test`:

```powershell
cd ai_engine
python scripts/validate_yolo.py `
  --weights weights/pcb_yolo_best.pt `
  --data ../datasets/circuitrevive_components/dataset.yaml `
  --split val
```

---

## 5. Inference & Model Availability Behavior

- When `ai_engine/weights/pcb_yolo_best.pt` and `ultralytics` are present, `ReMatriXPipeline` runs preprocessing -> YOLO object detection -> bounding boxes -> confidence scores -> OpenCV annotated image generation (`ComponentAnnotator`).
- When trained weights or `ultralytics` are unavailable, `ai_available` is `False`, the backend records `status="MODEL_UNAVAILABLE"`, and **no fake detections or fabricated accuracy scores are generated**.
