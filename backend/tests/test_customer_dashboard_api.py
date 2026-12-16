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


def _make_minimal_png_bytes(width: int = 32, height: int = 32) -> bytes:
    """Create a valid minimal RGB PNG binary in memory without external libraries."""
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


@pytest.fixture()
def customer_api(tmp_path):
    with mongo_test_context(tmp_path, "customer") as ctx:
        yield ctx


def _register_customer(client: TestClient, email: str, name: str) -> dict:
    res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": name,
            "email": email,
            "mobile_number": "+1 555 222 3333",
            "password": "CustomerPass123",
            "confirm_password": "CustomerPass123",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_new_customer_empty_state_and_role_isolation(customer_api):
    client, mongo_db = customer_api
    cust = _register_customer(client, "newuser@circuitrevive.org", "New Customer")
    cust_headers = {"Authorization": f"Bearer {cust['access_token']}"}

    # New customer starts with zero fabricated stats
    dash = client.get("/api/v1/customer/dashboard", headers=cust_headers)
    assert dash.status_code == 200
    body = dash.json()
    assert body["summary"] == {
        "total_analyses": 0,
        "total_components_identified": 0,
        "reusable_components": 0,
        "pending_pickup_requests": 0,
        "completed_collections": 0,
        "estimated_recovery_value_usd": 0.0,
    }
    assert body["charts"]["monthly_analysis_activity"] == []
    assert body["charts"]["component_category_distribution"] == []
    assert body["charts"]["reusability_distribution"] == []
    assert body["charts"]["recovery_recommendation_distribution"] == []
    assert body["recent_analyses"] == []
    assert body["recent_collection_requests"] == []
    assert len(body["recent_notifications"]) == 1
    assert body["profile"]["email"] == "newuser@circuitrevive.org"

    # Non-customer roles cannot access customer-only routes
    agent_reg = client.post(
        "/api/v1/auth/register/agent",
        data={
            "full_name": "Agent One",
            "email": "agent1@circuitrevive.org",
            "mobile_number": "+1 555 444 5555",
            "password": "AgentPass123",
            "confirm_password": "AgentPass123",
            "address": "100 Main St",
            "service_area": "South Zone",
        },
        files={"identification_document": ("id.pdf", b"%PDF-1.4", "application/pdf")},
    )
    assert agent_reg.status_code == 201
    agent_headers = {"Authorization": f"Bearer {agent_reg.json()['access_token']}"}
    assert client.get("/api/v1/customer/dashboard", headers=agent_headers).status_code == 403
    assert client.get("/api/v1/customer/collections", headers=agent_headers).status_code == 403

    # Admin login also cannot enter customer-only endpoints
    insert_test_admin(mongo_db, "admin@circuitrevive.org", "AdminPass123")
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@circuitrevive.org", "password": "AdminPass123", "expected_role": "administrator"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    assert client.get("/api/v1/customer/dashboard", headers=admin_headers).status_code == 403


