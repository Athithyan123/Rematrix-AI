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
  --raw-images datasets/raw/images `
  --raw-labels datasets/raw/labels `
  --output-dir datasets/pcb_components `
  --quarantine-invalid
```

This creates:
```text
datasets/pcb_components/
├── data.yaml
├── images/{train,val,test}/
├── labels/{train,val,test}/
└── quarantine/          # Any corrupt, duplicate, or malformed pairs
```

The raw YOLO class IDs must already match the canonical class order above; unrelated
external dataset classes are not remapped automatically. Preparation rejects invalid
annotations and the audit must pass before training.

---

## 2. Dataset Cleaning, Preprocessing & Augmentation

- **Dataset Cleaning** (`ai_engine/datasets/cleaner.py`): Verifies image decoding via OpenCV, checks matching labels, validates class IDs against the dataset YAML class count and normalized box bounds, and detects SHA-256 duplicates.
- **Image Preprocessing** (`ai_engine/preprocessing/image_processor.py`): Aspect-preserving resize, LAB-space CLAHE specular reflection reduction, Gaussian denoise, and PyTorch RGB tensor normalization.
- **Data Augmentation** (`ai_engine/datasets/augmentation.py` & `configs/yolo_components.yaml`): Offline bbox-preserving flips/lighting/noise + online YOLO `hsv_*`, `degrees`, `translate`, `scale`, `flipud`, `fliplr`, `mosaic`, and `mixup`.

---

## 3. Model Training Pipeline

Install training dependencies only in a dedicated development/training environment
after reviewing the platform-specific PyTorch/torchvision compatibility. Do not add
the full AI requirements to the production backend environment:
```powershell
python -m pip install -r requirements.txt
```

Training uses pretrained `yolov8n.pt` weights as a starting point. Ultralytics may
download those weights if they are not already present; do not run training or permit
that download until both the real dataset and download approval are in place. For the
inspected CPU-only development machine, the CPU configuration is:
```powershell
cd ai_engine
python scripts/train_yolo.py `
  --data datasets/pcb_components/data.yaml `
  --cfg configs/yolo_components_cpu.yaml `
  --device cpu `
  --weights-out weights/pcb_yolo_best.pt
```

The current CPU profile uses batch size `1` and `0` data-loader workers because
only about 2.4 GB of RAM was free during inspection. Free memory before attempting
training; larger batches should only be considered after checking actual headroom.

Best weights are exported to `ai_engine/weights/pcb_yolo_best.pt`, and actual recorded metrics are saved to `runs/component_detection/circuitrevive_yolo/training_summary.json`.

The trainer reads class IDs and names from the explicitly supplied dataset YAML.
The application's ten-class taxonomy remains unchanged; the prepared SMD YAML can
therefore be used with its original eight classes:
```powershell
cd ai_engine
python scripts/train_yolo.py `
  --data datasets/processed/smd_component_detection/data.yaml `
  --cfg configs/yolo_smd_cpu.yaml
```

The SMD profile uses YOLOv8n, 640-pixel images, CPU, batch size `1`, `0` workers,
50 epochs, and patience `15`. Candidate weights and run artifacts stay under
`runs/smd_component_detection/`; they are not written to the application's
`weights/pcb_yolo_best.pt`. Evaluate the candidate before any explicit promotion:
```powershell
python scripts/validate_yolo.py `
  --weights runs/smd_component_detection/exports/pcb_yolo_best.pt `
  --data datasets/processed/smd_component_detection/data.yaml `
  --split test
```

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

- When `ai_engine/weights/pcb_yolo_best.pt` and compatible PyTorch, torchvision, and Ultralytics packages are present, `ReMatriXPipeline` reads class names and IDs from the checkpoint and runs preprocessing -> YOLO object detection -> bounding boxes -> confidence scores -> OpenCV annotated image generation (`ComponentAnnotator`).
- When trained weights or `ultralytics` are unavailable, `ai_available` is `False`, the backend records `status="MODEL_UNAVAILABLE"`, and **no fake detections or fabricated accuracy scores are generated**.
- The runtime reports the checkpoint's native classes and keeps them separate from `COMPONENT_CLASSES`. Legacy ten-class normalization remains available for ten-class checkpoints.

---

## 6. Integrated SMD pilot checkpoint

The current candidate is YOLOv8n trained for 50 epochs on CPU using the
prepared SMD dataset. The promoted checkpoint and its checksum-bound metrics
sidecar are:

```text
weights/pcb_yolo_best.pt
weights/pcb_yolo_best.metadata.json
```

Its native classes are `Capacitor`, `Cylindrical_Cap`, `IC`, `L_or_FB`,
`Passive_Array`, `Res_Array`, `Resistor`, and `Transistor`, in that class-ID
order. Only `Capacitor` and `Resistor` are exact matches for the canonical
ten-class taxonomy; the other classes are preserved as native model labels.

At confidence threshold `0.001`, measured validation metrics are precision
`0.8180`, recall `0.8248`, mAP@0.50 `0.8614`, and mAP@0.50:0.95 `0.5254`.
Held-out test metrics are `0.8417`, `0.8464`, `0.8893`, and `0.5526`,
respectively. Related PCB crop/source families may cross the provided splits,
so these scores are not source-independent benchmark performance.

The weight binary is excluded from Git. Share it together with the metadata
sidecar and `weights/MODEL_CARD.md`; do not overwrite training artifacts under
`runs/smd_component_detection/`. Visual detections and heuristic estimates do
not verify electrical functionality, physical condition, or reusability.
