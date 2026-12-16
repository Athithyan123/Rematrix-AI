"""Unit tests for ai_engine.datasets, training config, and CLI script imports."""

from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import zlib

import pytest
import yaml

from ai_engine.config import COMPONENT_CLASSES
from ai_engine.datasets import (
    DatasetCleaner,
    DatasetPreparer,
    YOLOAugmentationConfig,
)
from ai_engine.training import ComponentYOLOTrainer, ComponentYOLOValidator, TrainingConfig

AI_ENGINE_ROOT = Path(__file__).resolve().parents[1]


def _make_png(width: int = 32, height: int = 32, rgb: tuple[int, int, int] = (20, 83, 45)) -> bytes:
    row = b"\x00" + bytes(rgb) * width
    raw = row * height

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def _build_split_tree(root: Path) -> None:
    for split in ("train", "val", "test"):
        (root / "images" / split).mkdir(parents=True, exist_ok=True)
        (root / "labels" / split).mkdir(parents=True, exist_ok=True)


def test_training_and_dataset_classes_import_and_load_configs() -> None:
    aug = YOLOAugmentationConfig()
    aug_dict = aug.to_dict()
    assert aug_dict["mosaic"] == 0.8
    assert aug_dict["fliplr"] == 0.5

    cfg_cpu = TrainingConfig.from_yaml(
        AI_ENGINE_ROOT / "datasets" / "pcb_components" / "data.yaml",
        AI_ENGINE_ROOT / "configs" / "yolo_components_cpu.yaml",
    )
    assert cfg_cpu.base_model == "yolov8n.pt"
    assert cfg_cpu.batch == 1
    assert cfg_cpu.workers == 0
    assert cfg_cpu.epochs == 50
    assert cfg_cpu.output_weights_path == AI_ENGINE_ROOT / "weights" / "pcb_yolo_best.pt"

    cfg_smd = TrainingConfig.from_yaml(
        AI_ENGINE_ROOT / "datasets" / "processed" / "smd_component_detection" / "data.yaml",
        AI_ENGINE_ROOT / "configs" / "yolo_smd_cpu.yaml",
    )
    assert cfg_smd.base_model == "yolov8n.pt"
    assert cfg_smd.imgsz == 640
    assert cfg_smd.device == "cpu"
    assert cfg_smd.batch == 1
    assert cfg_smd.workers == 0
    assert cfg_smd.epochs == 50
    assert cfg_smd.patience == 15
    assert cfg_smd.runs_dir == AI_ENGINE_ROOT / "runs" / "smd_component_detection"
    assert cfg_smd.output_weights_path == (
        AI_ENGINE_ROOT / "runs" / "smd_component_detection" / "exports" / "pcb_yolo_best.pt"
    )
    assert cfg_smd.output_weights_path != cfg_cpu.output_weights_path
    assert ComponentYOLOValidator is not None

    with pytest.raises(FileNotFoundError, match="missing or empty"):
        ComponentYOLOTrainer.validate_dataset_yaml(cfg_cpu.dataset_yaml)


