# ReMatriX AI — SMD PCB Component Detection Candidate

- **Checkpoint:** `pcb_yolo_best.pt` (YOLOv8n, CPU-trained).
- **Metadata:** `pcb_yolo_best.metadata.json`; the backend verifies the checkpoint SHA-256 and class order before showing evaluation metrics.
- **Dataset:** SMD Component Detection Dataset, 4,407 images across the supplied train/validation/test splits.
- **Native classes (model IDs 0–7):** `Capacitor`, `Cylindrical_Cap`, `IC`, `L_or_FB`, `Passive_Array`, `Res_Array`, `Resistor`, `Transistor`.
- **Taxonomy compatibility:** only `Capacitor` and `Resistor` have exact canonical ReMatriX AI matches. All native model names and IDs are preserved; other classes are not silently mapped to unrelated canonical classes. The application's ten-class taxonomy remains unchanged.
- **Measured results:** validation precision `0.8180`, recall `0.8248`, mAP@0.50 `0.8614`, mAP@0.50:0.95 `0.5254`; held-out test precision `0.8417`, recall `0.8464`, mAP@0.50 `0.8893`, mAP@0.50:0.95 `0.5526` at confidence threshold `0.001`.
- **Evaluation caveat:** related PCB crop/source families may cross the supplied splits. These metrics are not source-independent benchmark performance.
- **Scope:** visual component localization only. Predictions do not establish electrical functionality, physical condition, reusability, or commercial suitability. Commercial dataset licensing and attribution should be reviewed before external release.
