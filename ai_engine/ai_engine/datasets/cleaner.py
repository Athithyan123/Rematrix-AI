"""YOLO dataset auditing, integrity validation, and invalid-sample quarantine."""

from dataclasses import asdict, dataclass, field
import hashlib
import math
from pathlib import Path
import shutil
from typing import Any

from ai_engine.config import COMPONENT_CLASSES

SUPPORTED_IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
DATASET_SPLITS: tuple[str, ...] = ("train", "val", "test")


def _compute_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_image_integrity(image_path: Path) -> tuple[bool, str | None, str | None]:
    """Check that an image is non-empty, decodable, and return its SHA-256 digest."""
    if not image_path.exists() or not image_path.is_file():
        return False, None, "image_file_missing"
    if image_path.stat().st_size == 0:
        return False, None, "empty_image_file"

    sha256 = _compute_sha256(image_path)

    try:
        import cv2  # noqa: PLC0415

        img = cv2.imread(str(image_path))
        if img is None or img.size == 0 or img.shape[0] <= 0 or img.shape[1] <= 0:
            return False, sha256, "opencv_decode_failed"
        return True, sha256, None
    except ImportError:
        pass

    try:
        from PIL import Image  # noqa: PLC0415

        with Image.open(image_path) as pil_img:
            pil_img.verify()
        return True, sha256, None
    except Exception as exc:
        return False, sha256, f"image_decode_failed: {exc}"


def _validate_yolo_label_file(
    label_path: Path,
    *,
    num_classes: int,
) -> tuple[list[dict[str, Any]], dict[int, int], bool]:
    """Validate YOLO `.txt` annotations (`class_id x_center y_center width height`)."""
    errors: list[dict[str, Any]] = []
    class_counts: dict[int, int] = {}

    try:
        text = label_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [{"line": 0, "reason": f"label_read_error: {exc}"}], class_counts, False

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return errors, class_counts, True

    for line_no, line in enumerate(lines, start=1):
        parts = line.split()
        if len(parts) != 5:
            errors.append(
                {
                    "line": line_no,
                    "reason": f"expected 5 whitespace-separated fields, found {len(parts)}",
                }
            )
            continue

        raw_cls, raw_x, raw_y, raw_w, raw_h = parts
        try:
            cls_id = int(raw_cls)
        except ValueError:
            errors.append({"line": line_no, "reason": f"non_integer_class_id: '{raw_cls}'"})
            continue

        if cls_id < 0 or cls_id >= num_classes:
            errors.append(
                {
                    "line": line_no,
                    "reason": f"class_id_out_of_range: {cls_id} (expected 0..{num_classes - 1})",
                }
            )
            continue

        try:
            xc, yc, bw, bh = float(raw_x), float(raw_y), float(raw_w), float(raw_h)
        except ValueError:
            errors.append({"line": line_no, "reason": "non_numeric_bbox_coordinates"})
            continue

        if not all(math.isfinite(val) for val in (xc, yc, bw, bh)):
            errors.append({"line": line_no, "reason": "non_finite_bbox_coordinates"})
            continue

        if not (0.0 <= xc <= 1.0 and 0.0 <= yc <= 1.0 and 0.0 < bw <= 1.0 and 0.0 < bh <= 1.0):
            errors.append(
                {
                    "line": line_no,
                    "reason": f"bbox_out_of_normalized_bounds: ({xc}, {yc}, {bw}, {bh})",
                }
            )
            continue

        x1 = xc - bw / 2.0
        y1 = yc - bh / 2.0
        x2 = xc + bw / 2.0
        y2 = yc + bh / 2.0
        if x1 < 0.0 or y1 < 0.0 or x2 > 1.0 or y2 > 1.0:
            errors.append(
                {
                    "line": line_no,
                    "reason": f"bbox_exceeds_image_frame: [{x1:.4f}, {y1:.4f}, {x2:.4f}, {y2:.4f}]",
                }
            )
            continue

        class_counts[cls_id] = class_counts.get(cls_id, 0) + 1

    return errors, class_counts, False


