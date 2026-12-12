from pathlib import Path
from typing import Any


class ComponentYOLOValidator:
    """Evaluates trained YOLO weights on validation or test splits and reports real metrics."""

    def validate(
        self,
        weights_path: str | Path,
        dataset_yaml: str | Path,
        split: str = "val",
        imgsz: int = 640,
        conf: float = 0.25,
    ) -> dict[str, Any]:
        weights = Path(weights_path)
        dataset = Path(dataset_yaml)
        if not weights.exists():
            raise FileNotFoundError(f"Trained weights not found at '{weights}'.")
        if not dataset.exists():
            raise FileNotFoundError(f"Dataset YAML not found at '{dataset}'.")

        try:
            from ultralytics import YOLO  # noqa: PLC0415
        except ImportError as exc:
            raise RuntimeError(
                "Ultralytics YOLO is not installed. Install ai_engine/requirements.txt before validating."
            ) from exc

        model = YOLO(str(weights))
        metrics = model.val(
            data=str(dataset),
            split=split,
            imgsz=imgsz,
            conf=conf,
        )

        box = getattr(metrics, "box", None)
        results_dict = getattr(metrics, "results_dict", {}) or {}
        per_class_ap50: dict[str, float] = {}
        if box is not None and hasattr(box, "ap50") and hasattr(model, "names"):
            for idx, score in enumerate(box.ap50):
                cls_name = model.names.get(idx, f"class_{idx}")
                per_class_ap50[cls_name] = round(float(score), 4)

        return {
            "weights_path": str(weights),
            "dataset_yaml": str(dataset),
            "split": split,
            "precision": round(float(results_dict.get("metrics/precision(B)", 0.0)), 4),
            "recall": round(float(results_dict.get("metrics/recall(B)", 0.0)), 4),
            "map50": round(float(results_dict.get("metrics/mAP50(B)", 0.0)), 4),
            "map50_95": round(float(results_dict.get("metrics/mAP50-95(B)", 0.0)), 4),
            "per_class_ap50": per_class_ap50,
        }
