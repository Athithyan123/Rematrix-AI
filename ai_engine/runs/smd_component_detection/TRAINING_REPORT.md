# ReMatriX AI YOLOv8n SMD Training Report

**Status:** Completed, 50/50 epochs. **Duration:** 15.54 hours. **Best epoch:** 40 (mAP50-95).

## Model and data

- YOLOv8n pretrained from `yolov8n.pt`; CPU only, CUDA unavailable; 3,134,408 parameters, 8.6 GFLOPs.
- Dataset: `C:\Users\Kaviya\Downloads\Rematrix-AI\ai_engine\datasets\processed\smd_component_detection\data.yaml`; images: train 3056, validation 905, test 446.
- Class order: Capacitor, Cylindrical_Cap, IC, L_or_FB, Passive_Array, Res_Array, Resistor, Transistor.

## Training setup and losses

`imgsz=640`, batch 1, workers 0, 50 epochs, patience 15, AdamW, lr0 0.002, cache disabled; validation used `val`, not test.

Final epoch losses (train box/cls/dfl): 0.89972/0.57988/1.12057. Validation box/cls/dfl: 1.38048/0.77579/1.27017.

## Evaluation at confidence 0.001

| Split | Images | Precision | Recall | mAP50 | mAP50-95 |
|---|---:|---:|---:|---:|---:|
| Validation | 905 | 0.8180 | 0.8248 | 0.8614 | 0.5254 |
| Held-out test | 446 | 0.8417 | 0.8464 | 0.8893 | 0.5526 |

Per-class AP50 (val): Capacitor 0.9729, Cylindrical_Cap 0.9028, IC 0.8717, L_or_FB 0.7429, Passive_Array 0.5930, Res_Array 0.9230, Resistor 0.9758, Transistor 0.9088.  
Per-class AP50 (test): Capacitor 0.9774, Cylindrical_Cap 0.9045, IC 0.8812, L_or_FB 0.7538, Passive_Array 0.8817, Res_Array 0.8141, Resistor 0.9802, Transistor 0.9210.

Supplementary validator runs at conf=0.25 are retained under `evaluation/validation` and `evaluation/test`; their aggregate metrics are in the JSON report. Official comparable metrics above use conf=0.001.

## Outputs and checks

- Candidate checkpoint: `C:\Users\Kaviya\Downloads\Rematrix-AI\ai_engine\runs\smd_component_detection\exports\pcb_yolo_best.pt` (loaded and verified with exact eight-class order).
- Training plots/confusion matrices: `C:\Users\Kaviya\Downloads\Rematrix-AI\ai_engine\runs\smd_component_detection\yolov8n_cpu`.
- Validation plots/confusion matrix: `C:\Users\Kaviya\Downloads\Rematrix-AI\ai_engine\runs\smd_component_detection\evaluation\validation_conf001`.
- Test plots/confusion matrix: `C:\Users\Kaviya\Downloads\Rematrix-AI\ai_engine\runs\smd_component_detection\evaluation\test_conf001`.
- CPU inference on five annotated validation images produced 18 boxes at conf=0.25.
- Peak worker RSS 909 MiB; minimum free RAM 2.32 GiB; minimum free disk 264.59 GiB.

## Caveats

Related PCB crop/source families may cross the supplied splits, so this is not source-independent benchmark performance. Test support is small for Passive_Array (10 images/38 instances) and Res_Array (15 images/50 instances). Detections do not establish electrical function. Candidate weights remain separate; no application promotion or MongoDB changes occurred.

An earlier path-resolution launch failed before epoch 1; the completed run used absolute runtime dataset paths. A repository-level `runs\detect\runs\smd_component_detection\yolov8n_cpu\args.yaml` is present after that failed launch; its prior existence was not checked, so it was preserved. The execution JSON's child exit code is null, but the training command completed, results contain 50 epochs, and the exported checkpoint loads correctly. Ultralytics created/used label-cache metadata during training/evaluation; image and annotation contents were not modified.