def test_customer_full_workflow_and_cross_customer_isolation(customer_api, monkeypatch):
    client, mongo_db = customer_api
    from app.services.ai_service import get_ai_service

    def _simulated_ai_output(
        image_path: str,
        board_type: str,
        annotated_output_path: str | None = None,
    ) -> dict:
        return {
            "ai_available": True,
            "model_mode": "weights",
            "image_width": 64,
            "image_height": 64,
            "total_component_count": 1,
            "component_names": ["IC / Microcontroller"],
            "bounding_boxes": [{"x1": 10.0, "y1": 10.0, "x2": 30.0, "y2": 30.0}],
            "confidence_scores": [0.95],
            "confidence_summary": {"count": 1, "mean_confidence": 0.95, "min_confidence": 0.95, "max_confidence": 0.95},
            "annotated_image_path": None,
            "components": [
                {
                    "label": "STM32F407 MCU",
                    "category": "IC / Microcontroller",
                    "confidence": 0.95,
                    "bbox": {"x1": 10.0, "y1": 10.0, "x2": 30.0, "y2": 30.0},
                    "surface_condition": "INTACT",
                    "defect_probability": 0.05,
                    "reusability_score": 92.0,
                    "disposition": "DIRECT_REUSE",
                    "estimated_value_usd": 8.5,
                    "shap_values": [{"feature": "Pin Integrity", "impact": 0.28}],
                    "lime_explanation": [{"feature": "Pin Integrity >= 0.8", "impact": 0.3}],
                    "rationale": "Intact MCU suitable for direct reuse.",
                }
            ],
            "recovery_summary": {
                "strategy": "MAX_VALUE_PER_MINUTE",
                "total_estimated_value_usd": 8.5,
                "total_estimated_minutes": 3.5,
                "sequence": [{"priority": 1, "component": "STM32F407 MCU", "net_value_usd": 8.5}],
            },
        }

    monkeypatch.setattr(get_ai_service(), "analyze_pcb_image", _simulated_ai_output)

    cust_a = _register_customer(client, "customera@circuitrevive.org", "Customer Alpha")
    cust_b = _register_customer(client, "customerb@circuitrevive.org", "Customer Beta")
    headers_a = {"Authorization": f"Bearer {cust_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {cust_b['access_token']}"}

    # Upload and analyze a real minimal PNG PCB image for Customer A
    png_bytes = _make_minimal_png_bytes(64, 64)
    upload_res = client.post(
        "/api/v1/scans/upload",
        headers=headers_a,
        data={"board_name": "ThinkPad X1 Mainboard", "board_type": "Motherboard / Logic PCB"},
        files={"file": ("board.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert upload_res.status_code == 201
    scan_id = upload_res.json()["id"]

    analyze_res = client.post(f"/api/v1/scans/{scan_id}/analyze", headers=headers_a)
    assert analyze_res.status_code == 200
    assert analyze_res.json()["detected_count"] > 0

    # Create pickup request linked to the analyzed scan
    pickup_res = client.post(
        "/api/v1/customer/collections",
        headers=headers_a,
        json={
            "device_name": "ThinkPad X1 Mainboard",
            "ewaste_category": "Printed Circuit Boards (PCBs)",
            "quantity": 2,
            "estimated_weight_kg": 1.8,
            "pickup_address": "221B Silicon Way, Apt 4",
            "preferred_pickup_date": "2026-12-15",
            "scan_id": scan_id,
        },
    )
    assert pickup_res.status_code == 201
    collection_id = pickup_res.json()["id"]

    # Customer A's dashboard reflects persisted MongoDB data
    dash_a = client.get("/api/v1/customer/dashboard", headers=headers_a).json()
    assert dash_a["summary"]["total_analyses"] == 1
    assert dash_a["summary"]["total_components_identified"] == analyze_res.json()["detected_count"]
    assert dash_a["summary"]["reusable_components"] == 0
    assert dash_a["summary"]["pending_pickup_requests"] == 1
    assert dash_a["summary"]["estimated_recovery_value_usd"] > 0
    assert len(dash_a["charts"]["monthly_analysis_activity"]) == 1
    assert len(dash_a["charts"]["component_category_distribution"]) >= 1
    assert dash_a["charts"]["reusability_distribution"] == []
    assert dash_a["charts"]["recovery_recommendation_distribution"] == []
    assert len(dash_a["recent_analyses"]) == 1
    assert dash_a["recent_analyses"][0]["device_name"] == "ThinkPad X1 Mainboard"
    assert dash_a["recent_analyses"][0]["reusability_status"] == (
        "Visual estimate only — electrical testing required"
    )
    history = client.get("/api/analysis-history", headers=headers_a).json()
    assert history["items"][0]["reusability_status"] == (
        "Visual estimate only — electrical testing required"
    )
    assert history["items"][0]["recommended_method"] == (
        "Visual estimate only — electrical testing required"
    )
    assert len(dash_a["recent_collection_requests"]) == 1
    assert len(dash_a["recent_notifications"]) >= 3

    # Mark first notification read
    note_id = dash_a["recent_notifications"][0]["id"]
    read_res = client.patch(f"/api/v1/customer/notifications/{note_id}/read", headers=headers_a)
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True

    # Customer B remains strictly isolated and cannot see or modify Customer A's records
    dash_b = client.get("/api/v1/customer/dashboard", headers=headers_b).json()
    assert dash_b["summary"]["total_analyses"] == 0
    assert dash_b["summary"]["pending_pickup_requests"] == 0
    assert client.get(f"/api/v1/customer/analyses/{scan_id}", headers=headers_b).status_code == 404
    assert client.patch(f"/api/v1/customer/collections/{collection_id}/cancel", headers=headers_b).status_code == 404

    # Customer A cancels own pickup request -> pending count becomes 0
    cancel_res = client.patch(f"/api/v1/customer/collections/{collection_id}/cancel", headers=headers_a)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"
    dash_a_after = client.get("/api/v1/customer/dashboard", headers=headers_a).json()
    assert dash_a_after["summary"]["pending_pickup_requests"] == 0

    # Recycler Directory lists only VERIFIED recyclers
    rec_reg = client.post(
        "/api/v1/auth/register/recycler",
        data={
            "organization_name": "GreenChip Recyclers",
            "contact_person": "Elena Vance",
            "email": "elena@greenchip.org",
            "mobile_number": "+1 555 666 7777",
            "password": "RecyclerPass123",
            "confirm_password": "RecyclerPass123",
            "address": "90 Recovery Blvd",
            "accepted_categories": '["Printed Circuit Boards (PCBs)"]',
        },
        files=[("business_documents", ("permit.pdf", b"%PDF-1.4", "application/pdf"))],
    )
    assert rec_reg.status_code == 201
    recycler_id = rec_reg.json()["user"]["id"]

    # Pending recycler must NOT appear in directory yet
    dir_before = client.get("/api/v1/customer/recyclers", headers=headers_a).json()
    assert dir_before == []

    # Admin verifies recycler -> now appears in directory
    insert_test_admin(mongo_db, "admin2@circuitrevive.org", "AdminPass123")
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin2@circuitrevive.org", "password": "AdminPass123", "expected_role": "administrator"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    client.patch(
        f"/api/v1/portal/admin/users/{recycler_id}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED"},
    )

    dir_after = client.get("/api/v1/customer/recyclers", headers=headers_a).json()
    assert len(dir_after) == 1
    assert dir_after[0]["organization_name"] == "GreenChip Recyclers"
