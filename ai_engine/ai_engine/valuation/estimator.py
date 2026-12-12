"""Recovery value estimation across Reuse, Repair/Refurbishment, and Material Recovery."""

from datetime import datetime, timezone
from typing import Any

from ai_engine.valuation.price_catalog import get_default_price_reference
from ai_engine.valuation.regressor import RecoveryValueRegressor, build_valuation_feature_vector

NON_GUARANTEE_DISCLAIMER = (
    "Estimated recovery values are analytical projections based on dated reference prices, "
    "visual/functional inputs, and parametric or trained regression models. They are NOT a "
    "guaranteed selling price, buyer offer, or certified financial appraisal."
)

PHYSICAL_CONDITION_SCORES: dict[str, float] = {
    "Good / Intact": 1.00,
    "Minor Wear / Fair": 0.78,
    "Moderate Wear / Repairable": 0.50,
    "Damaged / Poor": 0.22,
    "Severe Physical Damage": 0.05,
}

REUSABILITY_PROFILES: dict[str, dict[str, float]] = {
    "Potentially Reusable": {"score": 0.90, "reuse": 1.00, "repair": 0.78, "material": 1.00},
    "DIRECT_REUSE": {"score": 0.90, "reuse": 1.00, "repair": 0.78, "material": 1.00},
    "Requires Inspection": {"score": 0.62, "reuse": 0.65, "repair": 0.72, "material": 1.00},
    "Potentially Repairable": {"score": 0.45, "reuse": 0.25, "repair": 0.88, "material": 1.00},
    "REFURBISH": {"score": 0.45, "reuse": 0.25, "repair": 0.88, "material": 1.00},
    "Suitable for Material Recovery": {"score": 0.12, "reuse": 0.00, "repair": 0.10, "material": 1.00},
    "MATERIAL_RECYCLE": {"score": 0.12, "reuse": 0.00, "repair": 0.10, "material": 1.00},
}

FUNCTIONAL_VERIFICATION_PROFILES: dict[str, dict[str, Any]] = {
    "TEST_PASSED": {
        "label": "Verified Electrical Pass",
        "reuse_mult": 1.00,
        "repair_mult": 0.95,
        "uncertainty_pct": 12.0,
    },
    "NOT_VERIFIED_PHOTO_ONLY": {
        "label": "Not Electrically Verified (Visual / Photo Only)",
        "reuse_mult": 0.65,
        "repair_mult": 0.80,
        "uncertainty_pct": 30.0,
    },
    "TEST_MARGINAL": {
        "label": "Marginal / Unstable Test Result",
        "reuse_mult": 0.38,
        "repair_mult": 0.85,
        "uncertainty_pct": 22.0,
    },
    "TEST_FAILED": {
        "label": "Failed Electrical Verification",
        "reuse_mult": 0.00,
        "repair_mult": 0.50,
        "uncertainty_pct": 20.0,
    },
}


