from dataclasses import dataclass, field
import json
from pathlib import Path
import shutil
from typing import Any
import yaml

from ai_engine.config import COMPONENT_CLASSES
from ai_engine.datasets.augmentation import YOLOAugmentationConfig
from ai_engine.datasets.cleaner import DatasetCleaner, SUPPORTED_IMAGE_EXTENSIONS

_AI_ENGINE_ROOT = Path(__file__).resolve().parents[2]
_APPLICATION_WEIGHTS_PATH = _AI_ENGINE_ROOT / "weights" / "pcb_yolo_best.pt"


def _resolve_ai_engine_path(raw_path: str | Path) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate.resolve()
    if candidate.exists():
        return candidate.resolve()
    return (_AI_ENGINE_ROOT / candidate).resolve()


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
    workers: int | None = None
    resume: bool = False

    @classmethod
    def from_yaml(
        cls,
        dataset_yaml: str | Path,
        hyperparams_yaml: str | Path | None = None,
        output_weights_path: str | Path | None = None,
    ) -> "TrainingConfig":
        dataset_path = _resolve_ai_engine_path(dataset_yaml)
        hyperparams_path = _resolve_ai_engine_path(hyperparams_yaml) if hyperparams_yaml else None
        cfg = cls(
            dataset_yaml=dataset_path,
            hyperparams_yaml=hyperparams_path,
            output_weights_path=_resolve_ai_engine_path("weights/pcb_yolo_best.pt"),
            runs_dir=_resolve_ai_engine_path("runs/component_detection"),
        )
        if hyperparams_path is not None:
            if not hyperparams_path.is_file():
                raise FileNotFoundError(f"Training hyperparameter YAML not found: '{hyperparams_path}'.")
            raw = yaml.safe_load(hyperparams_path.read_text(encoding="utf-8")) or {}
            cfg.base_model = raw.get("base_model", cfg.base_model)
            cfg.imgsz = int(raw.get("imgsz", cfg.imgsz))
            cfg.epochs = int(raw.get("epochs", cfg.epochs))
            cfg.batch = int(raw.get("batch", cfg.batch))
            if "workers" in raw:
                cfg.workers = int(raw["workers"])
            cfg.patience = int(raw.get("patience", cfg.patience))
            cfg.optimizer = raw.get("optimizer", cfg.optimizer)
            cfg.lr0 = float(raw.get("lr0", cfg.lr0))
            cfg.device = raw.get("device", cfg.device)
            cfg.runs_dir = _resolve_ai_engine_path(raw.get("runs_dir", cfg.runs_dir))
            cfg.run_name = raw.get("run_name", cfg.run_name)
            cfg.output_weights_path = _resolve_ai_engine_path(
                raw.get("output_weights_path", cfg.output_weights_path)
            )
            cfg.resume = bool(raw.get("resume", cfg.resume))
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
        if output_weights_path is not None:
            cfg.output_weights_path = _resolve_ai_engine_path(output_weights_path)
        return cfg


