from functools import lru_cache
import sys
from pathlib import Path

from app.core.config import settings

# Allow importing the standalone ai_engine package even before `pip install -e ../ai_engine`
_AI_ENGINE_ROOT = Path(__file__).resolve().parents[3] / "ai_engine"
if _AI_ENGINE_ROOT.exists() and str(_AI_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_AI_ENGINE_ROOT))

from ai_engine.assessment import (  # noqa: E402
    ConditionReusabilityClassifier,
    FunctionalTestInfo,
    PhysicalInspectionInfo,
)
from ai_engine.config import AIConfig, resolve_ai_path  # noqa: E402
from ai_engine.pipeline import CircuitRevivePipeline  # noqa: E402


class AIService:
    """Thin backend adapter delegating PCB inference, assessment, and optimization to ai_engine."""

    def __init__(self) -> None:
        self._config = AIConfig(
            device=settings.AI_DEVICE,
            model_mode=settings.AI_MODEL_MODE,
            yolo_model_path=settings.YOLO_MODEL_PATH,
            pytorch_defect_model_path=settings.PYTORCH_DEFECT_MODEL_PATH,
            sklearn_reusability_model_path=settings.SKLEARN_REUSABILITY_MODEL_PATH,
        )
        self._pipeline = CircuitRevivePipeline(config=self._config)
        self._condition_classifier = ConditionReusabilityClassifier(
            sklearn_model_path=settings.SKLEARN_ASSESSMENT_MODEL_PATH
        )

    @property
    def mode(self) -> str:
        return self._pipeline.status()["mode"]

    def get_status(self) -> dict:
        return self._pipeline.status()

    @property
    def model_path(self) -> Path:
        return resolve_ai_path(self._config.yolo_model_path)

    def analyze_pcb_image(
        self,
        image_path: str,
        board_type: str,
        annotated_output_path: str | None = None,
        component_crops_dir: str | None = None,
    ) -> dict:
        return self._pipeline.run(
            image_path=image_path,
            board_type=board_type,
            annotated_output_path=annotated_output_path,
            component_crops_dir=component_crops_dir,
        )

    def get_assessment_model_status(self) -> tuple[bool, str]:
        return self._condition_classifier.check_model_status()

    def assess_component_condition(
        self,
        *,
        component_name: str,
        component_category: str,
        image_path: str | None,
        damage_indicators: list[str],
        physical_inspection: dict,
        functional_test: dict,
    ):
        return self._condition_classifier.assess(
            component_name=component_name,
            component_category=component_category,
            image_path=image_path,
            damage_indicators=damage_indicators,
            physical_inspection=PhysicalInspectionInfo.from_dict(physical_inspection),
            functional_test=FunctionalTestInfo.from_dict(functional_test),
        )

    def optimize_recovery(
        self,
        components: list[dict],
        strategy: str = "MAX_VALUE_PER_MINUTE",
        max_minutes: float | None = None,
        min_reusability_score: float = 50.0,
    ) -> dict:
        return self._pipeline.optimize_recovery(
            components=components,
            strategy=strategy,
            max_minutes=max_minutes,
            min_reusability_score=min_reusability_score,
        )

    def _get_valuation_estimator(self):
        from ai_engine.valuation import RecoveryValueEstimator, RecoveryValueRegressor
        from app.core.config import get_settings

        if not hasattr(self, "_valuation_estimator"):
            settings = get_settings()
            regressor = RecoveryValueRegressor(model_path=settings.SKLEARN_VALUATION_MODEL_PATH)
            self._valuation_estimator = RecoveryValueEstimator(regressor=regressor)
        return self._valuation_estimator

    def get_valuation_model_status(self) -> tuple[bool, str]:
        return self._get_valuation_estimator().regressor.status()

    def estimate_recovery_values(self, items: list[dict]) -> dict:
        return self._get_valuation_estimator().estimate_batch(items)

    def _get_recommendation_explainer(self, preferred_algorithm: str = "auto"):
        from ai_engine.recommendations import RecommendationExplainer, RecoveryRecommendationClassifier
        from app.core.config import get_settings

        settings = get_settings()
        classifier = RecoveryRecommendationClassifier(
            rf_model_path=settings.SKLEARN_RECOMMENDATION_RF_PATH,
            xgb_model_path=settings.XGBOOST_RECOMMENDATION_PATH,
            preferred_algorithm=preferred_algorithm,
        )
        return RecommendationExplainer(classifier=classifier)

    def get_recommendation_model_status(self) -> dict:
        return self._get_recommendation_explainer("auto").classifier.status()

    def recommend_recovery_pathway(self, *, preferred_algorithm: str = "auto", **kwargs) -> dict:
        explainer = self._get_recommendation_explainer(preferred_algorithm=preferred_algorithm)
        return explainer.recommend_and_explain(**kwargs)


@lru_cache
def get_ai_service() -> AIService:
    return AIService()
