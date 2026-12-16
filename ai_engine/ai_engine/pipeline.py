from typing import Any

from ai_engine.config import AIConfig
from ai_engine.explainability.lime_explainer import LIMEExplainerWrapper
from ai_engine.explainability.shap_explainer import SHAPExplainerWrapper
from ai_engine.optimization.recovery_optimizer import RecoveryOptimizer
from ai_engine.preprocessing.image_processor import PCBImagePreprocessor
from ai_engine.reusability.feature_extractor import FeatureExtractor
from ai_engine.reusability.reusability_model import ReusabilityScorer
from ai_engine.schemas import AssessedComponent
from ai_engine.vision.annotator import ComponentAnnotator
from ai_engine.vision.pytorch_classifier import PyTorchDefectClassifier
from ai_engine.vision.yolo_detector import YOLOComponentDetector


class ReMatriXPipeline:
    """Unified multi-stage AI pipeline: OpenCV -> YOLO -> PyTorch -> Sklearn -> SHAP/LIME -> Optimizer."""

    def __init__(self, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig()
        self.preprocessor = PCBImagePreprocessor()
        self.detector = YOLOComponentDetector(self.config)
        self.defect_classifier = PyTorchDefectClassifier(self.config)
        self.reusability_scorer = ReusabilityScorer(self.config)
        self.shap_explainer = SHAPExplainerWrapper(model=self.reusability_scorer.model)
        self.lime_explainer = LIMEExplainerWrapper()
        self.optimizer = RecoveryOptimizer()

    def status(self) -> dict[str, Any]:
        model_info = self.detector.get_model_info()
        available = bool(model_info["ai_available"])
        return {
            "mode": "weights_ready" if available else "model_unavailable",
            "ai_available": available,
            "unavailable_reason": model_info["unavailable_reason"],
            "device": self.config.device,
            "model_name": model_info["model_name"],
            "target_classes": (
                model_info["supported_classes"]
                if available
                else list(self.config.component_classes)
            ),
            "model_class_names": model_info["supported_classes"],
            "class_count": model_info["class_count"],
            "modules": [
                "opencv_preprocessor",
                "yolo_component_detector",
                "opencv_component_annotator",
                "pytorch_defect_classifier",
                "sklearn_reusability_scorer",
                "shap_explainer",
                "lime_explainer",
                "recovery_optimizer",
            ],
        }

    def run(
        self,
        image_path: str,
        board_type: str = "Motherboard",
        annotated_output_path: str | None = None,
    ) -> dict[str, Any]:
        preprocessed = self.preprocessor.load_and_enhance(image_path)
        available, unavailable_reason = self.detector.check_availability()

        if not available:
            return {
                "ai_available": False,
                "model_mode": "model_unavailable",
                "unavailable_reason": unavailable_reason,
                "image_width": preprocessed.width,
                "image_height": preprocessed.height,
                "preprocessing_applied": preprocessed.preprocessing_applied,
                "total_component_count": 0,
                "component_names": [],
                "bounding_boxes": [],
                "confidence_scores": [],
                "confidence_summary": YOLOComponentDetector.summarize_confidence([]),
                "annotated_image_path": None,
                "components": [],
                "recovery_summary": {
                    "strategy": "MAX_VALUE_PER_MINUTE",
                    "total_estimated_value_usd": 0.0,
                    "total_estimated_minutes": 0.0,
                    "sequence": [],
                },
            }

        detections = self.detector.detect(
            image_array=preprocessed.image_array,
            width=preprocessed.width,
            height=preprocessed.height,
        )
        confidence_summary = YOLOComponentDetector.summarize_confidence(detections)

        saved_annotated_path: str | None = None
        if annotated_output_path:
            out = ComponentAnnotator.annotate_and_save(
                source_image_path=image_path,
                output_image_path=annotated_output_path,
                detections=detections,
            )
            saved_annotated_path = str(out)

        assessed_dicts: list[dict[str, Any]] = []
        for detection in detections:
            crop = self.preprocessor.crop_roi(
                preprocessed.image_array,
                detection.bbox.x1,
                detection.bbox.y1,
                detection.bbox.x2,
                detection.bbox.y2,
            )
            inspected = self.defect_classifier.inspect_crop(detection, crop)
            features = FeatureExtractor.build_feature_dict(inspected, board_type=board_type)
            score, disposition, est_value = self.reusability_scorer.predict(features)
            reusability_is_trained = self.reusability_scorer.model is not None
            shap_vals = self.shap_explainer.explain(features, model=self.reusability_scorer.model)
            lime_vals = self.lime_explainer.explain(features)

            rationale = (
                f"Component '{inspected.label}' graded {disposition} ({score}/100) with "
                f"surface condition '{inspected.surface_condition}' and estimated salvage value ${est_value:.2f}."
            )
            assessed = AssessedComponent(
                detection=inspected,
                reusability_score=score,
                disposition=disposition,
                estimated_value_usd=est_value,
                shap_values=shap_vals,
                lime_explanation=lime_vals,
                rationale=rationale,
                reusability_is_trained=reusability_is_trained,
            )
            assessed_dicts.append(assessed.to_dict())

        recovery_summary = self.optimizer.optimize(assessed_dicts)
        model_info = self.detector.get_model_info()
        component_counts: dict[str, int] = {}
        for item in assessed_dicts:
            component_name = (
                item.get("canonical_category")
                or item.get("model_class")
                or item["category"]
            )
            component_counts[component_name] = component_counts.get(component_name, 0) + 1

        return {
            "ai_available": True,
            "model_mode": "weights",
            "model_name": model_info["model_name"],
            "model_class_names": model_info["supported_classes"],
            "unavailable_reason": None,
            "image_width": preprocessed.width,
            "image_height": preprocessed.height,
            "preprocessing_applied": preprocessed.preprocessing_applied,
            "total_component_count": len(assessed_dicts),
            "component_names": [item["category"] for item in assessed_dicts],
            "component_counts": component_counts,
            "bounding_boxes": [item["bbox"] for item in assessed_dicts],
            "confidence_scores": [item["confidence"] for item in assessed_dicts],
            "confidence_summary": confidence_summary,
            "annotated_image_path": saved_annotated_path,
            "components": assessed_dicts,
            "recovery_summary": recovery_summary,
        }

    def optimize_recovery(
        self,
        components: list[dict[str, Any]],
        strategy: str = "MAX_VALUE_PER_MINUTE",
        max_minutes: float | None = None,
        min_reusability_score: float = 50.0,
    ) -> dict[str, Any]:
        return self.optimizer.optimize(
            components=components,
            strategy=strategy,
            max_minutes=max_minutes,
            min_reusability_score=min_reusability_score,
        )


CircuitRevivePipeline = ReMatriXPipeline
