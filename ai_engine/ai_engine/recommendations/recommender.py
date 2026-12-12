"""Feature engineering and ML recovery pathway classifier (Random Forest / XGBoost / Prototype)."""

import math
from pathlib import Path
from typing import Any

from ai_engine.config import resolve_ai_path

RECOVERY_CATEGORIES: tuple[str, ...] = (
    "Reuse",
    "Repair",
    "Refurbishment",
    "Recycling",
)

RECOMMENDATION_FEATURE_NAMES: tuple[str, ...] = (
    "condition_integrity_score",
    "reusability_index",
    "functional_verified_pass",
    "functional_test_marginal",
    "functional_test_failed",
    "log_estimated_value_usd",
    "reuse_to_material_ratio",
    "repair_to_reuse_ratio",
    "damage_indicator_count",
    "severe_damage_present",
)

FEATURE_DISPLAY_LABELS: dict[str, str] = {
    "condition_integrity_score": "Physical Condition Integrity",
    "reusability_index": "Reusability Assessment Index",
    "functional_verified_pass": "Electrical Test Passed",
    "functional_test_marginal": "Marginal Functional Test",
    "functional_test_failed": "Failed Functional Test",
    "log_estimated_value_usd": "Estimated Recovery Value ($)",
    "reuse_to_material_ratio": "Reuse vs. Material Value Ratio",
    "repair_to_reuse_ratio": "Repair vs. Reuse Value Ratio",
    "damage_indicator_count": "Visible Damage Indicator Count",
    "severe_damage_present": "Severe Damage Indicator Present",
}

CONDITION_INTEGRITY_MAP: dict[str, float] = {
    "Good / Intact": 1.00,
    "Minor Wear / Fair": 0.78,
    "Moderate Wear / Repairable": 0.50,
    "Damaged / Poor": 0.24,
    "Severe Physical Damage": 0.05,
}

REUSABILITY_INDEX_MAP: dict[str, float] = {
    "Potentially Reusable": 0.92,
    "DIRECT_REUSE": 0.92,
    "Requires Inspection": 0.60,
    "Potentially Repairable": 0.42,
    "REFURBISH": 0.42,
    "Suitable for Material Recovery": 0.10,
    "MATERIAL_RECYCLE": 0.10,
}


def build_recommendation_features(
    *,
    physical_condition: str,
    functional_test_status: str,
    reusability_assessment: str,
    estimated_recovery_value_usd: float,
    reuse_value_usd: float | None = None,
    repair_value_usd: float | None = None,
    material_recovery_value_usd: float | None = None,
    damage_indicator_count: int = 0,
    severe_damage_present: bool = False,
) -> dict[str, float]:
    cond_score = CONDITION_INTEGRITY_MAP.get(physical_condition, 0.55)
    reus_idx = REUSABILITY_INDEX_MAP.get(reusability_assessment, 0.55)

    func = (functional_test_status or "NOT_VERIFIED_PHOTO_ONLY").upper()
    func_pass = 1.0 if func == "TEST_PASSED" else 0.0
    func_marginal = 1.0 if func == "TEST_MARGINAL" else 0.0
    func_failed = 1.0 if func == "TEST_FAILED" else 0.0

    est_val = max(0.0, float(estimated_recovery_value_usd))
    reuse_v = max(0.0, float(reuse_value_usd if reuse_value_usd is not None else est_val))
    repair_v = max(0.0, float(repair_value_usd if repair_value_usd is not None else est_val * 0.65))
    mat_v = max(0.05, float(material_recovery_value_usd if material_recovery_value_usd is not None else max(0.10, est_val * 0.12)))

    return {
        "condition_integrity_score": round(cond_score, 4),
        "reusability_index": round(reus_idx, 4),
        "functional_verified_pass": func_pass,
        "functional_test_marginal": func_marginal,
        "functional_test_failed": func_failed,
        "log_estimated_value_usd": round(math.log1p(est_val), 4),
        "reuse_to_material_ratio": round(min(25.0, reuse_v / mat_v), 4),
        "repair_to_reuse_ratio": round(min(5.0, repair_v / max(reuse_v, 0.10)), 4),
        "damage_indicator_count": float(max(0, int(damage_indicator_count))),
        "severe_damage_present": 1.0 if (severe_damage_present or physical_condition == "Severe Physical Damage") else 0.0,
    }


