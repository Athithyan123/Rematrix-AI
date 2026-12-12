from dataclasses import dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


def resolve_ai_path(raw_path: str | Path) -> Path:
    """Resolve model/artifact paths regardless of whether uvicorn runs from repo root or backend/."""
    candidate = Path(raw_path)
    if candidate.is_absolute() or candidate.exists():
        return candidate

    normalized = str(raw_path).replace("\\", "/")
    if normalized.startswith("../"):
        repo_relative = _REPO_ROOT / normalized[3:]
        if repo_relative.exists():
            return repo_relative
    repo_candidate = _REPO_ROOT / candidate
    if repo_candidate.exists():
        return repo_candidate
    return candidate


COMPONENT_CLASSES: tuple[str, ...] = (
    "RAM",
    "CPU",
    "Motherboard",
    "Capacitor",
    "Resistor",
    "Circuit board",
    "Power supply component",
    "Storage device",
    "Connector",
    "Electronic cable",
)

SURFACE_CONDITIONS: tuple[str, ...] = (
    "INTACT",
    "MINOR_OXIDATION",
    "SOLDER_STRESS",
    "THERMAL_DAMAGE",
)


@dataclass(slots=True)
class AIConfig:
    """Configuration for AI inference, model paths, and hardware device selection."""

    device: str = "auto"
    model_mode: str = "auto"  # "auto" | "weights" | "disabled"
    yolo_model_path: str = "../ai_engine/weights/pcb_yolo_best.pt"
    pytorch_defect_model_path: str = "../ai_engine/weights/defect_resnet18.pth"
    sklearn_reusability_model_path: str = "../ai_engine/weights/reusability_rf.joblib"
    sklearn_valuation_model_path: str = "../ai_engine/weights/valuation_regressor.joblib"
    sklearn_recommendation_rf_path: str = "../ai_engine/weights/recommendation_rf.joblib"
    xgboost_recommendation_path: str = "../ai_engine/weights/recommendation_xgb.joblib"
    detection_confidence_threshold: float = 0.35
    iou_threshold: float = 0.45
    image_size: int = 640
    component_classes: tuple[str, ...] = field(default=COMPONENT_CLASSES)
