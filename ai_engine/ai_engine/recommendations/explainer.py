"""SHAP and LIME explainability for component recovery pathway recommendations."""

from typing import Any

from ai_engine.recommendations.recommender import (
    FEATURE_DISPLAY_LABELS,
    RECOMMENDATION_FEATURE_NAMES,
    RECOVERY_CATEGORIES,
    RecoveryRecommendationClassifier,
    score_rule_based_prototype,
)


def _format_next_action(
    pathway: str,
    *,
    component_name: str,
    functional_test_status: str,
    damage_indicator_count: int,
) -> str:
    func = (functional_test_status or "NOT_VERIFIED_PHOTO_ONLY").upper()
    if pathway == "Reuse":
        if func == "TEST_PASSED":
            return (
                f"Anti-static bag & catalog {component_name} as verified functional inventory for direct secondary resale."
            )
        return (
            f"Run quick bench continuity/diagnostic check on {component_name} before listing for direct reuse."
        )
    if pathway == "Refurbishment":
        if func == "NOT_VERIFIED_PHOTO_ONLY":
            return (
                f"Perform electrical verification, contact cleaning, and protective repackaging for {component_name} prior to secondary deployment."
            )
        return (
            f"Clean contacts, stabilize marginal operating parameters, and re-test {component_name} for refurbished grading."
        )
    if pathway == "Repair":
        return (
            f"Route {component_name} to technician workbench to address {max(1, damage_indicator_count)} fault/defect indicator(s) and re-verify electrically."
        )
    return (
        f"Transfer {component_name} to a verified e-waste recycler for gold, copper, and regulated material recovery."
    )


