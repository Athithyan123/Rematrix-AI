"""CLI script to validate trained ReMatriX AI YOLO weights on val/test dataset splits."""

import argparse
import json
from pathlib import Path
import sys

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from ai_engine.training import ComponentYOLOValidator  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate trained YOLO electronic component model.")
    parser.add_argument("--weights", default="weights/pcb_yolo_best.pt", help="Path to trained YOLO .pt weights")
    parser.add_argument("--data", default="configs/dataset.yaml", help="Path to dataset.yaml")
    parser.add_argument("--split", default="val", choices=["val", "test"], help="Dataset split to evaluate")
    parser.add_argument("--project", type=Path, default=None, help="Optional directory for validation outputs")
    parser.add_argument("--name", default=None, help="Optional validation run name")
    args = parser.parse_args()

    validator = ComponentYOLOValidator()
    metrics = validator.validate(
        weights_path=args.weights,
        dataset_yaml=args.data,
        split=args.split,
        project=args.project,
        name=args.name,
    )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
