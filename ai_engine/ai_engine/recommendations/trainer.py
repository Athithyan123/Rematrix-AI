"""Supervised training script for Random Forest & XGBoost recovery recommendation models."""

import csv
import json
from pathlib import Path
from typing import Any

from ai_engine.recommendations.recommender import (
    RECOMMENDATION_FEATURE_NAMES,
    RECOVERY_CATEGORIES,
)


class RecommendationModelTrainer:
    """Trains Random Forest or XGBoost on properly labelled recovery pathway datasets."""

    def train_from_csv(
        self,
        csv_path: str | Path,
        algorithm: str = "random_forest",
        output_model_path: str | Path | None = None,
    ) -> dict[str, Any]:
        src = Path(csv_path)
        if not src.exists():
            raise FileNotFoundError(f"Labelled recommendation dataset CSV not found at '{src}'.")

        import joblib  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
        from sklearn.model_selection import StratifiedKFold, cross_val_score  # noqa: PLC0415

        X_rows: list[list[float]] = []
        y_raw: list[str] = []
        with src.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for idx, row in enumerate(reader, start=1):
                label = str(row.get("label", "")).strip()
                if label not in RECOVERY_CATEGORIES:
                    raise ValueError(f"Row {idx}: invalid recovery category '{label}'.")
                X_rows.append([float(row[col]) for col in RECOMMENDATION_FEATURE_NAMES])
                y_raw.append(label)

        if len(X_rows) < 20:
            raise ValueError("Provide at least 20 labelled component rows before training.")

        X = np.asarray(X_rows, dtype=float)
        algo_key = algorithm.strip().lower()
        cv_folds = min(5, max(2, len(X_rows) // 6))
        cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)

        if algo_key == "xgboost":
            from xgboost import XGBClassifier  # noqa: PLC0415

            label_to_int = {label: i for i, label in enumerate(RECOVERY_CATEGORIES)}
            y_idx = np.array([label_to_int[label] for label in y_raw], dtype=int)
            model = XGBClassifier(
                n_estimators=150,
                max_depth=4,
                learning_rate=0.08,
                random_state=42,
                eval_metric="mlogloss",
            )
            cv_acc = cross_val_score(model, X, y_idx, cv=cv, scoring="accuracy").mean()
            model.fit(X, y_idx)
            out_path = Path(output_model_path or "weights/recommendation_xgb.joblib")
        else:
            from sklearn.ensemble import RandomForestClassifier  # noqa: PLC0415

            algo_key = "random_forest"
            model = RandomForestClassifier(
                n_estimators=180,
                random_state=42,
                class_weight="balanced",
            )
            cv_acc = cross_val_score(model, X, y_raw, cv=cv, scoring="accuracy").mean()
            model.fit(X, y_raw)
            out_path = Path(output_model_path or "weights/recommendation_rf.joblib")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        bundle = {
            "model": model,
            "classes": list(RECOVERY_CATEGORIES),
            "feature_names": list(RECOMMENDATION_FEATURE_NAMES),
            "background_X": X[: min(len(X), 100)],
        }
        joblib.dump(bundle, out_path)

        return {
            "algorithm": algo_key,
            "samples": len(X_rows),
            "cv_folds": cv_folds,
            "cv_mean_accuracy": round(float(cv_acc), 4),
            "model_path": str(out_path),
        }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train RF/XGBoost recovery recommendation model.")
    parser.add_argument("--csv", required=True, help="Path to labelled CSV dataset")
    parser.add_argument("--algo", choices=["random_forest", "xgboost"], default="random_forest")
    parser.add_argument("--out", default=None, help="Output joblib path")
    args = parser.parse_args()
    print(json.dumps(RecommendationModelTrainer().train_from_csv(args.csv, args.algo, args.out), indent=2))