class ComponentYOLOTrainer:
    """Train Ultralytics YOLO using the class schema declared by the dataset YAML."""

    @staticmethod
    def resolve_device(requested: str = "auto") -> str:
        if requested != "auto":
            return requested
        import torch  # noqa: PLC0415

        return "0" if torch.cuda.is_available() else "cpu"

    @staticmethod
    def dataset_class_names(dataset_config: dict[str, Any]) -> list[str]:
        """Return validated class names in class-ID order from a YOLO data config."""
        raw_names = dataset_config.get("names")
        if isinstance(raw_names, dict):
            indexed_names: dict[int, Any] = {}
            try:
                for key, value in raw_names.items():
                    if isinstance(key, bool) or not isinstance(key, (int, str)):
                        raise ValueError
                    if isinstance(key, str) and not key.isdecimal():
                        raise ValueError
                    class_id = int(key)
                    if class_id in indexed_names:
                        raise ValueError
                    indexed_names[class_id] = value
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "Dataset YAML class names must use unique contiguous integer IDs starting at 0."
                ) from exc
            if sorted(indexed_names) != list(range(len(indexed_names))):
                raise ValueError(
                    "Dataset YAML class names must use contiguous integer IDs starting at 0."
                )
            names = [indexed_names[index] for index in range(len(indexed_names))]
        elif isinstance(raw_names, list):
            names = raw_names
        else:
            raise ValueError("Dataset YAML 'names' must be a list or integer-keyed mapping.")

        if (
            not names
            or any(not isinstance(name, str) or not name.strip() for name in names)
            or len(set(names)) != len(names)
        ):
            raise ValueError("Dataset YAML class names must be non-empty, unique strings.")

        num_classes = dataset_config.get("nc", len(names))
        if isinstance(num_classes, bool) or not isinstance(num_classes, int) or num_classes != len(names):
            raise ValueError("Dataset YAML 'nc' must match the number of class names.")
        return names

    @staticmethod
    def dataset_root(dataset_yaml: str | Path, dataset_config: dict[str, Any]) -> Path:
        raw_base_path = dataset_config.get("path", ".")
        if not isinstance(raw_base_path, str) or not raw_base_path.strip():
            raise ValueError("Dataset YAML 'path' must be a non-empty path string.")
        base_path = Path(raw_base_path)
        if not base_path.is_absolute():
            base_path = (Path(dataset_yaml).resolve().parent / base_path).resolve()
        return base_path

    @staticmethod
    def create_runtime_dataset_yaml(
        dataset_yaml: str | Path,
        dataset_config: dict[str, Any],
        output_yaml: str | Path,
    ) -> Path:
        """Write a separate YAML with absolute split paths for Ultralytics."""
        dataset_root = ComponentYOLOTrainer.dataset_root(dataset_yaml, dataset_config)
        runtime_config = dict(dataset_config)
        runtime_config["path"] = str(dataset_root)
        for split in ("train", "val", "test"):
            raw_split = runtime_config.get(split)
            if isinstance(raw_split, str):
                split_path = Path(raw_split)
                if not split_path.is_absolute():
                    split_path = dataset_root / split_path
                runtime_config[split] = str(split_path.resolve())

        runtime_yaml = _resolve_ai_engine_path(output_yaml)
        serialized = yaml.safe_dump(runtime_config, sort_keys=False)
        if runtime_yaml.exists():
            if not runtime_yaml.is_file() or runtime_yaml.read_text(encoding="utf-8") != serialized:
                raise FileExistsError(f"Refusing to overwrite a different runtime dataset YAML: '{runtime_yaml}'.")
        else:
            runtime_yaml.parent.mkdir(parents=True, exist_ok=True)
            runtime_yaml.write_text(serialized, encoding="utf-8")
        return runtime_yaml

    @staticmethod
    def validate_dataset_yaml(dataset_yaml: Path) -> dict[str, Any]:
        if not dataset_yaml.exists():
            raise FileNotFoundError(f"Dataset YAML configuration not found: '{dataset_yaml}'.")

        parsed = yaml.safe_load(dataset_yaml.read_text(encoding="utf-8")) or {}
        if not isinstance(parsed, dict):
            raise ValueError(f"Dataset YAML '{dataset_yaml}' must contain a mapping.")
        if "names" not in parsed or "train" not in parsed or "val" not in parsed:
            raise ValueError(f"Dataset YAML '{dataset_yaml}' must define 'train', 'val', and 'names'.")
        names = ComponentYOLOTrainer.dataset_class_names(parsed)
        for key in ("train", "val"):
            if not isinstance(parsed[key], str) or not parsed[key].strip():
                raise ValueError(f"Dataset YAML '{key}' must be a non-empty relative or absolute path.")

        base_path = ComponentYOLOTrainer.dataset_root(dataset_yaml, parsed)

        train_dir = base_path / parsed["train"]
        val_dir = base_path / parsed["val"]
        has_train_images = train_dir.exists() and any(
            p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS for p in train_dir.iterdir()
        )
        has_val_images = val_dir.exists() and any(
            p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS for p in val_dir.iterdir()
        )
        if not has_train_images:
            raise FileNotFoundError(f"Training image directory is missing or empty: '{train_dir}'.")
        if not has_val_images:
            raise FileNotFoundError(f"Validation image directory is missing or empty: '{val_dir}'.")
        audit = DatasetCleaner(num_classes=len(names)).audit_and_clean(base_path)
        if not audit.valid:
            raise ValueError(
                "YOLO dataset failed integrity validation; training is blocked. "
                f"Audit: {audit.to_dict()}"
            )
        return parsed

    @staticmethod
    def _targets_application_weights(weights_path: str | Path) -> bool:
        candidate = Path(weights_path)
        resolved_candidates = {candidate.resolve()}
        if not candidate.is_absolute():
            resolved_candidates.add((_AI_ENGINE_ROOT / candidate).resolve())
        return _APPLICATION_WEIGHTS_PATH.resolve() in resolved_candidates

    def train(self, config: TrainingConfig) -> dict[str, Any]:
        dataset_config = self.validate_dataset_yaml(config.dataset_yaml)
        class_names = self.dataset_class_names(dataset_config)
        if class_names != list(COMPONENT_CLASSES) and self._targets_application_weights(
            config.output_weights_path
        ):
            raise ValueError(
                "Non-application dataset runs must write to an experiment checkpoint path, "
                "not the application's pcb_yolo_best.pt."
            )

        try:
            from ultralytics import YOLO  # noqa: PLC0415
        except ImportError as exc:
            raise RuntimeError(
                "Ultralytics YOLO is not installed. Install ai_engine/requirements.txt before training."
            ) from exc

        device = self.resolve_device(config.device)
        if config.resume:
            resume_checkpoint = config.runs_dir / config.run_name / "weights" / "last.pt"
            if not resume_checkpoint.is_file():
                raise FileNotFoundError(
                    f"Cannot resume training; checkpoint not found at '{resume_checkpoint}'."
                )
            model = YOLO(str(resume_checkpoint))
        else:
            model = YOLO(config.base_model)
        aug_params = config.augmentation.to_dict()

        train_options: dict[str, Any] = {
            "data": str(config.dataset_yaml),
            "epochs": config.epochs,
            "imgsz": config.imgsz,
            "batch": config.batch,
            "patience": config.patience,
            "optimizer": config.optimizer,
            "lr0": config.lr0,
            "device": device,
            "project": str(config.runs_dir),
            "name": config.run_name,
            "exist_ok": True,
            "cache": False,
            "plots": True,
            **aug_params,
        }
        if config.resume:
            train_options["resume"] = True
        if config.workers is not None:
            train_options["workers"] = config.workers
        runtime_dataset_yaml = self.create_runtime_dataset_yaml(
            config.dataset_yaml,
            dataset_config,
            config.runs_dir / f"{config.run_name}_dataset.yaml",
        )
        train_options["data"] = str(runtime_dataset_yaml)

        results = model.train(
            **train_options,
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
            "runtime_dataset_yaml": str(runtime_dataset_yaml),
            "exported_weights": str(config.output_weights_path) if best_pt.exists() else None,
            "recorded_metrics": recorded_metrics,
        }
        summary_path = save_dir / "training_summary.json"
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary
