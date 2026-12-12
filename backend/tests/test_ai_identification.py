import io
from pathlib import Path
import struct
import sys
import zlib
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
AI_ROOT = REPO_ROOT / "ai_engine"
for p in (BACKEND_ROOT, AI_ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from ai_engine.config import COMPONENT_CLASSES  # noqa: E402
from ai_engine.datasets import ComponentAugmentor, DatasetCleaner, DatasetPreparer  # noqa: E402
from ai_engine.preprocessing import PCBImagePreprocessor  # noqa: E402
from ai_engine.schemas import BoundingBox, DetectedComponent  # noqa: E402
from ai_engine.vision import ComponentAnnotator  # noqa: E402
from app.services.ai_service import get_ai_service  # noqa: E402
from tests.mongo_test_utils import mongo_test_context  # noqa: E402


def _make_png(width: int = 120, height: int = 90) -> bytes:
    raw_rows = b"".join(b"\x00" + b"\x14\x53\x2d" * width for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw_rows))
        + chunk(b"IEND", b"")
    )


def test_dataset_preparation_cleaning_augmentation_and_annotator(tmp_path):
    assert len(COMPONENT_CLASSES) == 10
    assert COMPONENT_CLASSES == (
        "RAM",
        "CPU",
        "Motherboard",
        "Capacitor",
        "Resistor",
        "Circuit board",
        "Power supply component",
        "Storage device",
        "Connector",
        "Electronic cable",
    )

    raw_img = tmp_path / "raw_images"
    raw_lbl = tmp_path / "raw_labels"
    raw_img.mkdir()
    raw_lbl.mkdir()

    png_bytes = _make_png(120, 90)
    for i in range(4):
        img_file = raw_img / f"pcb_{i}.png"
        try:
            import cv2  # noqa: PLC0415
            import numpy as np  # noqa: PLC0415

            arr = np.full((90, 120, 3), 30 + i * 20, dtype=np.uint8)
            cv2.imwrite(str(img_file), arr)
        except ImportError:
            img_file.write_bytes(png_bytes)

        (raw_lbl / f"pcb_{i}.txt").write_text(f"{i % 10} 0.5 0.5 0.3 0.25\n", encoding="utf-8")

    bad_img = raw_img / "bad.png"
    bad_img.write_bytes(png_bytes)
    (raw_lbl / "bad.txt").write_text("99 0.5 0.5 0.2 0.2\n", encoding="utf-8")

    out_ds = tmp_path / "prepared_ds"
    preparer = DatasetPreparer(train_ratio=0.6, val_ratio=0.2, test_ratio=0.2, seed=42)
    prep = preparer.prepare_from_raw(raw_img, raw_lbl, out_ds)
    assert prep.yaml_path.exists()
    assert (prep.train_count + prep.val_count + prep.test_count) == 5

    cleaner = DatasetCleaner()
    audit = cleaner.audit_and_clean(out_ds, quarantine_invalid=True)
    assert len(audit.invalid_annotations) == 1
    assert audit.quarantined_files >= 1

    sample_img = next((out_ds / "images" / "train").glob("*.png"))
    prep_out = PCBImagePreprocessor().load_and_enhance(str(sample_img))
    assert prep_out.width == 120 and prep_out.height == 90

    if prep_out.image_array is not None:
        flipped_img, flipped_boxes = ComponentAugmentor.horizontal_flip(
            prep_out.image_array, [(0, 0.25, 0.5, 0.2, 0.2)]
        )
        assert flipped_img.shape == prep_out.image_array.shape
        assert flipped_boxes[0][1] == pytest.approx(0.75)

        annotated_path = tmp_path / "annotated.png"
        det = DetectedComponent(
            class_id=0,
            label="RAM #1",
            category="RAM",
            confidence=0.93,
            bbox=BoundingBox.from_xyxy(12, 15, 80, 65, 120, 90),
        )
        saved = ComponentAnnotator.annotate_and_save(sample_img, annotated_path, [det])
        assert saved.exists()
        assert saved.stat().st_size > 0


@pytest.fixture()
def identification_api(tmp_path):
    with mongo_test_context(tmp_path, "identify") as (client, _mongo_db):
        yield client