def _softmax_scores(raw_logits: dict[str, float]) -> dict[str, float]:
    max_val = max(raw_logits.values())
    exps = {k: math.exp(v - max_val) for k, v in raw_logits.items()}
    total = sum(exps.values()) or 1.0
    return {k: round(v / total, 4) for k, v in exps.items()}


def score_rule_based_prototype(
    features: dict[str, float],
    *,
    component_category: str = "",
    physical_condition: str = "",
    functional_test_status: str = "NOT_VERIFIED_PHOTO_ONLY",
    reusability_assessment: str = "Requires Inspection",
) -> dict[str, float]:
    """Deterministic scoring model across Reuse, Repair, Refurbishment, and Recycling.

    Used transparently when neither Random Forest nor XGBoost weights are trained on disk.
    Returns normalized class probabilities summing to 1.0 across RECOVERY_CATEGORIES.
    """
    cond = features["condition_integrity_score"]
    reus = features["reusability_index"]
    f_pass = features["functional_verified_pass"]
    f_marg = features["functional_test_marginal"]
    f_fail = features["functional_test_failed"]
    log_val = features["log_estimated_value_usd"]
    val_ratio = features["reuse_to_material_ratio"]
    dmg_cnt = features["damage_indicator_count"]
    severe = features["severe_damage_present"]

    # Additive class scores designed for transparent additive attribution
    reuse_logit = (
        1.20 * cond
        + 1.40 * reus
        + 1.65 * f_pass
        - 1.25 * f_marg
        - 4.50 * f_fail
        + 0.25 * min(log_val, 4.0)
        + 0.08 * min(val_ratio, 10.0)
        - 0.65 * dmg_cnt
        - 3.50 * severe
        - 1.05
    )

    repair_logit = (
        0.55 * (1.0 - abs(cond - 0.45))
        + (0.95 if reusability_assessment in ("Potentially Repairable", "REFURBISH") else 0.15)
        + 0.85 * f_fail
        + 0.30 * f_marg
        - 0.70 * f_pass
        + 0.32 * min(log_val, 4.0)
        + 0.45 * min(dmg_cnt, 3.0)
        - 2.40 * severe
        - 0.35
    )

    refurb_logit = (
        0.95 * cond
        + (0.90 if reusability_assessment == "Requires Inspection" else 0.25)
        + (0.85 if (functional_test_status or "").upper() == "NOT_VERIFIED_PHOTO_ONLY" else 0.0)
        + 1.15 * f_marg
        - 1.35 * f_fail
        + 0.35 * min(log_val, 4.0)
        - 0.30 * dmg_cnt
        - 2.50 * severe
        - 0.40
    )

    recycle_logit = (
        1.60 * (1.0 - cond)
        + 1.35 * (1.0 - reus)
        + 1.25 * f_fail * (1.0 if cond < 0.40 or severe else 0.2)
        - 0.25 * min(log_val, 4.0)
        + 0.40 * dmg_cnt
        + 2.80 * severe
        - 0.60
    )

    if component_category in ("Capacitor", "Resistor", "Connector", "Electronic cable") and log_val < 1.2:
        # Low-unit passive items frequently favor refurbishment in assembly or material recycling unless high batch value
        recycle_logit += 0.45

    return _softmax_scores(
        {
            "Reuse": reuse_logit,
            "Repair": repair_logit,
            "Refurbishment": refurb_logit,
            "Recycling": recycle_logit,
        }
    )


