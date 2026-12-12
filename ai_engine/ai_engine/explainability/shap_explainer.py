from typing import Any

from ai_engine.reusability.feature_extractor import FEATURE_NAMES, FeatureExtractor

FEATURE_LABELS: dict[str, str] = {
    "detection_confidence": "Detection Confidence",
    "defect_probability": "Surface Defect Prob.",
    "pin_integrity": "Pin Integrity Index",
    "thermal_burn_index": "Thermal Burn Score",
    "oxidation_ratio": "Oxidation Ratio",
    "package_intactness": "Package Intactness",
    "category_value_prior": "Market Demand Prior",
}


class SHAPExplainerWrapper:
    """Computes SHAP feature attributions for scikit-learn reusability models."""

    def __init__(self, model: Any = None) -> None:
        self._model = model
        self._explainer: Any = None

    def explain(self, features: dict[str, float], model: Any = None) -> list[dict[str, Any]]:
        active_model = model if model is not None else self._model
        if active_model is not None:
            try:
                import numpy as np  # noqa: PLC0415
                import shap  # noqa: PLC0415

                if self._explainer is None or active_model is not self._model:
                    self._model = active_model
                    self._explainer = shap.TreeExplainer(active_model)
                vector = np.array([FeatureExtractor.to_ordered_vector(features)])
                shap_vals = self._explainer.shap_values(vector)
                row = shap_vals[0] if isinstance(shap_vals, list) else shap_vals
                values = row[0] if hasattr(row[0], "__iter__") else row
                return [
                    {"feature": FEATURE_LABELS.get(name, name), "impact": round(float(val), 4)}
                    for name, val in zip(FEATURE_NAMES, values)
                ]
            except Exception:
                # Fall through to deterministic baseline feature contributions if explainer init fails
                pass

        # Baseline attribution weights aligned with the linear baseline scorer
        contributions = {
            "pin_integrity": (features["pin_integrity"] - 0.75) * 0.40,
            "package_intactness": (features["package_intactness"] - 0.75) * 0.30,
            "defect_probability": -(features["defect_probability"] - 0.15) * 0.35,
            "thermal_burn_index": -features["thermal_burn_index"] * 0.25,
            "oxidation_ratio": -features["oxidation_ratio"] * 0.18,
            "detection_confidence": (features["detection_confidence"] - 0.80) * 0.20,
        }
        return [
            {"feature": FEATURE_LABELS[k], "impact": round(v, 4)}
            for k, v in contributions.items()
        ]
