import io
from pathlib import Path
import struct
import sys
import zlib

from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from tests.mongo_test_utils import insert_test_admin, mongo_test_context  # noqa: E402
from app.services.pdf_report_service import generate_analysis_report_pdf  # noqa: E402


@pytest.fixture()
def history_api(tmp_path):
    with mongo_test_context(tmp_path, "history") as context:
        yield context


def _png_bytes(width: int = 24, height: int = 24) -> bytes:
    raw_rows = b"".join(b"\x00" + b"\x18\x70\x40" * width for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        checksum = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", checksum)

    header = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw_rows))
        + chunk(b"IEND", b"")
    )


def _register_customer(client: TestClient, email: str, name: str) -> dict:
    response = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": name,
            "email": email,
            "mobile_number": "+1 555 222 3344",
            "password": "HistoryPass123",
            "confirm_password": "HistoryPass123",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_pdf_report_renders_analysis_sections_and_uploaded_image(tmp_path):
    image_path = tmp_path / "report-image.png"
    image_path.write_bytes(_png_bytes())
    report = {
        "analysis": {
            "analysis_id": "0123456789abcdef01234567",
            "device_name": "Test Board",
            "board_type": "Motherboards",
            "image_filename": "board.png",
            "status": "ANALYZED",
            "model_mode": "weights",
            "created_at": "2026-12-15T00:00:00+00:00",
        },
        "customer": {
            "full_name": "Authorized Customer",
            "email": "customer@example.org",
            "mobile_number": "+1 555 111 2233",
        },
        "image_path": str(image_path),
        "components": [
            {
                "name": "Recovery CPU",
                "category": "CPU",
                "condition": "INTACT",
                "confidence": 0.94,
                "condition_assessment": {"electrical_status": "PASSED"},
                "reusability": {
                    "disposition": "DIRECT_REUSE",
                    "score": 91.0,
                    "estimated_value_usd": 12.5,
                    "rationale": "Visual condition is intact.",
                },
                "price_reference": {
                    "price_source": "Reference catalog",
                    "reference_date": "2026-01",
                    "is_demonstration_data": True,
                },
            }
        ],
        "reusability_summary": {"estimated_recovery_value_usd": 12.5},
        "recommendations": [],
        "valuations": [],
        "collection_requests": [],
        "delivery_requests": [],
    }

    content = generate_analysis_report_pdf(report)
    assert content.startswith(b"%PDF-")
    assert len(content) > 2_000


def test_analysis_history_report_and_customer_admin_access(history_api):
    client, mongo_db = history_api
    customer = _register_customer(client, "history-owner@example.org", "History Owner")
    other_customer = _register_customer(client, "history-other@example.org", "Other Customer")
    owner_headers = {"Authorization": f"Bearer {customer['access_token']}"}
    other_headers = {"Authorization": f"Bearer {other_customer['access_token']}"}

    upload = client.post(
        "/api/v1/scans/upload",
        headers=owner_headers,
        data={"board_name": "Recovery Test Board", "board_type": "Motherboards"},
        files={"file": ("recovery-test.png", io.BytesIO(_png_bytes()), "image/png")},
    )
    assert upload.status_code == 201
    analysis_id = upload.json()["analysis_id"]

    history = client.get(
        "/api/analysis-history",
        headers=owner_headers,
        params={"search": "Recovery Test", "sort_by": "device_name", "sort_order": "asc"},
    )
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["analysis_id"] == analysis_id
    assert history.json()["items"][0]["device_name"] == "Recovery Test Board"
    assert history.json()["items"][0]["component_count"] == 0

    report = client.get(f"/api/analysis-history/{analysis_id}/report.pdf", headers=owner_headers)
    assert report.status_code == 200
    assert report.headers["content-type"] == "application/pdf"
    assert report.content.startswith(b"%PDF-")

    assert client.get("/api/analysis-history", headers=other_headers).json()["total"] == 0
    assert client.get(
        f"/api/analysis-history/{analysis_id}/report.pdf",
        headers=other_headers,
    ).status_code == 404
    assert client.get(
        f"/api/analysis-history/{analysis_id}/image",
        headers=other_headers,
    ).status_code == 404

    insert_test_admin(mongo_db, "history-admin@example.org", "AdminPass123")
    admin_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "history-admin@example.org",
            "password": "AdminPass123",
            "expected_role": "administrator",
        },
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    admin_history = client.get("/api/analysis-history", headers=admin_headers)
    assert admin_history.status_code == 200
    assert admin_history.json()["total"] == 1
    assert client.get(
        f"/api/analysis-history/{analysis_id}/report.pdf",
        headers=admin_headers,
    ).status_code == 200
