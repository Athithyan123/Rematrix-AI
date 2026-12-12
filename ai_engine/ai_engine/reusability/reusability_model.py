from pathlib import Path
from typing import Any

from ai_engine.config import AIConfig, resolve_ai_path
from ai_engine.reusability.feature_extractor import FEATURE_NAMES, FeatureExtractor


class ReusabilityScorer:
    """Scikit-learn regressor/classifier wrapper predicting component reusability (0-100) and disposition."""

    def __init__(self, config: AIConfig) -> None:
        self.config = config
        self._model: Any = None

    def load_model(self) -> bool:
        model_path = resolve_ai_path(self.config.sklearn_reusability_model_path)
        if not model_path.exists():
            return False
        import joblib  # noqa: PLC0415

        self._model = joblib.load(model_path)
        return True

    @property
    def model(self) -> Any:
        return self._model

    @staticmethod
    def map_disposition(score: float) -> str:
        if score >= 75.0:
            return "DIRECT_REUSE"
        if score >= 45.0:
            return "REFURBISH"
        return "MATERIAL_RECYCLE"

    def predict(self, features: dict[str, float]) -> tuple[float, str, float]:
        if self.config.model_mode == "weights":
            if self._model is None and not self.load_model():
                raise FileNotFoundError(
                    f"Scikit-learn reusability model not found at '{self.config.sklearn_reusability_model_path}'."
                )
            vector = [FeatureExtractor.to_ordered_vector(features)]
            score = float(max(0.0, min(100.0, self._model.predict(vector)[0])))
        else:
            # Interpretable linear baseline until trained Scikit-learn ensemble artifact is provided
            weighted = (
                features["pin_integrity"] * 40.0
                + features["package_intactness"] * 30.0
                + features["detection_confidence"] * 20.0
                + (1.0 - features["defect_probability"]) * 25.0
                - features["thermal_burn_index"] * 18.0
                - features["oxidation_ratio"] * 12.0
            )
            score = float(max(0.0, min(100.0, weighted)))

        disposition = self.map_disposition(score)
        salvage_factor = 1.0 if disposition == "DIRECT_REUSE" else 0.65 if disposition == "REFURBISH" else 0.15
        estimated_value_usd = round(features["category_value_prior"] * salvage_factor, 2)
        return round(score, 2), disposition, estimated_value_usd

    @staticmethod
    def feature_names() -> tuple[str, ...]:
        return FEATURE_NAMES
