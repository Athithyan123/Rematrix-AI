from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float
    x_center_norm: float | None = None
    y_center_norm: float | None = None
    width_norm: float | None = None
    height_norm: float | None = None

    @classmethod
    def from_xyxy(cls, x1: float, y1: float, x2: float, y2: float, img_width: int, img_height: int) -> "BoundingBox":
        safe_w = max(1, img_width)
        safe_h = max(1, img_height)
        bw = max(0.0, x2 - x1)
        bh = max(0.0, y2 - y1)
        return cls(
            x1=round(float(x1), 2),
            y1=round(float(y1), 2),
            x2=round(float(x2), 2),
            y2=round(float(y2), 2),
            x_center_norm=round(float((x1 + x2) / 2.0 / safe_w), 6),
            y_center_norm=round(float((y1 + y2) / 2.0 / safe_h), 6),
            width_norm=round(float(bw / safe_w), 6),
            height_norm=round(float(bh / safe_h), 6),
        )

    def to_dict(self) -> dict[str, float | None]:
        return asdict(self)


@dataclass(slots=True)
class DetectedComponent:
    label: str
    category: str
    confidence: float
    bbox: BoundingBox
    class_id: int = 0
    surface_condition: str = "INTACT"
    defect_probability: float = 0.0
    crop_features: dict[str, float] = field(default_factory=dict)


@dataclass(slots=True)
class AssessedComponent:
    detection: DetectedComponent
    reusability_score: float
    disposition: str
    estimated_value_usd: float
    shap_values: list[dict[str, Any]]
    lime_explanation: list[dict[str, Any]]
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "class_id": self.detection.class_id,
            "label": self.detection.label,
            "category": self.detection.category,
            "confidence": round(self.detection.confidence, 4),
            "bbox": self.detection.bbox.to_dict(),
            "surface_condition": self.detection.surface_condition,
            "defect_probability": round(self.detection.defect_probability, 4),
            "reusability_score": round(self.reusability_score, 2),
            "disposition": self.disposition,
            "estimated_value_usd": round(self.estimated_value_usd, 2),
            "shap_values": self.shap_values,
            "lime_explanation": self.lime_explanation,
            "rationale": self.rationale,
        }
