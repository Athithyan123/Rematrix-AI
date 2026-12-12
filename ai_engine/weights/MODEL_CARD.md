# ReMatriX AI — Active Component Detection Weights

- **Active Weight File:** `pcb_yolo_best.pt`
- **Source Model:** [`Arshia82sbn/pcb-yolov8s-detection`](https://huggingface.co/Arshia82sbn/pcb-yolov8s-detection) (`best.pt`, YOLOv8s trained on 1,788 labeled PCB images across 21 electronic component classes for 90 epochs at `640x640`; reported model-card validation metrics: Precision `0.761`, Recall `0.571`, `mAP@0.5` `0.619`).
- **Native Model Classes (21):** `battery`, `button`, `buzzer`, `capacitor`, `clock`, `connector`, `diode`, `display`, `fuse`, `heatsink`, `ic`, `inductor`, `led`, `pads`, `pins`, `potentiometer`, `relay`, `resistor`, `switch`, `transformer`, `transistor`.
- **ReMatriX AI Category Normalization:** `YOLOComponentDetector` maps detected PCB component subtypes to ReMatriX AI's canonical 10 `COMPONENT_CLASSES` while preserving the specific detected component name in `DetectedComponent.label` (for example, `"IC Chip #1"`, `"Capacitor #2"`, `"Resistor #3"`).
- **Important Scope Note:** These weights are trained on printed circuit board component imagery (resistors, capacitors, ICs, connectors, inductors, diodes, switches, fuses, relays, transformers). Standalone whole-device photos (full cables, bare HDDs/SSDs without visible board components) benefit from fine-tuning on custom device-level datasets via `scripts/prepare_dataset.py` and `scripts/train_yolo.py`.