def test_annotated_image_endpoint_and_unavailable_model_gate(identification_api, monkeypatch, tmp_path):
    client = identification_api
    reg = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Vision Tester",
            "email": "vision@circuitrevive.org",
            "mobile_number": "+1 555 212 3434",
            "password": "VisionPass123",
            "confirm_password": "VisionPass123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    upload_res = client.post(
        "/api/v1/scans/upload",
        headers=headers,
        data={"board_name": "Desktop Motherboard", "board_type": "Motherboards"},
        files={"file": ("mobo.png", io.BytesIO(_make_png(120, 90)), "image/png")},
    )
    assert upload_res.status_code == 201
    scan_id = upload_res.json()["id"]

    with monkeypatch.context() as m:
        m.setattr(get_ai_service()._config, "yolo_model_path", str(tmp_path / "missing_weights.pt"))
        unavail = client.post(f"/api/v1/scans/{scan_id}/analyze", headers=headers)
        assert unavail.status_code == 200
        assert unavail.json()["ai_available"] is False
        assert unavail.json()["status"] == "MODEL_UNAVAILABLE"
        assert unavail.json()["total_component_count"] == 0
        assert unavail.json()["has_annotated_image"] is False
        assert client.get(f"/api/v1/scans/{scan_id}/annotated-image", headers=headers).status_code == 404

    def _mock_inference_with_annotation(image_path: str, board_type: str, annotated_output_path: str | None = None) -> dict:
        det = DetectedComponent(
            class_id=0,
            label="RAM #1",
            category="RAM",
            confidence=0.91,
            bbox=BoundingBox.from_xyxy(10, 10, 90, 50, 120, 90),
        )
        if annotated_output_path:
            ComponentAnnotator.annotate_and_save(image_path, annotated_output_path, [det])
        return {
            "ai_available": True,
            "model_mode": "weights",
            "image_width": 120,
            "image_height": 90,
            "total_component_count": 1,
            "component_names": ["RAM"],
            "bounding_boxes": [det.bbox.to_dict()],
            "confidence_scores": [0.91],
            "confidence_summary": {"count": 1, "mean_confidence": 0.91, "min_confidence": 0.91, "max_confidence": 0.91},
            "annotated_image_path": annotated_output_path,
            "components": [
                {
                    "label": "RAM #1",
                    "category": "RAM",
                    "confidence": 0.91,
                    "bbox": det.bbox.to_dict(),
                    "surface_condition": "INTACT",
                    "defect_probability": 0.05,
                    "reusability_score": 90.0,
                    "disposition": "DIRECT_REUSE",
                    "estimated_value_usd": 9.5,
                    "shap_values": [{"feature": "Pin Integrity", "impact": 0.25}],
                    "lime_explanation": [{"feature": "Pin Integrity >= 0.8", "impact": 0.28}],
                    "rationale": "Intact DDR module.",
                }
            ],
            "recovery_summary": {
                "strategy": "MAX_VALUE_PER_MINUTE",
                "total_estimated_value_usd": 9.5,
                "total_estimated_minutes": 0.8,
                "sequence": [{"priority": 1, "component": "RAM #1", "net_value_usd": 9.5}],
            },
        }

    monkeypatch.setattr(get_ai_service(), "analyze_pcb_image", _mock_inference_with_annotation)
    ok_res = client.post(f"/api/v1/scans/{scan_id}/analyze", headers=headers)
    assert ok_res.status_code == 200
    body = ok_res.json()
    assert body["ai_available"] is True
    assert body["total_component_count"] == 1
    assert body["component_names"] == ["RAM"]
    assert body["confidence_scores"] == [0.91]
    assert body["has_annotated_image"] is True

    ann_img_res = client.get(f"/api/v1/scans/{scan_id}/annotated-image", headers=headers)
    assert ann_img_res.status_code == 200
    assert ann_img_res.headers["content-type"] == "image/png"
    assert ann_img_res.content.startswith(b"\x89PNG")


def test_active_yolo_weights_status_and_class_normalization():
    ai_svc = get_ai_service()
    status_info = ai_svc.get_status()
    assert status_info["ai_available"] is True
    assert status_info["mode"] == "weights_ready"
    cat, label_prefix = ai_svc._pipeline.detector._normalize_class("capacitor", "Circuit board")
    assert cat == "Capacitor" and label_prefix == "Capacitor"
    cat_ic, label_ic = ai_svc._pipeline.detector._normalize_class("ic", "Circuit board")
    assert cat_ic in COMPONENT_CLASSES and label_ic == "IC Chip"
