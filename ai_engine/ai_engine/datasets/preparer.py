"""Raw-to-YOLO dataset splitting, deduplication, and data.yaml generation."""

from pathlib import Path
import json
import math
import random
import shutil
from typing import Any
import yaml

from ai_engine.config import COMPONENT_CLASSES
from ai_engine.datasets.cleaner import (
    SUPPORTED_IMAGE_EXTENSIONS,
    _validate_yolo_label_file,
    _verify_image_integrity,
)


class DatasetPreparer:
    """Splits matched raw images & YOLO labels into train/val/test without data leakage."""

    def prepare_existing_splits(
        self,
        *,
        source_dataset_dir: str | Path,
        output_dataset_dir: str | Path,
    ) -> dict[str, Any]:
        """Copy an existing YOLO split layout, preserving splits and removing repeated boxes."""
        source_root = Path(source_dataset_dir).resolve()
        output_root = Path(output_dataset_dir).resolve()
        if not source_root.is_dir():
            raise FileNotFoundError(f"Source dataset directory not found at '{source_root}'.")
        if output_root == source_root or source_root in output_root.parents:
            raise ValueError("Output dataset must be separate from the source dataset.")
        if output_root.exists():
            raise FileExistsError(f"Output dataset directory already exists at '{output_root}'.")

        source_yaml = source_root / "data.yaml"
        if not source_yaml.is_file():
            raise FileNotFoundError(f"Source dataset YAML not found at '{source_yaml}'.")
        source_config = yaml.safe_load(source_yaml.read_text(encoding="utf-8")) or {}
        raw_names = source_config.get("names")
        if isinstance(raw_names, dict):
            try:
                indexed_names = {int(key): value for key, value in raw_names.items()}
            except (TypeError, ValueError) as exc:
                raise ValueError("Source class names must use contiguous integer IDs starting at 0.") from exc
            if sorted(indexed_names) != list(range(len(indexed_names))):
                raise ValueError("Source class names must use contiguous integer IDs starting at 0.")
            class_names = [indexed_names[index] for index in range(len(indexed_names))]
        elif isinstance(raw_names, list):
            class_names = raw_names
        else:
            raise ValueError("Source dataset YAML must define class names as a list or integer-keyed mapping.")
        if (
            not class_names
            or any(not isinstance(name, str) or not name for name in class_names)
            or len(set(class_names)) != len(class_names)
        ):
            raise ValueError("Source class names must be non-empty, unique strings.")
        if source_config.get("nc", len(class_names)) != len(class_names):
            raise ValueError("Source dataset YAML 'nc' does not match the number of class names.")

        split_paths = {"train": "train", "valid": "val", "test": "test"}
        prepared_pairs: dict[str, list[tuple[Path, Path, str]]] = {
            "train": [],
            "val": [],
            "test": [],
        }
        source_counts: dict[str, dict[str, Any]] = {}
        prepared_counts: dict[str, dict[str, Any]] = {}
        duplicate_rows: list[dict[str, Any]] = []
        source_class_counts = {split: {} for split in split_paths}
        prepared_class_counts = {split: {} for split in ("train", "val", "test")}

        for source_split, output_split in split_paths.items():
            image_dir = source_root / source_split / "images"
            label_dir = source_root / source_split / "labels"
            if not image_dir.is_dir() or not label_dir.is_dir():
                raise FileNotFoundError(
                    f"Source split '{source_split}' must contain images and labels directories."
                )

            image_candidates: dict[str, list[Path]] = {}
            for path in sorted(image_dir.iterdir()):
                if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    image_candidates.setdefault(path.stem, []).append(path)
            duplicate_stems = sorted(stem for stem, paths in image_candidates.items() if len(paths) > 1)
            if duplicate_stems:
                raise ValueError(
                    f"Source split '{source_split}' has multiple images for stems: {duplicate_stems[:10]}"
                )
            images = {stem: paths[0] for stem, paths in image_candidates.items()}
            labels = {
                path.stem: path
                for path in sorted(label_dir.iterdir())
                if path.is_file() and path.suffix.lower() == ".txt"
            }
            missing_labels = sorted(set(images) - set(labels))
            missing_images = sorted(set(labels) - set(images))
            if missing_labels or missing_images:
                raise ValueError(
                    f"Source split '{source_split}' has unmatched files "
                    f"(missing labels: {missing_labels[:10]}, missing images: {missing_images[:10]})."
                )

            original_annotation_count = 0
            original_empty_count = 0
            prepared_annotation_count = 0
            prepared_empty_count = 0
            pairs: list[tuple[Path, Path, str]] = []
            for stem in sorted(images):
                image_path = images[stem]
                label_path = labels[stem]
                image_ok, _, image_error = _verify_image_integrity(image_path)
                if not image_ok:
                    raise ValueError(f"Invalid source image '{image_path}': {image_error}.")
                label_errors, class_counts, is_empty = _validate_yolo_label_file(
                    label_path,
                    num_classes=len(class_names),
                )
                if label_errors:
                    raise ValueError(f"Invalid source labels in '{label_path}': {label_errors}.")

                original_annotation_count += sum(class_counts.values())
                if is_empty:
                    original_empty_count += 1
                for class_id, count in class_counts.items():
                    source_class_counts[source_split][class_id] = (
                        source_class_counts[source_split].get(class_id, 0) + count
                    )

                text = label_path.read_text(encoding="utf-8")
                lines = text.splitlines(keepends=True)
                kept_lines: list[str] = []
                seen_boxes: dict[tuple[int, float, float, float, float], int] = {}
                kept_class_counts: dict[int, int] = {}
                for line_number, line in enumerate(lines, start=1):
                    stripped = line.strip()
                    if not stripped:
                        kept_lines.append(line)
                        continue
                    class_id, x_center, y_center, width, height = stripped.split()
                    box = (
                        int(class_id),
                        float(x_center),
                        float(y_center),
                        float(width),
                        float(height),
                    )
                    if box in seen_boxes:
                        duplicate_rows.append(
                            {
                                "source_file": str(label_path.relative_to(source_root)),
                                "line": line_number,
                                "duplicate_of_line": seen_boxes[box],
                                "class_id": box[0],
                                "annotation": stripped,
                            }
                        )
                        continue
                    seen_boxes[box] = line_number
                    kept_lines.append(line)
                    kept_class_counts[box[0]] = kept_class_counts.get(box[0], 0) + 1

                prepared_annotation_count += sum(kept_class_counts.values())
                if not kept_class_counts:
                    prepared_empty_count += 1
                for class_id, count in kept_class_counts.items():
                    prepared_class_counts[output_split][class_id] = (
                        prepared_class_counts[output_split].get(class_id, 0) + count
                    )
                pairs.append((image_path, label_path, "".join(kept_lines)))

            source_counts[source_split] = {
                "images": len(images),
                "labels": len(labels),
                "matched_pairs": len(pairs),
                "annotations": original_annotation_count,
                "empty_labels": original_empty_count,
            }
            prepared_counts[output_split] = {
                "images": len(pairs),
                "labels": len(pairs),
                "matched_pairs": len(pairs),
                "annotations": prepared_annotation_count,
                "empty_labels": prepared_empty_count,
            }
            prepared_pairs[output_split] = pairs

        for output_split, pairs in prepared_pairs.items():
            image_output = output_root / "images" / output_split
            label_output = output_root / "labels" / output_split
            image_output.mkdir(parents=True, exist_ok=True)
            label_output.mkdir(parents=True, exist_ok=True)
            for image_path, label_path, cleaned_text in pairs:
                shutil.copy2(image_path, image_output / image_path.name)
                if cleaned_text == label_path.read_text(encoding="utf-8"):
                    shutil.copy2(label_path, label_output / label_path.name)
                else:
                    (label_output / label_path.name).write_text(cleaned_text, encoding="utf-8")

        data_yaml_path = output_root / "data.yaml"
        data_yaml_path.write_text(
            yaml.safe_dump(
                {
                    "path": ".",
                    "train": "images/train",
                    "val": "images/val",
                    "test": "images/test",
                    "nc": len(class_names),
                    "names": class_names,
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        report: dict[str, Any] = {
            "source_dataset_dir": str(source_root),
            "prepared_dataset_dir": str(output_root),
            "class_names": class_names,
            "class_ids": {str(index): name for index, name in enumerate(class_names)},
            "original_split_counts": source_counts,
            "prepared_split_counts": prepared_counts,
            "original_class_counts": source_class_counts,
            "prepared_class_counts": prepared_class_counts,
            "duplicate_annotation_rows_removed": duplicate_rows,
            "operations": [
                "Validated all source image-label pairs and YOLO annotations before copying.",
                "Preserved the source split assignment (valid renamed to val for YOLO convention).",
                "Copied image bytes without resizing or re-encoding.",
                "Removed repeated annotations with identical class and bounding-box coordinates.",
                "Preserved empty-label/background images and all other valid annotations.",
            ],
            "data_yaml": str(data_yaml_path),
        }
        report_path = output_root / "preparation_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        report["preparation_report"] = str(report_path)
        return report

    def prepare_from_raw(
        self,
        *,
        raw_images_dir: str | Path,
        raw_labels_dir: str | Path,
        output_dataset_dir: str | Path,
        train_ratio: float = 0.7,
        val_ratio: float = 0.2,
        test_ratio: float = 0.1,
        seed: int = 42,
        class_names: tuple[str, ...] = COMPONENT_CLASSES,
    ) -> dict[str, Any]:
        images_src = Path(raw_images_dir)
        labels_src = Path(raw_labels_dir)
        out_root = Path(output_dataset_dir)

        if not images_src.exists() or not images_src.is_dir():
            raise FileNotFoundError(f"Raw images directory not found at '{images_src}'.")
        if not labels_src.exists() or not labels_src.is_dir():
            raise FileNotFoundError(f"Raw labels directory not found at '{labels_src}'.")
        ratios = (train_ratio, val_ratio, test_ratio)
        if not all(math.isfinite(ratio) for ratio in ratios):
            raise ValueError("Split ratios must be finite numbers.")
        if any(ratio < 0.0 or ratio > 1.0 for ratio in ratios):
            raise ValueError("Split ratios must each be between 0.0 and 1.0.")
        if abs((train_ratio + val_ratio + test_ratio) - 1.0) > 1e-6:
            raise ValueError("train_ratio, val_ratio, and test_ratio must sum to 1.0.")
        if train_ratio <= 0.0 or val_ratio <= 0.0:
            raise ValueError("train_ratio and val_ratio must be greater than 0.0.")
        if not class_names or len(set(class_names)) != len(class_names):
            raise ValueError("class_names must contain unique class names.")
        for split in ("train", "val", "test"):
            image_dir = out_root / "images" / split
            label_dir = out_root / "labels" / split
            has_existing_data = (
                image_dir.exists()
                and any(
                    path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
                    for path in image_dir.iterdir()
                )
            ) or (
                label_dir.exists()
                and any(path.is_file() and path.suffix.lower() == ".txt" for path in label_dir.iterdir())
            )
            if has_existing_data:
                raise FileExistsError(
                    f"Output split '{split}' already contains dataset files at '{out_root}'. "
                    "Choose an empty output directory to avoid mixing split assignments."
                )

        image_candidates: dict[str, list[Path]] = {}
        for path in sorted(images_src.iterdir()):
            if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                image_candidates.setdefault(path.stem, []).append(path)
        duplicate_stems = sorted(stem for stem, paths in image_candidates.items() if len(paths) > 1)
        raw_images = {
            stem: paths[0]
            for stem, paths in image_candidates.items()
            if len(paths) == 1
        }
        raw_labels = {
            p.stem: p
            for p in sorted(labels_src.iterdir())
            if p.is_file() and p.suffix.lower() == ".txt"
        }

        missing_labels = sorted(str(p) for stem, p in raw_images.items() if stem not in raw_labels)
        missing_images = sorted(str(p) for stem, p in raw_labels.items() if stem not in raw_images)

        matched_stems = sorted(set(raw_images) & set(raw_labels))
        if not matched_stems:
            raise ValueError(
                f"No matching image-label stem pairs found between '{images_src}' and '{labels_src}'."
            )

        seen_hashes: set[str] = set()
        unique_pairs: list[tuple[Path, Path]] = []
        skipped_corrupted: list[str] = []
        skipped_duplicates: list[str] = []
        invalid_labels: list[dict[str, Any]] = []

        for stem in matched_stems:
            img_path = raw_images[stem]
            lbl_path = raw_labels[stem]
            ok, sha256, _ = _verify_image_integrity(img_path)
            if not ok:
                skipped_corrupted.append(str(img_path))
                continue
            label_errors, _, _ = _validate_yolo_label_file(lbl_path, num_classes=len(class_names))
            if label_errors:
                invalid_labels.append({"file": str(lbl_path), "errors": label_errors})
                continue
            if sha256 and sha256 in seen_hashes:
                skipped_duplicates.append(str(img_path))
                continue
            if sha256:
                seen_hashes.add(sha256)
            unique_pairs.append((img_path, lbl_path))

        if not unique_pairs:
            raise ValueError(
                "No valid unique image-label pairs remain after image integrity, annotation, and "
                "deduplication checks."
            )

        active_ratios = {
            "train": train_ratio,
            "val": val_ratio,
            "test": test_ratio,
        }
        active_ratios = {split: ratio for split, ratio in active_ratios.items() if ratio > 0.0}
        if len(unique_pairs) < len(active_ratios):
            raise ValueError(
                f"At least {len(active_ratios)} valid unique image-label pairs are required "
                "to populate every requested split."
            )

        rng = random.Random(seed)
        rng.shuffle(unique_pairs)

        total = len(unique_pairs)
        split_counts = {split: 1 for split in active_ratios}
        remaining = total - len(active_ratios)
        ratio_total = sum(active_ratios.values())
        fractional_counts: list[tuple[float, str]] = []
        for split, ratio in active_ratios.items():
            exact = remaining * ratio / ratio_total
            whole = int(exact)
            split_counts[split] += whole
            fractional_counts.append((exact - whole, split))
        unassigned = total - sum(split_counts.values())
        for _, split in sorted(fractional_counts, reverse=True)[:unassigned]:
            split_counts[split] += 1

        split_assignments = {
            "train": [],
            "val": [],
            "test": [],
        }
        offset = 0
        for split_name in ("train", "val", "test"):
            count = split_counts.get(split_name, 0)
            split_assignments[split_name] = unique_pairs[offset : offset + count]
            offset += count

        written_split_counts: dict[str, int] = {}
        for split_name, pairs in split_assignments.items():
            img_dest_dir = out_root / "images" / split_name
            lbl_dest_dir = out_root / "labels" / split_name
            img_dest_dir.mkdir(parents=True, exist_ok=True)
            lbl_dest_dir.mkdir(parents=True, exist_ok=True)
            for img_path, lbl_path in pairs:
                shutil.copy2(str(img_path), str(img_dest_dir / img_path.name))
                shutil.copy2(str(lbl_path), str(lbl_dest_dir / lbl_path.name))
            written_split_counts[split_name] = len(pairs)

        yaml_payload = {
            "path": ".",
            "train": "images/train",
            "val": "images/val",
            "test": "images/test",
            "nc": len(class_names),
            "names": {idx: name for idx, name in enumerate(class_names)},
        }
        data_yaml_path = out_root / "data.yaml"
        data_yaml_path.write_text(yaml.safe_dump(yaml_payload, sort_keys=False), encoding="utf-8")

        return {
            "total_raw_images": len(raw_images),
            "total_raw_labels": len(raw_labels),
            "matched_pairs": len(matched_stems),
            "unique_valid_pairs": len(unique_pairs),
            "missing_labels": missing_labels,
            "missing_images": missing_images,
            "duplicate_stems": duplicate_stems,
            "invalid_labels": invalid_labels,
            "skipped_corrupted": skipped_corrupted,
            "skipped_duplicates": skipped_duplicates,
            "splits": written_split_counts,
            "data_yaml": str(data_yaml_path),
        }