class RecommendationExplainer:
    """Produces global/marginal SHAP importance, LIME local explanations, and decision factors."""

    def __init__(self, classifier: RecoveryRecommendationClassifier | None = None) -> None:
        self.classifier = classifier or RecoveryRecommendationClassifier()

    def _compute_shap_attributions(
        self,
        *,
        prediction: dict[str, Any],
        component_category: str,
        physical_condition: str,
        functional_test_status: str,
        reusability_assessment: str,
    ) -> tuple[list[dict[str, Any]], str]:
        features = prediction["features"]
        target_cls = prediction["recommended_pathway"]

        if self.classifier.is_trained_model and self.classifier.model is not None:
            try:
                import numpy as np  # noqa: PLC0415
                import shap  # noqa: PLC0415

                explainer = shap.TreeExplainer(self.classifier.model)
                vec = np.array([prediction["feature_vector"]])
                shap_values = explainer.shap_values(vec)
                cls_idx = self.classifier.class_labels.index(target_cls)

                if isinstance(shap_values, list):
                    raw_row = shap_values[cls_idx][0]
                elif getattr(shap_values, "ndim", 0) == 3:
                    raw_row = shap_values[0, :, cls_idx]
                else:
                    raw_row = shap_values[0]

                items = [
                    {
                        "feature_key": name,
                        "feature": FEATURE_DISPLAY_LABELS.get(name, name),
                        "impact": round(float(val), 4),
                        "value": features[name],
                    }
                    for name, val in zip(RECOMMENDATION_FEATURE_NAMES, raw_row)
                ]
                items.sort(key=lambda x: abs(x["impact"]), reverse=True)
                return items, "shap_tree_explainer"
            except Exception:
                pass

        # Faithful finite-difference SHAP sensitivity on the rule-based probability surface
        # Reference neutral baseline vector
        neutral = {
            "condition_integrity_score": 0.55,
            "reusability_index": 0.50,
            "functional_verified_pass": 0.0,
            "functional_test_marginal": 0.0,
            "functional_test_failed": 0.0,
            "log_estimated_value_usd": 1.80,
            "reuse_to_material_ratio": 5.0,
            "repair_to_reuse_ratio": 0.65,
            "damage_indicator_count": 1.0,
            "severe_damage_present": 0.0,
        }
        items = []
        base_prob = prediction["class_probabilities"][target_cls]
        for key in RECOMMENDATION_FEATURE_NAMES:
            perturbed = dict(features)
            perturbed[key] = neutral[key]
            base_probs = score_rule_based_prototype(
                perturbed,
                component_category=component_category,
                physical_condition=physical_condition,
                functional_test_status=functional_test_status,
                reusability_assessment=reusability_assessment,
            )
            marginal_shift = round(base_prob - base_probs[target_cls], 4)
            items.append(
                {
                    "feature_key": key,
                    "feature": FEATURE_DISPLAY_LABELS.get(key, key),
                    "impact": marginal_shift,
                    "value": features[key],
                }
            )
        items.sort(key=lambda x: abs(x["impact"]), reverse=True)
        return items, "shap_rule_attribution_prototype"

    def _compute_lime_explanations(
        self,
        *,
        prediction: dict[str, Any],
        estimated_recovery_value_usd: float,
        functional_test_status: str,
        physical_condition: str,
        reusability_assessment: str,
    ) -> tuple[list[dict[str, Any]], str]:
        features = prediction["features"]
        target_cls = prediction["recommended_pathway"]

        if (
            self.classifier.is_trained_model
            and self.classifier.model is not None
            and self.classifier.training_background is not None
        ):
            try:
                from lime.lime_tabular import LimeTabularExplainer  # noqa: PLC0415
                import numpy as np  # noqa: PLC0415

                cls_idx = self.classifier.class_labels.index(target_cls)
                explainer = LimeTabularExplainer(
                    training_data=np.asarray(self.classifier.training_background),
                    feature_names=[FEATURE_DISPLAY_LABELS[n] for n in RECOMMENDATION_FEATURE_NAMES],
                    class_names=self.classifier.class_labels,
                    mode="classification",
                    random_state=42,
                )
                exp = explainer.explain_instance(
                    np.array(prediction["feature_vector"]),
                    self.classifier.model.predict_proba,
                    labels=(cls_idx,),
                    num_features=6,
                )
                rules = [
                    {"feature": rule, "impact": round(float(weight), 4)}
                    for rule, weight in exp.as_list(label=cls_idx)
                ]
                return rules, "lime_tabular_surrogate"
            except Exception:
                pass

        # Transparent local rule surrogate descriptions tied directly to instance inputs
        func = (functional_test_status or "NOT_VERIFIED_PHOTO_ONLY").upper()
        cond = features["condition_integrity_score"]
        severe = features["severe_damage_present"] > 0.5
        dmg_cnt = int(features["damage_indicator_count"])

        rules: list[dict[str, Any]] = []
        if target_cls == "Reuse":
            rules = [
                {"feature": f"Physical Condition = {physical_condition} (integrity >= 0.75)", "impact": round((cond - 0.50) * 0.65, 4)},
                {"feature": f"Functional Test = {'Passed' if func == 'TEST_PASSED' else func}", "impact": 0.42 if func == "TEST_PASSED" else -0.25},
                {"feature": f"Reusability = {reusability_assessment}", "impact": round((features["reusability_index"] - 0.5) * 0.50, 4)},
                {"feature": f"Estimated Value = ${estimated_recovery_value_usd:.2f}", "impact": round(min(0.28, features["log_estimated_value_usd"] * 0.07), 4)},
                {"feature": f"Visible Damage Count = {dmg_cnt}", "impact": round(-dmg_cnt * 0.14, 4)},
            ]
        elif target_cls == "Refurbishment":
            rules = [
                {"feature": f"Functional Status = {func} (requires verification/stabilization)", "impact": 0.34 if func in ("NOT_VERIFIED_PHOTO_ONLY", "TEST_MARGINAL") else -0.15},
                {"feature": f"Reusability Assessment = {reusability_assessment}", "impact": 0.28 if reusability_assessment == "Requires Inspection" else 0.12},
                {"feature": f"Physical Condition = {physical_condition}", "impact": round((cond - 0.40) * 0.35, 4)},
                {"feature": f"Estimated Value = ${estimated_recovery_value_usd:.2f}", "impact": round(min(0.25, features["log_estimated_value_usd"] * 0.06), 4)},
                {"feature": f"Severe Damage Absent = {not severe}", "impact": -0.45 if severe else 0.18},
            ]
        elif target_cls == "Repair":
            rules = [
                {"feature": f"Reusability Assessment = {reusability_assessment}", "impact": 0.38 if "Repairable" in reusability_assessment or reusability_assessment == "REFURBISH" else 0.10},
                {"feature": f"Functional Test = {func} (recoverable failure/marginal)", "impact": 0.30 if func in ("TEST_FAILED", "TEST_MARGINAL") else -0.18},
                {"feature": f"Repairable Damage Count = {dmg_cnt}", "impact": round(min(0.26, dmg_cnt * 0.11), 4)},
                {"feature": f"Physical Condition = {physical_condition}", "impact": round(0.22 if 0.20 <= cond <= 0.80 else -0.15, 4)},
                {"feature": f"Severe Structural Damage = {severe}", "impact": -0.50 if severe else 0.16},
            ]
        else:  # Recycling
            rules = [
                {"feature": f"Physical Integrity Low ({cond:.2f} <= 0.40)", "impact": round((0.65 - cond) * 0.60, 4)},
                {"feature": f"Severe Damage Indicator = {severe}", "impact": 0.52 if severe else -0.18},
                {"feature": f"Reusability = {reusability_assessment}", "impact": 0.40 if "Material" in reusability_assessment or "RECYCLE" in reusability_assessment else -0.14},
                {"feature": f"Functional Test = {func}", "impact": 0.32 if func == "TEST_FAILED" else -0.16},
                {"feature": f"Damage Indicator Count = {dmg_cnt}", "impact": round(min(0.30, dmg_cnt * 0.10), 4)},
            ]

        rules.sort(key=lambda r: abs(r["impact"]), reverse=True)
        return rules, "local_rule_surrogate_prototype"

    def recommend_and_explain(
        self,
        *,
        component_name: str,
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
        prediction = self.classifier.predict(
            component_category=component_category,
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

        shap_importance, shap_method = self._compute_shap_attributions(
            prediction=prediction,
            component_category=component_category,
            physical_condition=physical_condition,
            functional_test_status=functional_test_status,
            reusability_assessment=reusability_assessment,
        )
        lime_explanation, lime_method = self._compute_lime_explanations(
            prediction=prediction,
            estimated_recovery_value_usd=estimated_recovery_value_usd,
            functional_test_status=functional_test_status,
            physical_condition=physical_condition,
            reusability_assessment=reusability_assessment,
        )

        important_factors = [
            {
                "factor": item["feature"],
                "direction": "SUPPORTS" if item["impact"] >= 0 else "OPPOSES",
                "impact": item["impact"],
                "summary": (
                    f"{item['feature']} {'pushed toward' if item['impact'] >= 0 else 'weighed against'} "
                    f"{prediction['recommended_pathway']} ({item['impact']:+.3f})."
                ),
            }
            for item in shap_importance[:5]
        ]

        next_action = _format_next_action(
            prediction["recommended_pathway"],
            component_name=component_name,
            functional_test_status=functional_test_status,
            damage_indicator_count=damage_indicator_count,
        )

        if prediction["is_trained_model"]:
            transparency_notice = (
                f"Recommendation generated by trained {prediction['active_algorithm'].replace('_', ' ').title()} model "
                f"with {shap_method} and {lime_method}."
            )
            explanation_summary = (
                f"Trained {prediction['active_algorithm']} recommends {prediction['recommended_pathway']} "
                f"for {component_name} ({prediction['confidence_score'] * 100:.1f}% probability), driven primarily by "
                f"{important_factors[0]['factor']} and {important_factors[1]['factor']}."
            )
        else:
            transparency_notice = (
                "PROTOTYPE DISCLOSURE: No trained Random Forest or XGBoost weights are loaded. "
                "This classification and SHAP/LIME-style feature breakdown use the deterministic rule-based prototype pending labelled ML model training."
            )
            explanation_summary = (
                f"Rule-based prototype recommends {prediction['recommended_pathway']} for {component_name} "
                f"({prediction['confidence_score'] * 100:.1f}% relative score), driven by {important_factors[0]['factor']} "
                f"({important_factors[0]['impact']:+.3f}) and {important_factors[1]['factor']} ({important_factors[1]['impact']:+.3f})."
            )

        return {
            "component_name": component_name,
            "component_category": component_category,
            "recommended_pathway": prediction["recommended_pathway"],
            "confidence_score": prediction["confidence_score"],
            "class_probabilities": prediction["class_probabilities"],
            "shap_feature_importance": shap_importance,
            "lime_local_explanation": lime_explanation,
            "important_decision_factors": important_factors,
            "explanation_summary": explanation_summary,
            "recommended_next_action": next_action,
            "is_trained_model": prediction["is_trained_model"],
            "active_algorithm": prediction["active_algorithm"],
            "model_status": prediction["model_status"],
            "shap_method": shap_method,
            "lime_method": lime_method,
            "transparency_notice": transparency_notice,
        }