def test_dataset_preparer_splits_cleanly_without_leakage(tmp_path: Path) -> None:
    raw_img = tmp_path / "raw_images"
    raw_lbl = tmp_path / "raw_labels"
    out_dir = tmp_path / "prepared"
    raw_img.mkdir()
    raw_lbl.mkdir()

    for idx in range(5):
        (raw_img / f"board_{idx}.png").write_bytes(_make_png(rgb=(10 + idx * 10, 80, 40)))
        (raw_lbl / f"board_{idx}.txt").write_text(f"{idx % len(COMPONENT_CLASSES)} 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    # Add an extra duplicate image and an unmatched label to verify filtering
    (raw_img / "board_dup.png").write_bytes(_make_png(rgb=(10, 80, 40)))
    (raw_lbl / "board_dup.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    (raw_lbl / "orphan_only.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    (raw_img / "invalid_annotation.png").write_bytes(_make_png(rgb=(18, 80, 40)))
    (raw_lbl / "invalid_annotation.txt").write_text("10 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    summary = DatasetPreparer().prepare_from_raw(
        raw_images_dir=raw_img,
        raw_labels_dir=raw_lbl,
        output_dataset_dir=out_dir,
    )
    assert summary["unique_valid_pairs"] == 5
    assert len(summary["skipped_duplicates"]) == 1
    assert len(summary["missing_images"]) == 1
    assert len(summary["invalid_labels"]) == 1
    assert all(summary["splits"][split] > 0 for split in ("train", "val", "test"))
    assert Path(summary["data_yaml"]).exists()

    audit = DatasetCleaner().audit_and_clean(out_dir)
    assert audit.valid is True
    assert audit.split_leakage == []
    assert audit.duplicate_images == []


def test_prepare_existing_splits_preserves_classes_dimensions_and_dedupes_boxes(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source"
    output = tmp_path / "prepared"
    class_names = [
        "Capacitor",
        "Cylindrical_Cap",
        "IC",
        "L_or_FB",
        "Passive_Array",
        "Res_Array",
        "Resistor",
        "Transistor",
    ]
    (source / "data.yaml").parent.mkdir(parents=True)
    (source / "data.yaml").write_text(
        yaml.safe_dump({"nc": 8, "names": class_names}),
        encoding="utf-8",
    )
    split_data = {
        "train": (32, 32, "0 0.5 0.5 0.25 0.25\n0 0.5 0.5 0.25 0.25\n1 0.5 0.5 0.2 0.2\n"),
        "valid": (40, 32, ""),
        "test": (24, 24, "7 0.5 0.5 0.2 0.2\n"),
    }
    for split, (width, height, labels) in split_data.items():
        (source / split / "images").mkdir(parents=True)
        (source / split / "labels").mkdir(parents=True)
        (source / split / "images" / f"{split}_sample.png").write_bytes(
            _make_png(width=width, height=height, rgb=(width, height, 20))
        )
        (source / split / "labels" / f"{split}_sample.txt").write_text(labels, encoding="utf-8")

    report = DatasetPreparer().prepare_existing_splits(
        source_dataset_dir=source,
        output_dataset_dir=output,
    )

    assert report["class_names"] == class_names
    assert report["original_split_counts"]["train"]["annotations"] == 3
    assert report["prepared_split_counts"]["train"]["annotations"] == 2
    assert report["prepared_split_counts"]["val"]["empty_labels"] == 1
    assert report["duplicate_annotation_rows_removed"][0]["line"] == 2
    assert report["duplicate_annotation_rows_removed"][0]["duplicate_of_line"] == 1
    assert (source / "train" / "labels" / "train_sample.txt").read_text(encoding="utf-8").count(
        "0 0.5 0.5 0.25 0.25"
    ) == 2

    output_yaml = yaml.safe_load((output / "data.yaml").read_text(encoding="utf-8"))
    assert output_yaml["path"] == "."
    assert output_yaml["train"] == "images/train"
    assert output_yaml["val"] == "images/val"
    assert output_yaml["test"] == "images/test"
    assert output_yaml["nc"] == 8
    assert output_yaml["names"] == class_names
    for source_split, output_split in (("train", "train"), ("valid", "val"), ("test", "test")):
        source_image = source / source_split / "images" / f"{source_split}_sample.png"
        prepared_image = output / "images" / output_split / source_image.name
        assert prepared_image.read_bytes() == source_image.read_bytes()

    audit = DatasetCleaner(num_classes=8).audit_and_clean(output)
    assert audit.valid is True
    assert audit.empty_label_files == [str(output / "labels" / "val" / "valid_sample.txt")]
    assert audit.splits["train"]["annotation_count"] == 2
    assert audit.splits["val"]["valid_pairs"] == 1


def test_dataset_cleaner_detects_all_integrity_failures_and_quarantines(tmp_path: Path) -> None:
    ds = tmp_path / "bad_ds"
    _build_split_tree(ds)

    # Valid train and val pairs
    (ds / "images" / "train" / "ok_train.png").write_bytes(_make_png(rgb=(1, 2, 3)))
    (ds / "labels" / "train" / "ok_train.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    (ds / "images" / "val" / "ok_val.png").write_bytes(_make_png(rgb=(4, 5, 6)))
    (ds / "labels" / "val" / "ok_val.txt").write_text("1 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    # 1. Missing image (orphan label)
    (ds / "labels" / "train" / "missing_img.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    # 2. Missing label (orphan image)
    (ds / "images" / "train" / "missing_lbl.png").write_bytes(_make_png(rgb=(7, 8, 9)))
    # 3. Corrupted image
    (ds / "images" / "train" / "corrupt.png").write_bytes(b"not-a-valid-png")
    (ds / "labels" / "train" / "corrupt.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")
    # 4. Invalid class ID and invalid bounding box
    (ds / "images" / "train" / "bad_lbl.png").write_bytes(_make_png(rgb=(10, 11, 12)))
    (ds / "labels" / "train" / "bad_lbl.txt").write_text(
        "10 0.5 0.5 0.2 0.2\n0 0.95 0.5 0.3 0.2\n0 0.5 0.5\n",
        encoding="utf-8",
    )
    # 5. Cross-split duplicate image (split leakage)
    (ds / "images" / "test" / "leak.png").write_bytes(_make_png(rgb=(1, 2, 3)))
    (ds / "labels" / "test" / "leak.txt").write_text("0 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    audit = DatasetCleaner().audit_and_clean(ds, quarantine_invalid=True)
    assert audit.valid is False
    assert len(audit.missing_images) == 1
    assert len(audit.missing_labels) == 1
    assert len(audit.corrupted_images) == 1
    assert len(audit.invalid_labels) == 1
    assert len(audit.duplicate_images) == 1
    assert len(audit.split_leakage) == 1
    assert len(audit.quarantined_files) > 0

    # After quarantine, remaining dataset is clean and valid
    post_audit = DatasetCleaner().audit_and_clean(ds, quarantine_invalid=False)
    assert post_audit.valid is True


def test_training_accepts_yaml_defined_eight_and_ten_class_datasets(tmp_path: Path) -> None:
    smd_classes = [
        "Capacitor",
        "Cylindrical_Cap",
        "IC",
        "L_or_FB",
        "Passive_Array",
        "Res_Array",
        "Resistor",
        "Transistor",
    ]
    for dataset_name, class_names in (
        ("smd", smd_classes),
        ("application", list(COMPONENT_CLASSES)),
    ):
        dataset_root = tmp_path / dataset_name
        _build_split_tree(dataset_root)
        for split_index, split in enumerate(("train", "val", "test")):
            (dataset_root / "images" / split / f"{split}.png").write_bytes(
                _make_png(rgb=(20 + split_index, 80, 40))
            )
            (dataset_root / "labels" / split / f"{split}.txt").write_text(
                f"{len(class_names) - 1} 0.5 0.5 0.2 0.2\n",
                encoding="utf-8",
            )
        dataset_yaml = dataset_root / "data.yaml"
        dataset_yaml.write_text(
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

        parsed = ComponentYOLOTrainer.validate_dataset_yaml(dataset_yaml)
        assert ComponentYOLOTrainer.dataset_class_names(parsed) == class_names
        if dataset_name == "smd":
            config = TrainingConfig(
                dataset_yaml=dataset_yaml,
                output_weights_path=Path("weights/pcb_yolo_best.pt"),
            )
            with pytest.raises(ValueError, match="experiment checkpoint path"):
                ComponentYOLOTrainer().train(config)


def test_training_rejects_dataset_yaml_class_count_mismatch(tmp_path: Path) -> None:
    dataset_yaml = tmp_path / "data.yaml"
    dataset_yaml.write_text(
        "path: .\ntrain: images/train\nval: images/val\nnc: 2\nnames:\n  0: only class\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="must match the number of class names"):
        ComponentYOLOTrainer.validate_dataset_yaml(dataset_yaml)


def test_training_rejects_class_ids_outside_dataset_yaml_schema(tmp_path: Path) -> None:
    dataset_root = tmp_path / "invalid_class_id"
    _build_split_tree(dataset_root)
    class_names = [
        "Capacitor",
        "Cylindrical_Cap",
        "IC",
        "L_or_FB",
        "Passive_Array",
        "Res_Array",
        "Resistor",
        "Transistor",
    ]
    for split_index, split in enumerate(("train", "val", "test")):
        (dataset_root / "images" / split / f"{split}.png").write_bytes(
            _make_png(rgb=(30 + split_index, 80, 40))
        )
        (dataset_root / "labels" / split / f"{split}.txt").write_text(
            "8 0.5 0.5 0.2 0.2\n",
            encoding="utf-8",
        )
    dataset_yaml = dataset_root / "data.yaml"
    dataset_yaml.write_text(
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

    with pytest.raises(ValueError, match="failed integrity validation"):
        ComponentYOLOTrainer.validate_dataset_yaml(dataset_yaml)


def test_validator_uses_dataset_yaml_class_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dataset_root = tmp_path / "smd"
    _build_split_tree(dataset_root)
    class_names = [
        "Capacitor",
        "Cylindrical_Cap",
        "IC",
        "L_or_FB",
        "Passive_Array",
        "Res_Array",
        "Resistor",
        "Transistor",
    ]
    for split_index, split in enumerate(("train", "val", "test")):
        (dataset_root / "images" / split / f"{split}.png").write_bytes(
            _make_png(rgb=(50 + split_index, 80, 40))
        )
        (dataset_root / "labels" / split / f"{split}.txt").write_text(
            "7 0.5 0.5 0.2 0.2\n",
            encoding="utf-8",
        )
    dataset_yaml = dataset_root / "data.yaml"
    dataset_yaml.write_text(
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
    weights = tmp_path / "candidate.pt"
    weights.write_bytes(b"test checkpoint placeholder")

    class FakeYOLO:
        names = {index: name for index, name in enumerate(class_names)}

        def __init__(self, weights_path: str) -> None:
            assert weights_path == str(weights)

        def val(self, **kwargs: object) -> SimpleNamespace:
            assert kwargs["data"] == str(dataset_yaml)
            assert kwargs["split"] == "test"
            return SimpleNamespace(
                box=SimpleNamespace(ap50=[0.25] * len(class_names)),
                results_dict={
                    "metrics/precision(B)": 0.5,
                    "metrics/recall(B)": 0.4,
                    "metrics/mAP50(B)": 0.3,
                    "metrics/mAP50-95(B)": 0.2,
                },
            )

    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=FakeYOLO))
    result = ComponentYOLOValidator().validate(
        weights_path=weights,
        dataset_yaml=dataset_yaml,
        split="test",
    )

    assert set(result["per_class_ap50"]) == set(class_names)
    assert result["per_class_ap50"]["Transistor"] == 0.25
    assert result["map50"] == 0.3


def test_dataset_preparer_rejects_invalid_split_ratios(tmp_path: Path) -> None:
    raw_images = tmp_path / "images"
    raw_labels = tmp_path / "labels"
    raw_images.mkdir()
    raw_labels.mkdir()
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        DatasetPreparer().prepare_from_raw(
            raw_images_dir=raw_images,
            raw_labels_dir=raw_labels,
            output_dataset_dir=tmp_path / "prepared",
            train_ratio=1.2,
            val_ratio=-0.2,
            test_ratio=0.0,
        )
