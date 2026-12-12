"""Scikit-learn supervised training pipeline for Component Condition & Reusability Assessment.

Requires a properly labelled CSV dataset with columns:
  visual_integrity_norm, severe_flag_count, repairable_flag_count,
  dark_burn_pixel_ratio, oxidation_tint_ratio, test_performed,
  test_passed, test_failed, label
where `label` is one of:
  - Potentially Reusable
  - Requires Inspection
  - Potentially Repairable
  - Suitable for Material Recovery
"""

import csv
import json
from pathlib import Path
from typing import Any

from ai_engine.assessment.classifier import ASSESSMENT_CATEGORIES

FEATURE_COLUMNS = (
    "visual_integrity_norm",
    "severe_flag_count",
    "repairable_flag_count",
    "dark_burn_pixel_ratio",
    "oxidation_tint_ratio",
    "test_performed",
    "test_passed",
    "test_failed",
)


class AssessmentModelTrainer:
    """Trains and cross-validates a Scikit-learn classifier on properly labelled assessment data."""

    def train_from_csv(
        self,
        csv_path: str | Path,
        output_model_path: str | Path = "weights/assessment_rf.joblib",
    ) -> dict[str, Any]:
        src = Path(csv_path)
        if not src.exists():
            raise FileNotFoundError(f"Labelled assessment dataset CSV not found at '{src}'.")

        import joblib  # noqa: PLC0415
        from sklearn.ensemble import RandomForestClassifier  # noqa: PLC0415
        from sklearn.model_selection import cross_val_score  # noqa: PLC0415

        X: list[list[float]] = []
        y: list[str] = []
        with src.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row_idx, row in enumerate(reader, start=1):
                label = str(row.get("label", "")).strip()
                if label not in ASSESSMENT_CATEGORIES:
                    raise ValueError(f"Row {row_idx}: invalid assessment label '{label}'.")
                X.append([float(row[col]) for col in FEATURE_COLUMNS])
                y.append(label)

        if len(X) < 12:
            raise ValueError("Provide at least 12 labelled samples before training the classifier.")

        clf = RandomForestClassifier(n_estimators=150, random_state=42, class_weight="balanced")
        cv_folds = min(5, max(2, len(X) // 4))
        cv_scores = cross_val_score(clf, X, y, cv=cv_folds, scoring="accuracy")
        clf.fit(X, y)

        out_path = Path(output_model_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(clf, out_path)

        return {
            "samples": len(X),
            "classes": sorted(set(y)),
            "cv_folds": cv_folds,
            "cv_mean_accuracy": round(float(cv_scores.mean()), 4),
            "model_path": str(out_path),
        }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Train Scikit-learn component condition assessment model.")
    parser.add_argument("--csv", required=True, help="Path to labelled assessment CSV")
    parser.add_argument("--out", default="weights/assessment_rf.joblib", help="Output joblib path")
    args = parser.parse_args()
    summary = AssessmentModelTrainer().train_from_csv(args.csv, args.out)
    print(json.dumps(summary, indent=2))
