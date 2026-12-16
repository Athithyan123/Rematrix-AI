"""CLI utility to prepare, split, and clean an e-waste YOLO component dataset."""

import argparse
import json
from pathlib import Path
import sys

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from ai_engine.datasets import DatasetCleaner, DatasetPreparer  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare and clean YOLO component detection dataset.")
    parser.add_argument("--raw-images", type=Path, help="Directory of raw e-waste images")
    parser.add_argument("--raw-labels", type=Path, help="Directory of matching YOLO .txt label files")
    parser.add_argument("--output-dir", type=Path, required=True, help="Output YOLO dataset directory")
    parser.add_argument("--quarantine-invalid", action="store_true", help="Move corrupt/invalid pairs into quarantine/")
    args = parser.parse_args()

    if bool(args.raw_images) != bool(args.raw_labels):
        parser.error("--raw-images and --raw-labels must be provided together.")

    if args.raw_images and args.raw_labels:
        preparer = DatasetPreparer()
        prep_summary = preparer.prepare_from_raw(
            raw_images_dir=args.raw_images,
            raw_labels_dir=args.raw_labels,
            output_dataset_dir=args.output_dir,
        )
        print("Prepared dataset:", prep_summary)

    cleaner = DatasetCleaner()
    audit = cleaner.audit_and_clean(args.output_dir, quarantine_invalid=args.quarantine_invalid)
    print(json.dumps(audit.to_dict(), indent=2))
    if not audit.valid:
        raise SystemExit("Dataset audit failed; fix the reported issues before training.")


if __name__ == "__main__":
    main()
