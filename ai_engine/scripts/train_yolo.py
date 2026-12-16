"""CLI script to train the ReMatriX AI 10-class YOLO electronic component detector."""

import argparse
import json
from pathlib import Path
import sys

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from ai_engine.training import ComponentYOLOTrainer, TrainingConfig  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Train YOLO component detection model.")
    parser.add_argument("--data", default="configs/dataset.yaml", help="Path to dataset.yaml")
    parser.add_argument("--cfg", default="configs/yolo_components.yaml", help="Path to hyperparameters YAML")
    parser.add_argument(
        "--weights-out",
        type=Path,
        default=None,
        help="Optional override for the output checkpoint path configured in --cfg",
    )
    parser.add_argument("--epochs", type=int, default=None, help="Optional epoch override")
    parser.add_argument("--resume", action="store_true", help="Resume from the configured run's last.pt checkpoint")
    parser.add_argument(
        "--device",
        default=None,
        help="Optional PyTorch device override ('auto', 'cpu', '0'); otherwise use --cfg",
    )
    args = parser.parse_args()

    config = TrainingConfig.from_yaml(
        dataset_yaml=args.data,
        hyperparams_yaml=args.cfg,
        output_weights_path=args.weights_out,
    )
    if args.device is not None:
        config.device = args.device
    if args.epochs is not None:
        config.epochs = args.epochs
    if args.resume:
        config.resume = True

    trainer = ComponentYOLOTrainer()
    summary = trainer.train(config)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
