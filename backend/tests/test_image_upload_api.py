import io
from pathlib import Path
import struct
import sys
import zlib
from bson import ObjectId
from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings  # noqa: E402
from app.services.ai_service import get_ai_service  # noqa: E402
from tests.mongo_test_utils import mongo_test_context  # noqa: E402


def _make_minimal_png(width: int = 40, height: int = 30) -> bytes:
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


def _make_minimal_jpeg_header() -> bytes:
    return b"\xff\xd8\xff\xc0\x00\x0b\x08\x00\x30\x00\x40\x03\x01\x11\x00\xff\xd9"


def _make_minimal_webp_header() -> bytes:
    riff_size = struct.pack("<I", 22)
    vp8x_payload = b"\x00\x00\x00\x00" + (99).to_bytes(3, "little") + (79).to_bytes(3, "little")
    return b"RIFF" + riff_size + b"WEBP" + b"VP8X" + struct.pack("<I", len(vp8x_payload)) + vp8x_payload


@pytest.fixture()
def upload_api(tmp_path):
    with mongo_test_context(tmp_path, "uploads") as ctx:
        yield ctx


def _auth_headers(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Uploader User",
            "email": email,
            "mobile_number": "+1 555 888 9999",
            "password": "UploadPass123",
            "confirm_password": "UploadPass123",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_supported_categories_and_upload_validation(upload_api):
    client, _ = upload_api
    headers = _auth_headers(client, "validator@circuitrevive.org")

    cats_res = client.get("/api/v1/scans/categories")
    assert cats_res.status_code == 200
    assert cats_res.json() == [
        "Desktop computers",
        "Laptops",
        "Motherboards",
        "RAM",
        "Processors",
        "Circuit boards",
        "Mobile phones",
        "Chargers",
        "Power supplies",
        "Other electronic waste",
    ]

    bad_ext = client.post(
        "/api/v1/scans/upload",
        headers=headers,
        data={"board_type": "Motherboards"},
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert bad_ext.status_code == 400

    empty_res = client.post(
        "/api/v1/scans/upload",
        headers=headers,
        data={"board_type": "Motherboards"},
        files={"file": ("empty.png", io.BytesIO(b""), "image/png")},
    )
    assert empty_res.status_code == 400

    spoof_res = client.post(
        "/api/v1/scans/upload",
        headers=headers,
        data={"board_type": "Motherboards"},
        files={"file": ("fake.png", io.BytesIO(b"NOT_A_REAL_PNG"), "image/png")},
    )
    assert spoof_res.status_code == 400

    settings.MAX_UPLOAD_SIZE_MB = 1
    oversized = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (1024 * 1024 + 50))
    big_res = client.post(
        "/api/v1/scans/upload",
        headers=headers,
        data={"board_type": "Motherboards"},
        files={"file": ("huge.png", io.BytesIO(oversized), "image/png")},
    )
    assert big_res.status_code == 413


def test_secure_storage_batch_upload_and_honest_unavailable_ai(upload_api, monkeypatch, tmp_path):
    client, mongo_db = upload_api
    headers_owner = _auth_headers(client, "owner@circuitrevive.org")
    headers_other = _auth_headers(client, "other@circuitrevive.org")

    live_ai_status = client.get("/api/v1/scans/ai-status")
    assert live_ai_status.status_code == 200
    assert live_ai_status.json()["ai_available"] is get_ai_service().get_status()["ai_available"]

    monkeypatch.setattr(get_ai_service()._config, "yolo_model_path", str(tmp_path / "missing_weights.pt"))
    ai_status = client.get("/api/v1/scans/ai-status")
    assert ai_status.status_code == 200
    assert ai_status.json()["ai_available"] is False

    png_res = client.post(
        "/api/v1/scans/upload",
        headers=headers_owner,
        data={"board_name": "Server PSU Board", "board_type": "Power supplies"},
        files={"file": ("psu.png", io.BytesIO(_make_minimal_png(40, 30)), "image/png")},
    )
    assert png_res.status_code == 201
    png_data = png_res.json()
    assert png_data["board_type"] == "Power supplies"
    assert png_data["mime_type"] == "image/png"
    assert png_data["image_width"] == 40
    assert png_data["image_height"] == 30
    assert png_data["status"] == "UPLOADED"
    assert len(png_data["sha256_checksum"]) == 64

    scan_id = png_data["id"]

    batch_res = client.post(
        "/api/v1/scans/upload-batch",
        headers=headers_owner,
        data={"board_type": "RAM"},
        files=[
            ("files", ("ram1.jpg", io.BytesIO(_make_minimal_jpeg_header()), "image/jpeg")),
            ("files", ("ram2.webp", io.BytesIO(_make_minimal_webp_header()), "image/webp")),
        ],
    )
    assert batch_res.status_code == 201
    batch_items = batch_res.json()
    assert len(batch_items) == 2
    assert batch_items[0]["mime_type"] == "image/jpeg"
    assert batch_items[1]["mime_type"] == "image/webp"

    img_owner = client.get(f"/api/v1/scans/{scan_id}/image", headers=headers_owner)
    assert img_owner.status_code == 200
    assert img_owner.headers["content-type"] == "image/png"
    assert client.get(f"/api/v1/scans/{scan_id}/image", headers=headers_other).status_code == 404

    analyze_res = client.post(f"/api/v1/scans/{scan_id}/analyze", headers=headers_owner)
    assert analyze_res.status_code == 200
    analyze_body = analyze_res.json()
    assert analyze_body["ai_available"] is False
    assert analyze_body["status"] == "MODEL_UNAVAILABLE"
    assert analyze_body["detected_count"] == 0
    assert analyze_body["components"] == []

    stored_scan = mongo_db["uploaded_images"].find_one({"_id": ObjectId(scan_id)})
    assert stored_scan is not None
    assert stored_scan["status"] == "MODEL_UNAVAILABLE"
    comps = list(mongo_db["detected_components"].find({"image_id": stored_scan["_id"]}))
    assert comps == []
    stored_path = Path(stored_scan["image_path"])
    assert stored_path.exists()

    del_res = client.delete(f"/api/v1/scans/{scan_id}", headers=headers_owner)
    assert del_res.status_code == 200
    assert not stored_path.exists()
    assert client.get(f"/api/v1/scans/{scan_id}", headers=headers_owner).status_code == 404
