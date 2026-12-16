from pathlib import Path
import tempfile
from typing import Any

from ai_engine.training.trainer import ComponentYOLOTrainer


class ComponentYOLOValidator:
    """Evaluates trained YOLO weights on validation or test splits and reports real metrics."""

    def validate(
        self,
        weights_path: str | Path,
        dataset_yaml: str | Path,
        split: str = "val",
        imgsz: int = 640,
        conf: float = 0.25,
        project: str | Path | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        weights = Path(weights_path)
        dataset = Path(dataset_yaml)
        if not weights.exists():
            raise FileNotFoundError(f"Trained weights not found at '{weights}'.")
        if not dataset.exists():
            raise FileNotFoundError(f"Dataset YAML not found at '{dataset}'.")
        if split not in ("val", "test"):
            raise ValueError("Validation split must be either 'val' or 'test'.")
        dataset_config = ComponentYOLOTrainer.validate_dataset_yaml(dataset)
        if split not in dataset_config:
            raise ValueError(f"Dataset YAML '{dataset}' does not define the '{split}' split.")
        class_names = ComponentYOLOTrainer.dataset_class_names(dataset_config)

        try:
            from ultralytics import YOLO  # noqa: PLC0415
        except ImportError as exc:
            raise RuntimeError(
                "Ultralytics YOLO is not installed. Install ai_engine/requirements.txt before validating."
            ) from exc

        model = YOLO(str(weights))
        raw_model_names = getattr(model, "names", None)
        if isinstance(raw_model_names, dict):
            try:
                indexed_model_names = {int(key): name for key, name in raw_model_names.items()}
            except (TypeError, ValueError) as exc:
                raise ValueError("Checkpoint class names must use contiguous integer IDs starting at 0.") from exc
            if sorted(indexed_model_names) != list(range(len(indexed_model_names))):
                raise ValueError("Checkpoint class names must use contiguous integer IDs starting at 0.")
            model_class_names = [indexed_model_names[index] for index in range(len(indexed_model_names))]
        elif isinstance(raw_model_names, list):
            model_class_names = raw_model_names
        else:
            raise ValueError("Checkpoint does not expose a valid class-name list.")
        if model_class_names != class_names:
            raise ValueError("Checkpoint class names do not match the dataset YAML class names and order.")

        validation_options: dict[str, Any] = {
            "split": split,
            "imgsz": imgsz,
            "conf": conf,
            "plots": True,
        }
        if project is not None:
            validation_options["project"] = str(project)
        if name is not None:
            validation_options["name"] = name
        if project is not None:
            runtime_data = ComponentYOLOTrainer.create_runtime_dataset_yaml(
                dataset,
                dataset_config,
                Path(project) / f"{name or split}_dataset.yaml",
            )
            metrics = model.val(data=str(runtime_data), **validation_options)
        else:
            with tempfile.TemporaryDirectory(prefix="rematrix-yolo-validation-") as temp_dir:
                runtime_data = ComponentYOLOTrainer.create_runtime_dataset_yaml(
                    dataset,
                    dataset_config,
                    Path(temp_dir) / "dataset.yaml",
                )
                metrics = model.val(data=str(runtime_data), **validation_options)

        box = getattr(metrics, "box", None)
        results_dict = getattr(metrics, "results_dict", {}) or {}
        per_class_ap50: dict[str, float] = {}
        if box is not None and hasattr(box, "ap50"):
            for idx, score in enumerate(box.ap50):
                cls_name = class_names[idx] if idx < len(class_names) else f"class_{idx}"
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
