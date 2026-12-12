from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ai_engine.assessment.damage_analyzer import (
    DamageAnalysisResult,
    DamageIndicatorAnalyzer,
    FunctionalTestInfo,
    PhysicalInspectionInfo,
)
from ai_engine.config import resolve_ai_path
from ai_engine.assessment.image_features import ImageFeatureExtractor

ASSESSMENT_CATEGORIES: tuple[str, ...] = (
    "Potentially Reusable",
    "Requires Inspection",
    "Potentially Repairable",
    "Suitable for Material Recovery",
)


@dataclass(slots=True)
class ConditionAssessmentOutput:
    component_name: str
    component_category: str
    visual_condition: str
    electrical_status: str
    reusability_category: str
    confidence_score: float
    model_status: str
    is_trained_model: bool
    extracted_image_features: dict[str, Any]
    explanation: str
    suggested_next_action: str


class AssessmentModelInterface(ABC):
    """Abstract interface for electronic component reusability assessment models."""

    @abstractmethod
    def check_model_status(self) -> tuple[bool, str]:
        """Return (is_trained_model_loaded, status_label)."""

    @abstractmethod
    def assess(
        self,
        *,
        component_name: str,
        component_category: str,
        image_path: str | Path | None,
        damage_indicators: list[str],
        physical_inspection: PhysicalInspectionInfo,
        functional_test: FunctionalTestInfo,
    ) -> ConditionAssessmentOutput:
        """Run condition & reusability classification separating visual and functional evidence."""