@dataclass(slots=True)
class DatasetAuditReport:
    dataset_dir: str
    num_classes: int
    valid: bool
    splits: dict[str, dict[str, Any]] = field(default_factory=dict)
    missing_split_directories: list[str] = field(default_factory=list)
    missing_images: list[str] = field(default_factory=list)
    missing_labels: list[str] = field(default_factory=list)
    corrupted_images: list[dict[str, str]] = field(default_factory=list)
    duplicate_images: list[dict[str, str]] = field(default_factory=list)
    split_leakage: list[dict[str, str]] = field(default_factory=list)
    invalid_labels: list[dict[str, Any]] = field(default_factory=list)
    empty_label_files: list[str] = field(default_factory=list)
    quarantined_files: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DatasetCleaner:
    """Audits YOLO component detection datasets for integrity, splits, boxes, and duplicates."""

    def __init__(self, num_classes: int = len(COMPONENT_CLASSES)) -> None:
        if num_classes <= 0:
            raise ValueError("num_classes must be a positive integer.")
        self.num_classes = num_classes

    @staticmethod
    def _quarantine_pair(
        dataset_root: Path,
        split: str,
        *,
        image_path: Path | None = None,
        label_path: Path | None = None,
    ) -> list[str]:
        moved: list[str] = []
        q_img_dir = dataset_root / "quarantine" / split / "images"
        q_lbl_dir = dataset_root / "quarantine" / split / "labels"
        if image_path is not None and image_path.exists():
            q_img_dir.mkdir(parents=True, exist_ok=True)
            dest = q_img_dir / image_path.name
            shutil.move(str(image_path), str(dest))
            moved.append(str(dest))
        if label_path is not None and label_path.exists():
            q_lbl_dir.mkdir(parents=True, exist_ok=True)
            dest = q_lbl_dir / label_path.name
            shutil.move(str(label_path), str(dest))
            moved.append(str(dest))
        return moved

    def audit_and_clean(
        self,
        dataset_dir: str | Path,
        *,
        quarantine_invalid: bool = False,
    ) -> DatasetAuditReport:
        root = Path(dataset_dir)
        if not root.exists():
            raise FileNotFoundError(f"YOLO dataset directory not found at '{root}'.")

        report = DatasetAuditReport(
            dataset_dir=str(root),
            num_classes=self.num_classes,
            valid=True,
        )

        seen_hashes: dict[str, tuple[str, str]] = {}
        seen_stems: dict[str, str] = {}

        for split in DATASET_SPLITS:
            img_dir = root / "images" / split
            lbl_dir = root / "labels" / split
            split_summary: dict[str, Any] = {
                "images_dir_exists": img_dir.exists(),
                "labels_dir_exists": lbl_dir.exists(),
                "image_count": 0,
                "label_count": 0,
                "valid_pairs": 0,
                "annotation_count": 0,
                "class_distribution": {},
            }

            if not img_dir.exists() or not lbl_dir.exists():
                report.warnings.append(f"Split '{split}' is missing images or labels directory.")
                if not img_dir.exists():
                    report.missing_split_directories.append(str(img_dir))
                if not lbl_dir.exists():
                    report.missing_split_directories.append(str(lbl_dir))
                report.splits[split] = split_summary
                continue

            images_by_stem: dict[str, Path] = {}
            duplicate_stem_images: list[Path] = []
            for entry in sorted(img_dir.iterdir()):
                if entry.is_file() and entry.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    if entry.stem in images_by_stem:
                        duplicate_stem_images.append(entry)
                    else:
                        images_by_stem[entry.stem] = entry

            labels_by_stem = {
                entry.stem: entry
                for entry in sorted(lbl_dir.iterdir())
                if entry.is_file() and entry.suffix.lower() == ".txt"
            }

            split_summary["image_count"] = len(images_by_stem) + len(duplicate_stem_images)
            split_summary["label_count"] = len(labels_by_stem)

            for dup_stem_path in duplicate_stem_images:
                report.duplicate_images.append(
                    {
                        "split": split,
                        "file": str(dup_stem_path),
                        "reason": "duplicate_filename_stem_different_extension",
                    }
                )
                if quarantine_invalid:
                    report.quarantined_files.extend(
                        self._quarantine_pair(root, split, image_path=dup_stem_path)
                    )

            for stem, lbl_path in labels_by_stem.items():
                if stem not in images_by_stem:
                    report.missing_images.append(str(lbl_path))
                    if quarantine_invalid:
                        report.quarantined_files.extend(
                            self._quarantine_pair(root, split, label_path=lbl_path)
                        )

            for stem, img_path in images_by_stem.items():
                lbl_path = labels_by_stem.get(stem)
                if lbl_path is None:
                    report.missing_labels.append(str(img_path))
                    if quarantine_invalid:
                        report.quarantined_files.extend(
                            self._quarantine_pair(root, split, image_path=img_path)
                        )
                    continue

                if stem in seen_stems:
                    report.split_leakage.append(
                        {
                            "type": "duplicate_stem_across_splits",
                            "stem": stem,
                            "first_split": seen_stems[stem],
                            "duplicate_split": split,
                            "file": str(img_path),
                        }
                    )
                else:
                    seen_stems[stem] = split

                img_ok, sha256, img_err = _verify_image_integrity(img_path)
                if not img_ok:
                    report.corrupted_images.append(
                        {"split": split, "file": str(img_path), "reason": img_err or "corrupt_image"}
                    )
                    if quarantine_invalid:
                        report.quarantined_files.extend(
                            self._quarantine_pair(root, split, image_path=img_path, label_path=lbl_path)
                        )
                    continue

                if sha256 is not None:
                    if sha256 in seen_hashes:
                        orig_split, orig_file = seen_hashes[sha256]
                        report.duplicate_images.append(
                            {
                                "split": split,
                                "file": str(img_path),
                                "duplicate_of": orig_file,
                                "sha256": sha256,
                            }
                        )
                        if orig_split != split:
                            report.split_leakage.append(
                                {
                                    "type": "identical_image_hash_across_splits",
                                    "first_split": orig_split,
                                    "first_file": orig_file,
                                    "duplicate_split": split,
                                    "duplicate_file": str(img_path),
                                    "sha256": sha256,
                                }
                            )
                        if quarantine_invalid:
                            report.quarantined_files.extend(
                                self._quarantine_pair(root, split, image_path=img_path, label_path=lbl_path)
                            )
                        continue
                    seen_hashes[sha256] = (split, str(img_path))

                label_errors, cls_counts, is_empty = _validate_yolo_label_file(
                    lbl_path, num_classes=self.num_classes
                )
                if is_empty:
                    report.empty_label_files.append(str(lbl_path))
                if label_errors:
                    report.invalid_labels.append(
                        {"split": split, "file": str(lbl_path), "errors": label_errors}
                    )
                    if quarantine_invalid:
                        report.quarantined_files.extend(
                            self._quarantine_pair(root, split, image_path=img_path, label_path=lbl_path)
                        )
                    continue

                split_summary["valid_pairs"] += 1
                split_summary["annotation_count"] += sum(cls_counts.values())
                for cls_id, cnt in cls_counts.items():
                    key = str(cls_id)
                    split_summary["class_distribution"][key] = (
                        split_summary["class_distribution"].get(key, 0) + cnt
                    )

            report.splits[split] = split_summary

        train_pairs = report.splits.get("train", {}).get("valid_pairs", 0)
        val_pairs = report.splits.get("val", {}).get("valid_pairs", 0)
        if train_pairs == 0 or val_pairs == 0:
            report.warnings.append(
                "Training and validation splits must each contain at least 1 valid image-label pair."
            )

        has_integrity_errors = any(
            (
                report.missing_images,
                report.missing_labels,
                report.missing_split_directories,
                report.corrupted_images,
                report.duplicate_images,
                report.split_leakage,
                report.invalid_labels,
            )
        )
        report.valid = (not has_integrity_errors) and train_pairs > 0 and val_pairs > 0
        return report
