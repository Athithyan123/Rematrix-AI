from ai_engine.schemas import DetectedComponent

FEATURE_NAMES: tuple[str, ...] = (
    "detection_confidence",
    "defect_probability",
    "pin_integrity",
    "thermal_burn_index",
    "oxidation_ratio",
    "package_intactness",
    "category_value_prior",
)

CATEGORY_BASE_VALUE_USD: dict[str, float] = {
    "RAM": 9.5,
    "CPU": 16.0,
    "Motherboard": 14.0,
    "Capacitor": 1.2,
    "Resistor": 0.25,
    "Circuit board": 6.5,
    "Power supply component": 3.2,
    "Storage device": 11.0,
    "Connector": 1.1,
    "Electronic cable": 0.9,
}


class FeatureExtractor:
    """Transforms vision detections and ROI metrics into ordered tabular feature vectors."""

    @staticmethod
    def build_feature_dict(detection: DetectedComponent, board_type: str = "") -> dict[str, float]:
        crop = detection.crop_features
        base_value = CATEGORY_BASE_VALUE_USD.get(detection.category, 1.5)
        board_multiplier = 1.1 if "Motherboard" in board_type else 1.0

        return {
            "detection_confidence": float(detection.confidence),
            "defect_probability": float(detection.defect_probability),
            "pin_integrity": float(crop.get("pin_integrity", 0.9)),
            "thermal_burn_index": float(crop.get("thermal_burn_index", 0.1)),
            "oxidation_ratio": float(crop.get("oxidation_ratio", 0.08)),
            "package_intactness": float(crop.get("package_intactness", 0.92)),
            "category_value_prior": round(base_value * board_multiplier, 2),
        }

    @staticmethod
    def to_ordered_vector(features: dict[str, float]) -> list[float]:
        return [float(features[name]) for name in FEATURE_NAMES]