class RecoveryRecommendationClassifier:
    """Recommends Reuse, Repair, Refurbishment, or Recycling with RF/XGBoost or explicit prototype."""

    def __init__(
        self,
        rf_model_path: str | Path = "../ai_engine/weights/recommendation_rf.joblib",
        xgb_model_path: str | Path = "../ai_engine/weights/recommendation_xgb.joblib",
        preferred_algorithm: str = "auto",
    ) -> None:
        self.rf_model_path = resolve_ai_path(rf_model_path)
        self.xgb_model_path = resolve_ai_path(xgb_model_path)
        self.preferred_algorithm = preferred_algorithm

        self.model: Any = None
        self.training_background: Any = None
        self.class_labels: list[str] = list(RECOVERY_CATEGORIES)
        self.is_trained_model: bool = False
        self.active_algorithm: str = "rule_based_prototype"
        self.model_status: str = "rule_based_prototype_pending_model_training"
        self._load_available_model()

    def _load_bundle(self, path: Path, algo_tag: str) -> bool:
        if not path.exists():
            return False
        try:
            import joblib  # noqa: PLC0415

            loaded = joblib.load(path)
            if isinstance(loaded, dict) and "model" in loaded:
                self.model = loaded["model"]
                self.training_background = loaded.get("background_X")
                self.class_labels = list(loaded.get("classes", RECOVERY_CATEGORIES))
            else:
                self.model = loaded
            self.is_trained_model = True
            self.active_algorithm = algo_tag
            self.model_status = f"{algo_tag}_weights_loaded"
            return True
        except Exception:
            return False

    def _load_available_model(self) -> None:
        if self.preferred_algorithm == "xgboost":
            if self._load_bundle(self.xgb_model_path, "xgboost"):
                return
        elif self.preferred_algorithm == "random_forest":
            if self._load_bundle(self.rf_model_path, "random_forest"):
                return

        if self._load_bundle(self.rf_model_path, "random_forest"):
            return
        self._load_bundle(self.xgb_model_path, "xgboost")

    def status(self) -> dict[str, Any]:
        return {
            "is_trained_model": self.is_trained_model,
            "active_algorithm": self.active_algorithm,
            "model_status": self.model_status,
            "available_algorithms": ["random_forest", "xgboost", "rule_based_prototype"],
            "recovery_categories": list(RECOVERY_CATEGORIES),
        }

    def predict(
        self,
        *,
        component_category: str,
        physical_condition: str,
        functional_test_status: str,
        reusability_assessment: str,
        estimated_recovery_value_usd: float,
        reuse_value_usd: float | None = None,
        repair_value_usd: float | None = None,
        material_recovery_value_usd: float | None = None,
        damage_indicator_count: int = 0,
        severe_damage_present: bool = False,
    ) -> dict[str, Any]:
        features = build_recommendation_features(
            physical_condition=physical_condition,
            functional_test_status=functional_test_status,
            reusability_assessment=reusability_assessment,
            estimated_recovery_value_usd=estimated_recovery_value_usd,
            reuse_value_usd=reuse_value_usd,
            repair_value_usd=repair_value_usd,
            material_recovery_value_usd=material_recovery_value_usd,
            damage_indicator_count=damage_indicator_count,
            severe_damage_present=severe_damage_present,
        )
        vector = [features[name] for name in RECOMMENDATION_FEATURE_NAMES]

        if self.is_trained_model and self.model is not None:
            probs_arr = self.model.predict_proba([vector])[0]
            probs = {
                label: round(float(prob), 4)
                for label, prob in zip(self.class_labels, probs_arr)
            }
            for cat in RECOVERY_CATEGORIES:
                probs.setdefault(cat, 0.0)
        else:
            probs = score_rule_based_prototype(
                features,
                component_category=component_category,
                physical_condition=physical_condition,
                functional_test_status=functional_test_status,
                reusability_assessment=reusability_assessment,
            )

        best_pathway, confidence = max(probs.items(), key=lambda pair: pair[1])
        return {
            "recommended_pathway": best_pathway,
            "confidence_score": round(float(confidence), 4),
            "class_probabilities": probs,
            "features": features,
            "feature_vector": vector,
            "is_trained_model": self.is_trained_model,
            "active_algorithm": self.active_algorithm,
            "model_status": self.model_status,
        }
