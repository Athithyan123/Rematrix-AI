"""Optional Scikit-learn regression integration for recovery value estimation.

Loads a trained multi-output regression model (joblib) when available at the
configured path. Never fabricates trained metrics or predictions when model
weights are absent; falls back cleanly to parametric baseline status.
"""

import csv
import json
import math
from pathlib import Path
from typing import Any

from ai_engine.config import resolve_ai_path

VALUATION_FEATURE_NAMES = (
    "log_reuse_ref",
    "repair_to_reuse_ratio",
    "material_to_reuse_ratio",
    "condition_score",
    "reusability_score",
    "functional_verified",
    "functional_passed",
    "functional_failed",
    "quantity",
)

TARGET_COLUMNS = (
    "reuse_unit_usd",
    "repair_unit_usd",
    "material_unit_usd",
)


def build_valuation_feature_vector(
    *,
    reuse_ref: float,
    repair_ref: float,
    material_ref: float,
    condition_score: float,
    reusability_score: float,
    functional_status: str,
    quantity: int,
) -> list[float]:
    denom = max(float(reuse_ref), 0.05)
    status = (functional_status or "NOT_VERIFIED_PHOTO_ONLY").upper()
    verified = 0.0 if status == "NOT_VERIFIED_PHOTO_ONLY" else 1.0
    passed = 1.0 if status == "TEST_PASSED" else 0.0
    failed = 1.0 if status == "TEST_FAILED" else 0.0
    return [
        round(math.log1p(max(0.0, float(reuse_ref))), 6),
        round(max(0.0, float(repair_ref)) / denom, 6),
        round(max(0.0, float(material_ref)) / denom, 6),
        round(float(condition_score), 4),
        round(float(reusability_score), 4),
        verified,
        passed,
        failed,
        float(max(1, int(quantity))),
    ]


class RecoveryValueRegressor:
    """Wrapper around an optional Scikit-learn multi-output regression model."""

    def __init__(self, model_path: str | Path = "../ai_engine/weights/valuation_regressor.joblib") -> None:
        self.model_path = resolve_ai_path(model_path)
        self.model: Any = None
        self.is_trained_model = False
        self.model_status = "parametric_baseline_pending_regression_training"
        self._load_if_available()

    def _load_if_available(self) -> None:
        if not self.model_path.exists():
            return
        try:
            import joblib  # noqa: PLC0415

            self.model = joblib.load(self.model_path)
            self.is_trained_model = True
            self.model_status = "sklearn_regression_weights_loaded"
        except Exception:
            self.model = None
            self.is_trained_model = False
            self.model_status = "parametric_baseline_regression_load_failed"

    def status(self) -> tuple[bool, str]:
        return self.is_trained_model, self.model_status

    def predict_unit_values(self, features: list[float]) -> tuple[float, float, float] | None:
        """Return (reuse_unit_usd, repair_unit_usd, material_unit_usd) if trained model exists."""
        if not self.is_trained_model or self.model is None:
            return None
        preds = self.model.predict([features])[0]
        return (
            round(max(0.0, float(preds[0])), 2),
            round(max(0.0, float(preds[1])), 2),
            round(max(0.0, float(preds[2])), 2),
        )


class ValuationRegressorTrainer:
    """Trains a Scikit-learn MultiOutputRegressor on documented recovery transaction CSV data."""

    def train_from_csv(
        self,
        csv_path: str | Path,
        output_model_path: str | Path = "weights/valuation_regressor.joblib",
    ) -> dict[str, Any]:
        src = Path(csv_path)
        if not src.exists():
            raise FileNotFoundError(f"Labelled valuation CSV dataset not found at '{src}'.")

        import joblib  # noqa: PLC0415
        from sklearn.ensemble import RandomForestRegressor  # noqa: PLC0415
        from sklearn.model_selection import cross_val_score  # noqa: PLC0415
        from sklearn.multioutput import MultiOutputRegressor  # noqa: PLC0415

        X: list[list[float]] = []
        y: list[list[float]] = []
        with src.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                X.append([float(row[col]) for col in VALUATION_FEATURE_NAMES])
                y.append([float(row[col]) for col in TARGET_COLUMNS])

        if len(X) < 15:
            raise ValueError("Provide at least 15 labelled recovery valuation rows before training.")

        reg = MultiOutputRegressor(RandomForestRegressor(n_estimators=160, random_state=42))
        cv_folds = min(5, max(2, len(X) // 5))
        cv_mae = -cross_val_score(reg, X, y, cv=cv_folds, scoring="neg_mean_absolute_error").mean()
        reg.fit(X, y)

        out = Path(output_model_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(reg, out)

        return {
            "samples": len(X),
            "cv_folds": cv_folds,
            "cv_mean_absolute_error_usd": round(float(cv_mae), 4),
            "model_path": str(out),
        }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train Scikit-learn recovery value regression model.")
    parser.add_argument("--csv", required=True, help="Path to labelled recovery valuation CSV")
    parser.add_argument("--out", default="weights/valuation_regressor.joblib", help="Output joblib path")
    args = parser.parse_args()
    print(json.dumps(ValuationRegressorTrainer().train_from_csv(args.csv, args.out), indent=2))