class ConditionReusabilityClassifier(AssessmentModelInterface):
    """Scikit-learn / PyTorch assessment classifier with honest prototype mode when untrained."""

    def __init__(self, sklearn_model_path: str | Path = "../ai_engine/weights/assessment_rf.joblib") -> None:
        self.sklearn_model_path = resolve_ai_path(sklearn_model_path)
        self._model: Any = None

    def check_model_status(self) -> tuple[bool, str]:
        if self.sklearn_model_path.exists() and self.sklearn_model_path.is_file():
            try:
                import joblib  # noqa: PLC0415

                if self._model is None:
                    self._model = joblib.load(self.sklearn_model_path)
                return True, "trained_sklearn_model"
            except Exception:
                return False, "prototype_pending_training"
        return False, "prototype_pending_training"

    def assess(
        self,
        *,
        component_name: str,
        component_category: str,
        image_path: str | Path | None,
        damage_indicators: list[str],
        physical_inspection: PhysicalInspectionInfo,
        functional_test: FunctionalTestInfo,
    ) -> ConditionAssessmentOutput:
        image_features = (
            ImageFeatureExtractor.extract(image_path)
            if image_path
            else {
                "opencv_available": False,
                "dark_burn_pixel_ratio": 0.0,
                "oxidation_tint_ratio": 0.0,
                "edge_density": 0.0,
                "laplacian_sharpness": 0.0,
                "mean_brightness": 0.0,
                "visual_only_limitation": "No component image provided; assessed from inspection & test inputs.",
            }
        )

        damage_result = DamageIndicatorAnalyzer.analyze(
            image_features=image_features,
            damage_indicators=damage_indicators,
            physical=physical_inspection,
            functional=functional_test,
        )

        is_trained, model_status = self.check_model_status()
        if is_trained and self._model is not None:
            category, confidence = self._predict_with_trained_model(
                component_category=component_category,
                image_features=image_features,
                damage_result=damage_result,
                functional_test=functional_test,
            )
        else:
            category, confidence = self._prototype_classification(
                damage_result=damage_result,
                functional_test=functional_test,
            )

        explanation, next_action = self._build_guidance(
            component_name=component_name,
            component_category=component_category,
            reusability_category=category,
            damage_result=damage_result,
            functional_test=functional_test,
            is_trained=is_trained,
        )

        return ConditionAssessmentOutput(
            component_name=component_name,
            component_category=component_category,
            visual_condition=damage_result.visual_condition,
            electrical_status=damage_result.electrical_status,
            reusability_category=category,
            confidence_score=round(confidence, 4),
            model_status=model_status,
            is_trained_model=is_trained,
            extracted_image_features=image_features,
            explanation=explanation,
            suggested_next_action=next_action,
        )

    def _predict_with_trained_model(
        self,
        *,
        component_category: str,
        image_features: dict[str, Any],
        damage_result: DamageAnalysisResult,
        functional_test: FunctionalTestInfo,
    ) -> tuple[str, float]:
        vector = [[
            damage_result.visual_integrity_score / 100.0,
            float(len(damage_result.severe_damage_flags)),
            float(len(damage_result.repairable_damage_flags)),
            float(image_features.get("dark_burn_pixel_ratio", 0.0)),
            float(image_features.get("oxidation_tint_ratio", 0.0)),
            1.0 if functional_test.test_performed else 0.0,
            1.0 if functional_test.test_status == "PASSED" else 0.0,
            1.0 if functional_test.test_status == "FAILED" else 0.0,
        ]]
        predicted = str(self._model.predict(vector)[0])
        if predicted not in ASSESSMENT_CATEGORIES:
            predicted = "Requires Inspection"
        if hasattr(self._model, "predict_proba"):
            probs = self._model.predict_proba(vector)[0]
            confidence = float(max(probs))
        else:
            confidence = 0.75

        # Safety invariant: an electrically failed component can never be Potentially Reusable
        if functional_test.test_performed and functional_test.test_status == "FAILED":
            if predicted == "Potentially Reusable":
                predicted = "Suitable for Material Recovery"
        return predicted, confidence

    @staticmethod
    def _prototype_classification(
        *,
        damage_result: DamageAnalysisResult,
        functional_test: FunctionalTestInfo,
    ) -> tuple[str, float]:
        """Transparent rule-based prototype active only until labelled model weights are trained."""
        # 1. Irreversible physical/thermal damage -> Material Recovery
        if damage_result.severe_damage_flags:
            return "Suitable for Material Recovery", 0.84

        # 2. Failed electrical test -> Material Recovery or Repairable depending on physical clues
        if functional_test.test_performed and functional_test.test_status == "FAILED":
            if damage_result.repairable_damage_flags:
                return "Potentially Repairable", 0.74
            return "Suitable for Material Recovery", 0.82

        # 3. Repairable physical issues (oxidation, bent pins, heavy solder residue)
        if damage_result.repairable_damage_flags:
            return "Potentially Repairable", 0.76

        # 4. Marginal functional test or minor visual wear -> Requires Inspection
        if functional_test.test_performed and functional_test.test_status == "MARGINAL":
            return "Requires Inspection", 0.78
        if damage_result.visual_condition in {"Minor Surface Wear"}:
            return "Requires Inspection", 0.72

        # 5. Visually intact: distinguish verified functional pass vs photo/physical only
        if functional_test.test_performed and functional_test.test_status == "PASSED":
            return "Potentially Reusable", 0.89

        # Photo + physical inspection only: cannot verify electrical health, so confidence is bounded
        return "Potentially Reusable", 0.68

    @staticmethod
    def _build_guidance(
        *,
        component_name: str,
        component_category: str,
        reusability_category: str,
        damage_result: DamageAnalysisResult,
        functional_test: FunctionalTestInfo,
        is_trained: bool,
    ) -> tuple[str, str]:
        mode_note = (
            "Assessed using trained Scikit-learn reusability classifier."
            if is_trained
            else "Prototype rule-based assessment (trained ML model pending labelled training data)."
        )

        if functional_test.test_performed:
            elec_note = (
                f"Functional electrical test reported status '{functional_test.test_status}'."
                + (f" Notes: {functional_test.measured_notes}" if functional_test.measured_notes else "")
            )
        else:
            elec_note = (
                "No electrical or functional test data was provided. Note: a photograph cannot establish whether "
                "an electronic component is electrically functional."
            )

        visual_note = (
            f"Visual condition for '{component_name}' ({component_category}) is '{damage_result.visual_condition}' "
            f"(visual integrity {damage_result.visual_integrity_score}/100)."
        )
        if damage_result.severe_damage_flags:
            visual_note += f" Severe indicators detected: {', '.join(damage_result.severe_damage_flags)}."
        elif damage_result.repairable_damage_flags:
            visual_note += f" Repairable indicators detected: {', '.join(damage_result.repairable_damage_flags)}."

        explanation = f"{visual_note} {elec_note} {mode_note}"

        actions = {
            "Potentially Reusable": (
                "Proceed with bench electrical verification (ESR, continuity, or functional load test) before inventory resale."
                if not functional_test.test_performed
                else "Passed both visual inspection and functional testing; clear for direct reuse or ESD-safe stock."
            ),
            "Requires Inspection": (
                "Perform magnified solder-joint inspection and bench parameter measurement (multimeter / LCR / curve tracer) "
                "before approving reuse."
            ),
            "Potentially Repairable": (
                "Route to electronics rework bench: clean oxidation/flux residue, straighten pins or re-tin contacts, "
                "then run a full functional electrical test."
            ),
            "Suitable for Material Recovery": (
                "Do not reuse in live circuits. Route safely to certified material recovery for copper, gold, and silicon "
                "reclamation and hazardous material handling."
            ),
        }
        return explanation, actions[reusability_category]