class RecoveryValueEstimator:
    """Computes Reuse, Repair/Refurbishment, and Material Recovery estimates with uncertainty."""

    def __init__(self, regressor: RecoveryValueRegressor | None = None) -> None:
        self.regressor = regressor or RecoveryValueRegressor()

    def estimate_item(
        self,
        *,
        component_name: str,
        component_category: str,
        quantity: int = 1,
        physical_condition: str = "Minor Wear / Fair",
        reusability_assessment: str = "Requires Inspection",
        functional_verification_status: str = "NOT_VERIFIED_PHOTO_ONLY",
        reference_price: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        qty = max(1, int(quantity))
        ref = reference_price or get_default_price_reference(component_category)

        cond_score = PHYSICAL_CONDITION_SCORES.get(physical_condition, 0.55)
        reus_profile = REUSABILITY_PROFILES.get(
            reusability_assessment,
            REUSABILITY_PROFILES["Requires Inspection"],
        )
        func_key = (functional_verification_status or "NOT_VERIFIED_PHOTO_ONLY").upper()
        func_profile = FUNCTIONAL_VERIFICATION_PROFILES.get(
            func_key,
            FUNCTIONAL_VERIFICATION_PROFILES["NOT_VERIFIED_PHOTO_ONLY"],
        )

        reuse_ref_unit = float(ref["reuse_reference_unit_usd"])
        repair_ref_unit = float(ref["repair_reference_unit_usd"])
        material_ref_unit = float(ref["material_recovery_unit_usd"])
        refurb_cost_unit = float(ref.get("typical_refurb_cost_usd", 0.0))

        # Parametric unit valuation baseline across the 3 recovery categories
        unit_reuse = reuse_ref_unit * cond_score * reus_profile["reuse"] * func_profile["reuse_mult"]

        if physical_condition == "Severe Physical Damage" or reusability_assessment in (
            "Suitable for Material Recovery",
            "MATERIAL_RECYCLE",
        ):
            unit_repair = 0.0
        else:
            repair_gross = (
                repair_ref_unit
                * max(0.30, cond_score * 0.92)
                * reus_profile["repair"]
                * func_profile["repair_mult"]
            )
            unit_repair = max(0.0, repair_gross - refurb_cost_unit * 0.35)

        # Material recovery keeps a high precious-metal/copper floor even under physical faults
        material_retention = max(0.72, 0.72 + cond_score * 0.28)
        unit_material = material_ref_unit * material_retention * reus_profile["material"]

        # Blend optional trained Scikit-learn regressor when weights are loaded
        is_trained, model_status = self.regressor.status()
        features = build_valuation_feature_vector(
            reuse_ref=reuse_ref_unit,
            repair_ref=repair_ref_unit,
            material_ref=material_ref_unit,
            condition_score=cond_score,
            reusability_score=reus_profile["score"],
            functional_status=func_key,
            quantity=qty,
        )
        predicted_units = self.regressor.predict_unit_values(features)
        if predicted_units is not None:
            reg_reuse, reg_repair, reg_material = predicted_units
            unit_reuse = round(unit_reuse * 0.35 + reg_reuse * 0.65, 2) if func_key != "TEST_FAILED" else 0.0
            unit_repair = round(unit_repair * 0.35 + reg_repair * 0.65, 2) if unit_repair > 0 else 0.0
            unit_material = round(unit_material * 0.35 + reg_material * 0.65, 2)

        reuse_total = round(unit_reuse * qty, 2)
        repair_total = round(unit_repair * qty, 2)
        material_total = round(unit_material * qty, 2)

        # Recommended pathway picks highest viable value without forcing reuse when ineligible
        candidates: list[tuple[str, float]] = [("Material Recovery", material_total)]
        if repair_total > 0.0:
            candidates.append(("Repair / Refurbishment", repair_total))
        if reuse_total > 0.0 and func_key != "TEST_FAILED" and reus_profile["reuse"] > 0.0:
            candidates.append(("Direct Reuse", reuse_total))

        recommended_pathway, recommended_value = max(candidates, key=lambda pair: pair[1])
        recommended_value = round(recommended_value, 2)

        uncertainty_pct = float(func_profile["uncertainty_pct"])
        if bool(ref.get("is_demonstration_data", True)):
            uncertainty_pct = min(40.0, uncertainty_pct + 5.0)
        low_est = round(max(material_total * 0.80, recommended_value * (1.0 - uncertainty_pct / 100.0)), 2)
        high_est = round(recommended_value * (1.0 + uncertainty_pct / 100.0), 2)

        assumptions = [
            f"Physical condition '{physical_condition}' applied a {int(cond_score * 100)}% condition integrity factor.",
            f"Reusability classification '{reusability_assessment}' shaped direct reuse vs repair viability.",
            (
                "Functional testing not yet verified; direct reuse estimate discounted and uncertainty widened to "
                f"+/-{int(uncertainty_pct)}% until bench testing confirms operation."
                if func_key == "NOT_VERIFIED_PHOTO_ONLY"
                else f"Functional status '{func_profile['label']}' applied uncertainty band +/-{int(uncertainty_pct)}%."
            ),
            (
                f"Repair estimate deducts typical minor diagnostic/refurbishment allowance (~${refurb_cost_unit:.2f}/unit baseline); "
                "severe board faults may exceed repair margin."
            ),
            "Material recovery reflects baseline copper/gold/aluminum recovery yield and acts as non-reusable floor.",
        ]
        if bool(ref.get("is_demonstration_data", True)):
            assumptions.append(
                f"Unit benchmarks use documented demonstration pricing dated {ref.get('reference_date')} (not live wholesale quotes)."
            )

        explanation = (
            f"{qty}x {component_name} ({component_category}) yields highest estimated value via "
            f"{recommended_pathway} (${recommended_value:.2f} total: Reuse ${reuse_total:.2f}, "
            f"Repair ${repair_total:.2f}, Material Recovery ${material_total:.2f})."
        )

        return {
            "component_name": component_name,
            "component_category": component_category,
            "quantity": qty,
            "physical_condition": physical_condition,
            "reusability_assessment": reusability_assessment,
            "functional_verification_status": func_key,
            "functional_verification_label": func_profile["label"],
            "unit_reuse_value_usd": round(unit_reuse, 2),
            "unit_repair_value_usd": round(unit_repair, 2),
            "unit_material_recovery_value_usd": round(unit_material, 2),
            "reuse_value_usd": reuse_total,
            "repair_value_usd": repair_total,
            "material_recovery_value_usd": material_total,
            "recommended_pathway": recommended_pathway,
            "recommended_value_usd": recommended_value,
            "uncertainty_low_usd": low_est,
            "uncertainty_high_usd": high_est,
            "uncertainty_percent": uncertainty_pct,
            "currency": str(ref.get("currency", "USD")),
            "price_source": str(ref.get("price_source")),
            "price_reference_date": str(ref.get("reference_date")),
            "is_demonstration_data": bool(ref.get("is_demonstration_data", True)),
            "is_trained_regression_model": is_trained,
            "model_status": model_status,
            "estimation_date": datetime.now(timezone.utc).date().isoformat(),
            "assumptions": assumptions,
            "explanation": explanation,
            "disclaimer": NON_GUARANTEE_DISCLAIMER,
        }

    def estimate_batch(self, items: list[dict[str, Any]]) -> dict[str, Any]:
        """Compute component-wise estimates and portfolio recovery totals across 3 categories."""
        evaluated: list[dict[str, Any]] = []
        total_reuse = 0.0
        total_repair = 0.0
        total_material = 0.0
        total_recommended = 0.0
        total_low = 0.0
        total_high = 0.0
        total_qty = 0
        sources: set[str] = set()
        ref_dates: set[str] = set()
        any_demo = False
        any_regression = False

        for item in items:
            res = self.estimate_item(**item)
            evaluated.append(res)
            total_reuse += res["reuse_value_usd"]
            total_repair += res["repair_value_usd"]
            total_material += res["material_recovery_value_usd"]
            total_recommended += res["recommended_value_usd"]
            total_low += res["uncertainty_low_usd"]
            total_high += res["uncertainty_high_usd"]
            total_qty += res["quantity"]
            sources.add(res["price_source"])
            ref_dates.add(res["price_reference_date"])
            any_demo = any_demo or res["is_demonstration_data"]
            any_regression = any_regression or res["is_trained_regression_model"]

        is_trained, model_status = self.regressor.status()
        comparison = [
            {
                "category": "Reuse Value",
                "amount_usd": round(total_reuse, 2),
                "description": "Potential secondary-market resale if electrically verified functional.",
            },
            {
                "category": "Repair / Refurbishment Value",
                "amount_usd": round(total_repair, 2),
                "description": "Estimated net value after minor bench diagnosis and component refurbishment.",
            },
            {
                "category": "Material Recovery Value",
                "amount_usd": round(total_material, 2),
                "description": "Baseline precious-metal, copper, and raw material scrap recovery estimate.",
            },
        ]

        return {
            "component_count": len(evaluated),
            "total_quantity": total_qty,
            "total_reuse_value_usd": round(total_reuse, 2),
            "total_repair_value_usd": round(total_repair, 2),
            "total_material_recovery_value_usd": round(total_material, 2),
            "total_estimated_value_usd": round(total_recommended, 2),
            "uncertainty_low_usd": round(total_low, 2),
            "uncertainty_high_usd": round(total_high, 2),
            "currency": "USD",
            "estimation_date": datetime.now(timezone.utc).date().isoformat(),
            "price_sources": sorted(sources),
            "price_reference_dates": sorted(ref_dates),
            "is_demonstration_data": any_demo,
            "is_trained_regression_model": is_trained or any_regression,
            "model_status": model_status,
            "comparison_breakdown": comparison,
            "items": evaluated,
            "disclaimer": NON_GUARANTEE_DISCLAIMER,
        }
