import io
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import zlib
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
AI_ROOT = REPO_ROOT / "ai_engine"
for p in (BACKEND_ROOT, AI_ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from ai_engine.config import AIConfig, COMPONENT_CLASSES  # noqa: E402
from ai_engine.preprocessing import PCBImagePreprocessor  # noqa: E402
from ai_engine.schemas import BoundingBox, DetectedComponent  # noqa: E402
from ai_engine.vision import ComponentAnnotator  # noqa: E402
from ai_engine.vision.yolo_detector import YOLOComponentDetector  # noqa: E402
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


def test_image_preprocessing_and_component_annotation(tmp_path):
    assert len(COMPONENT_CLASSES) == 10
    image_path = tmp_path / "pcb.png"
    image_path.write_bytes(_make_png(120, 90))

    prep_out = PCBImagePreprocessor().load_and_enhance(str(image_path))
    assert prep_out.width == 120 and prep_out.height == 90
    assert prep_out.image_array is not None

    annotated_path = tmp_path / "annotated.png"
    detection = DetectedComponent(
        class_id=0,
        label="RAM #1",
        category="RAM",
        confidence=0.93,
        bbox=BoundingBox.from_xyxy(12, 15, 80, 65, 120, 90),
    )
    saved = ComponentAnnotator.annotate_and_save(image_path, annotated_path, [detection])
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


def test_missing_yolo_weights_report_unavailable_and_normalize_classes(monkeypatch, tmp_path):
    ai_svc = get_ai_service()
    monkeypatch.setattr(ai_svc._config, "yolo_model_path", str(tmp_path / "missing_weights.pt"))
    status_info = ai_svc.get_status()
    assert status_info["ai_available"] is False
    assert status_info["mode"] == "model_unavailable"
    cat, label_prefix = ai_svc._pipeline.detector._normalize_class("capacitor", "Circuit board")
    assert cat == "Capacitor" and label_prefix == "Capacitor"
    cat_ic, label_ic = ai_svc._pipeline.detector._normalize_class("ic", "Circuit board")
    assert cat_ic in COMPONENT_CLASSES and label_ic == "IC Chip"


def _fake_detector(class_names: list[str], class_id: int) -> YOLOComponentDetector:
    detector = YOLOComponentDetector(AIConfig())
    box = SimpleNamespace(
        cls=[class_id],
        conf=[0.91],
        xyxy=[SimpleNamespace(tolist=lambda: [10.0, 12.0, 40.0, 45.0])],
    )
    detector._model = SimpleNamespace(
        names=dict(enumerate(class_names)),
        predict=lambda **_kwargs: [SimpleNamespace(boxes=[box])],
    )
    detector.check_availability = lambda: (True, None)
    return detector


def test_eight_class_detector_preserves_native_classes_and_only_exact_canonical_matches():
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
    detector = _fake_detector(class_names, class_id=2)

    info = detector.get_model_info()
    detection = detector.detect(None, width=100, height=100)[0]

    assert info["supported_classes"] == class_names
    assert detection.model_class == "IC"
    assert detection.model_class_id == 2
    assert detection.category == "IC"
    assert detection.canonical_category is None
    assert detection.canonical_class_id is None

    capacitor = _fake_detector(class_names, class_id=0).detect(None, 100, 100)[0]
    assert capacitor.class_id == 0
    assert capacitor.model_class_id == 0
    assert capacitor.category == "Capacitor"
    assert capacitor.canonical_category == "Capacitor"
    assert capacitor.canonical_class_id == COMPONENT_CLASSES.index("Capacitor")


def test_ten_class_detector_keeps_legacy_class_normalization():
    class_names = [
        "RAM",
        "CPU",
        "IC",
        "Capacitor",
        "Resistor",
        "Circuit board",
        "Power supply component",
        "Storage device",
        "Connector",
        "Electronic cable",
    ]
    detection = _fake_detector(class_names, class_id=2).detect(None, 100, 100)[0]

    assert detection.category == "Circuit board"
    assert detection.label.startswith("IC Chip #")
    assert detection.class_id == COMPONENT_CLASSES.index("Circuit board")
    assert detection.model_class == "IC"
