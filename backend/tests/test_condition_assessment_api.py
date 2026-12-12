import io
import json
from pathlib import Path
import struct
import sys
import zlib
from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from tests.mongo_test_utils import mongo_test_context  # noqa: E402


def _make_png(width: int = 48, height: int = 48) -> bytes:
    raw_rows = b"".join(b"\x00" + b"\x10\xb9\x81" * width for _ in range(height))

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


@pytest.fixture()
def assessment_api(tmp_path):
    with mongo_test_context(tmp_path, "assessment") as (client, _mongo_db):
        yield client


def _register_user(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Assessment User",
            "email": email,
            "mobile_number": "+1 555 747 8585",
            "password": "AssessPass123",
            "confirm_password": "AssessPass123",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_metadata_and_visual_vs_functional_assessment_rules(assessment_api):
    client = assessment_api
    headers_a = _register_user(client, "assessor_a@circuitrevive.org")
    headers_b = _register_user(client, "assessor_b@circuitrevive.org")

    meta = client.get("/api/v1/assessments/metadata")
    assert meta.status_code == 200
    meta_body = meta.json()
    assert meta_body["is_trained_model"] is False
    assert meta_body["model_status"] == "prototype_pending_training"
    assert meta_body["reusability_categories"] == [
        "Potentially Reusable",
        "Requires Inspection",
        "Potentially Repairable",
        "Suitable for Material Recovery",
    ]

    res_photo_only = client.post(
        "/api/v1/assessments/predict",
        headers=headers_a,
        data={
            "component_name": "Samsung 8GB DDR4 RAM",
            "component_category": "RAM",
            "visible_damage_indicators": "[]",
            "physical_inspection": json.dumps({"pin_condition": "INTACT", "casing_condition": "INTACT"}),
            "functional_test_info": json.dumps({"test_performed": False}),
        },
        files={"image": ("ram.png", io.BytesIO(_make_png()), "image/png")},
    )
    assert res_photo_only.status_code == 201
    photo_data = res_photo_only.json()
    assert photo_data["reusability_category"] == "Potentially Reusable"
    assert photo_data["visual_condition"] == "Visually Intact"
    assert photo_data["electrical_status"] == "NOT_VERIFIED_PHOTO_ONLY"
    assert photo_data["is_trained_model"] is False
    assert photo_data["extracted_image_features"]["opencv_available"] is True
    assert "cannot establish whether an electronic component is electrically functional" in photo_data["explanation"]

    assess_id = photo_data["id"]
    assert client.get(f"/api/v1/assessments/{assess_id}/image", headers=headers_a).status_code == 200
    assert client.get(f"/api/v1/assessments/{assess_id}/image", headers=headers_b).status_code == 404

    res_failed_elec = client.post(
        "/api/v1/assessments/predict",
        headers=headers_a,
        data={
            "component_name": "Intel Core i5 CPU",
            "component_category": "CPU",
            "visible_damage_indicators": "[]",
            "physical_inspection": json.dumps({"pin_condition": "INTACT"}),
            "functional_test_info": json.dumps({
                "test_performed": True,
                "test_status": "FAILED",
                "measured_notes": "Shorted VCC core rail",
            }),
        },
    )
    assert res_failed_elec.status_code == 201
    failed_data = res_failed_elec.json()
    assert failed_data["visual_condition"] == "Visually Intact"
    assert failed_data["electrical_status"] == "TEST_FAILED"
    assert failed_data["reusability_category"] == "Suitable for Material Recovery"

    res_repairable = client.post(
        "/api/v1/assessments/predict",
        headers=headers_a,
        data={
            "component_name": "Molex Power Connector",
            "component_category": "Connector",
            "visible_damage_indicators": json.dumps(["corrosion_oxidation", "bent_missing_pins"]),
            "physical_inspection": json.dumps({"pin_condition": "BENT"}),
            "functional_test_info": json.dumps({"test_performed": False}),
        },
    )
    assert res_repairable.status_code == 201
    assert res_repairable.json()["reusability_category"] == "Potentially Repairable"

    res_inspect = client.post(
        "/api/v1/assessments/predict",
        headers=headers_a,
        data={
            "component_name": "Nichicon Electrolytic Cap",
            "component_category": "Capacitor",
            "visible_damage_indicators": "[]",
            "physical_inspection": json.dumps({"casing_condition": "INTACT"}),
            "functional_test_info": json.dumps({"test_performed": True, "test_status": "MARGINAL"}),
        },
    )
    assert res_inspect.status_code == 201
    assert res_inspect.json()["reusability_category"] == "Requires Inspection"

    hist_a = client.get("/api/v1/assessments/history", headers=headers_a).json()
    assert hist_a["total_assessments"] == 4
    assert len(hist_a["distribution"]) == 4

    hist_b = client.get("/api/v1/assessments/history", headers=headers_b).json()
    assert hist_b["total_assessments"] == 0

    assert client.delete(f"/api/v1/assessments/{assess_id}", headers=headers_a).status_code == 200
    assert client.get(f"/api/v1/assessments/{assess_id}", headers=headers_a).status_code == 404
