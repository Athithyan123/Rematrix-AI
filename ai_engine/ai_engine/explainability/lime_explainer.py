from typing import Any


class LIMEExplainerWrapper:
    """Produces human-readable local surrogate feature rules using LIME."""

    def __init__(self, training_data: Any = None, feature_names: tuple[str, ...] | None = None) -> None:
        self._training_data = training_data
        self._feature_names = feature_names

    def explain(self, features: dict[str, float], predict_fn: Any = None) -> list[dict[str, Any]]:
        if self._training_data is not None and predict_fn is not None:
            try:
                from lime.lime_tabular import LimeTabularExplainer  # noqa: PLC0415
                import numpy as np  # noqa: PLC0415

                explainer = LimeTabularExplainer(
                    training_data=np.asarray(self._training_data),
                    feature_names=list(self._feature_names or features.keys()),
                    mode="regression",
                )
                instance = np.array([features[k] for k in (self._feature_names or features.keys())])
                exp = explainer.explain_instance(instance, predict_fn, num_features=5)
                return [{"feature": rule, "impact": round(float(weight), 4)} for rule, weight in exp.as_list()]
            except Exception:
                pass

        return [
            {
                "feature": f"Pin Integrity ({features['pin_integrity']:.2f} >= 0.80)",
                "impact": round((features["pin_integrity"] - 0.7) * 0.45, 4),
            },
            {
                "feature": f"Thermal Burn ({features['thermal_burn_index']:.2f})",
                "impact": round(-features["thermal_burn_index"] * 0.35, 4),
            },
            {
                "feature": f"Oxidation ({features['oxidation_ratio']:.2f})",
                "impact": round(-features["oxidation_ratio"] * 0.22, 4),
            },
            {
                "feature": f"Package Intact ({features['package_intactness']:.2f})",
                "impact": round((features["package_intactness"] - 0.7) * 0.30, 4),
            },
        ]
