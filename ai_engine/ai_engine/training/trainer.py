from dataclasses import dataclass, field
import json
from pathlib import Path
import shutil
from typing import Any
import yaml

from ai_engine.datasets.augmentation import YOLOAugmentationConfig


@dataclass(slots=True)
class TrainingConfig:
    dataset_yaml: Path
    hyperparams_yaml: Path | None = None
    base_model: str = "yolov8n.pt"
    output_weights_path: Path = Path("weights/pcb_yolo_best.pt")
    runs_dir: Path = Path("runs/component_detection")
    run_name: str = "rematrix_yolo"
    epochs: int = 100
    imgsz: int = 640
    batch: int = 16
    patience: int = 20
    optimizer: str = "AdamW"
    lr0: float = 0.002
    device: str = "auto"
    augmentation: YOLOAugmentationConfig = field(default_factory=YOLOAugmentationConfig)

    @classmethod
    def from_yaml(
        cls,
        dataset_yaml: str | Path,
        hyperparams_yaml: str | Path | None = None,
        output_weights_path: str | Path = "weights/pcb_yolo_best.pt",
    ) -> "TrainingConfig":
        cfg = cls(
            dataset_yaml=Path(dataset_yaml),
            hyperparams_yaml=Path(hyperparams_yaml) if hyperparams_yaml else None,
            output_weights_path=Path(output_weights_path),
        )
        if hyperparams_yaml and Path(hyperparams_yaml).exists():
            raw = yaml.safe_load(Path(hyperparams_yaml).read_text(encoding="utf-8")) or {}
            cfg.base_model = raw.get("base_model", cfg.base_model)
            cfg.imgsz = int(raw.get("imgsz", cfg.imgsz))
            cfg.epochs = int(raw.get("epochs", cfg.epochs))
            cfg.batch = int(raw.get("batch", cfg.batch))
            cfg.patience = int(raw.get("patience", cfg.patience))
            cfg.optimizer = raw.get("optimizer", cfg.optimizer)
            cfg.lr0 = float(raw.get("lr0", cfg.lr0))
            aug = raw.get("augmentation", {})
            cfg.augmentation = YOLOAugmentationConfig(
                hsv_h=float(aug.get("hsv_h", cfg.augmentation.hsv_h)),
                hsv_s=float(aug.get("hsv_s", cfg.augmentation.hsv_s)),
                hsv_v=float(aug.get("hsv_v", cfg.augmentation.hsv_v)),
                degrees=float(aug.get("degrees", cfg.augmentation.degrees)),
                translate=float(aug.get("translate", cfg.augmentation.translate)),
                scale=float(aug.get("scale", cfg.augmentation.scale)),
                shear=float(aug.get("shear", cfg.augmentation.shear)),
                flipud=float(aug.get("flipud", cfg.augmentation.flipud)),
                fliplr=float(aug.get("fliplr", cfg.augmentation.fliplr)),
                mosaic=float(aug.get("mosaic", cfg.augmentation.mosaic)),
                mixup=float(aug.get("mixup", cfg.augmentation.mixup)),
            )
        return cfg


class ComponentYOLOTrainer:
    """Trains Ultralytics YOLO on the 10-class electronic component dataset using PyTorch."""

    @staticmethod
    def resolve_device(requested: str = "auto") -> str:
        if requested != "auto":
            return requested
        import torch  # noqa: PLC0415

        return "0" if torch.cuda.is_available() else "cpu"

    @staticmethod
    def validate_dataset_yaml(dataset_yaml: Path) -> dict[str, Any]:
        if not dataset_yaml.exists():
            raise FileNotFoundError(f"Dataset YAML configuration not found: '{dataset_yaml}'.")

        parsed = yaml.safe_load(dataset_yaml.read_text(encoding="utf-8")) or {}
        if "names" not in parsed or "train" not in parsed or "val" not in parsed:
            raise ValueError(f"Dataset YAML '{dataset_yaml}' must define 'train', 'val', and 'names'.")

        base_path = Path(parsed.get("path", dataset_yaml.parent))
        if not base_path.is_absolute():
            base_path = (dataset_yaml.parent / base_path).resolve()

        train_dir = base_path / parsed["train"]
        val_dir = base_path / parsed["val"]
        if not train_dir.exists() or not any(train_dir.iterdir()):
            raise FileNotFoundError(f"Training image directory is missing or empty: '{train_dir}'.")
        if not val_dir.exists() or not any(val_dir.iterdir()):
            raise FileNotFoundError(f"Validation image directory is missing or empty: '{val_dir}'.")
        return parsed

    def train(self, config: TrainingConfig) -> dict[str, Any]:
        self.validate_dataset_yaml(config.dataset_yaml)

        try:
            from ultralytics import YOLO  # noqa: PLC0415
        except ImportError as exc:
            raise RuntimeError(
                "Ultralytics YOLO is not installed. Install ai_engine/requirements.txt before training."
            ) from exc

        device = self.resolve_device(config.device)
        model = YOLO(config.base_model)
        aug_params = config.augmentation.to_dict()

        results = model.train(
            data=str(config.dataset_yaml),
            epochs=config.epochs,
            imgsz=config.imgsz,
            batch=config.batch,
            patience=config.patience,
            optimizer=config.optimizer,
            lr0=config.lr0,
            device=device,
            project=str(config.runs_dir),
            name=config.run_name,
            exist_ok=True,
            **aug_params,
        )

        save_dir = Path(getattr(results, "save_dir", config.runs_dir / config.run_name))
        best_pt = save_dir / "weights" / "best.pt"
        if best_pt.exists():
            config.output_weights_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(best_pt), str(config.output_weights_path))

        recorded_metrics = {
            k: float(v)
            for k, v in getattr(results, "results_dict", {}).items()
            if isinstance(v, (int, float))
        }
        summary = {
            "device": device,
            "epochs": config.epochs,
            "dataset_yaml": str(config.dataset_yaml),
            "exported_weights": str(config.output_weights_path) if best_pt.exists() else None,
            "recorded_metrics": recorded_metrics,
        }
        summary_path = save_dir / "training_summary.json"
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary
