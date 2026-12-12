"""End-to-end integration test verifying all 10 CircuitRevive modules with real MongoDB & `/api/*` REST APIs."""

import io
from pathlib import Path
import struct
import sys
import zlib
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.ai_service import get_ai_service  # noqa: E402
from tests.mongo_test_utils import insert_test_admin, mongo_test_context  # noqa: E402


def _make_png(width: int = 80, height: int = 60) -> bytes:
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
def full_mongo_api(tmp_path):
    with mongo_test_context(tmp_path, "unified") as ctx:
        yield ctx


def test_complete_mongodb_integration_flow_all_10_modules(full_mongo_api, monkeypatch):
    client, mongo_db = full_mongo_api

    # 1. Verify MongoDB connectivity & initialized indexes
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    health_body = health_res.json()
    assert health_body["database_connected"] is True
    assert "mongodb_connected:" in health_body["database_detail"]
    assert mongo_db["price_references"].count_documents({}) == 10
    assert "uq_users_email" in mongo_db["users"].index_information()
    assert "uq_customer_profiles_user_id" in mongo_db["customer_profiles"].index_information()

    # 2. Protected routes reject unauthenticated access
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/dashboard/summary").status_code == 401
    assert client.get("/api/uploads").status_code == 401

    # 3. Customer Registration, Login & `/api/auth/me`
    reg_a = client.post(
        "/api/auth/register",
        json={
            "full_name": "Nadia Lin",
            "email": "nadia@circuitrevive.org",
            "mobile_number": "+1 555 901 2345",
            "password": "MongoUser123",
            "confirm_password": "MongoUser123",
        },
    )
    assert reg_a.status_code == 201
    assert client.post(
        "/api/auth/register",
        json={
            "full_name": "Duplicate User",
            "email": "nadia@circuitrevive.org",
            "mobile_number": "+1 555 901 2345",
            "password": "MongoUser123",
            "confirm_password": "MongoUser123",
        },
    ).status_code == 409

    login_a = client.post(
        "/api/auth/login",
        json={"email": "nadia@circuitrevive.org", "password": "MongoUser123"},
    )
    assert login_a.status_code == 200
    headers_a = {"Authorization": f"Bearer {login_a.json()['access_token']}"}

    me_res = client.get("/api/auth/me", headers=headers_a)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "nadia@circuitrevive.org"

    # Secondary customer for isolation checks
    reg_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Other Customer",
            "email": "other.cust@circuitrevive.org",
            "mobile_number": "+1 555 901 9999",
            "password": "MongoUser123",
            "confirm_password": "MongoUser123",
        },
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # 4. ObjectId validation returns 422 instead of 500
    assert client.get("/api/uploads/not-an-object-id", headers=headers_a).status_code == 422
    assert client.get("/api/analysis/invalid-id", headers=headers_a).status_code == 422

    # 5. Image Upload (`POST /api/uploads`, `GET /api/uploads`, `GET /api/uploads/{image_id}`)
    up_res = client.post(
        "/api/uploads",
        headers=headers_a,
        data={"board_name": "Dell Workstation Mainboard", "board_type": "Motherboards"},
        files={"file": ("workstation.png", io.BytesIO(_make_png()), "image/png")},
    )
    assert up_res.status_code == 201
    image_id = up_res.json()["id"]
    analysis_id = up_res.json()["analysis_id"]
    assert image_id and analysis_id

    list_up = client.get("/api/uploads?page=1&page_size=10", headers=headers_a)
    assert list_up.status_code == 200
    assert list_up.json()["total"] == 1
    assert client.get(f"/api/uploads/{image_id}", headers=headers_a).status_code == 200
    assert client.get(f"/api/uploads/{image_id}", headers=headers_b).status_code == 404

    # 6. Simulate trained YOLO detection & run `/api/analysis/{image_id}`
    def _mock_yolo_output(image_path: str, board_type: str, annotated_output_path: str | None = None) -> dict:
        return {
            "ai_available": True,
            "model_mode": "weights",
            "image_width": 80,
            "image_height": 60,
            "total_component_count": 1,
            "component_names": ["CPU"],
            "bounding_boxes": [{"x1": 12.0, "y1": 14.0, "x2": 52.0, "y2": 48.0}],
            "confidence_scores": [0.94],
            "confidence_summary": {"count": 1, "mean_confidence": 0.94, "min_confidence": 0.94, "max_confidence": 0.94},
            "annotated_image_path": None,
            "components": [
                {
                    "label": "Xeon Workstation CPU",
                    "category": "CPU",
                    "confidence": 0.94,
                    "bbox": {"x1": 12.0, "y1": 14.0, "x2": 52.0, "y2": 48.0},
                    "surface_condition": "INTACT",
                    "defect_probability": 0.04,
                    "reusability_score": 88.5,
                    "disposition": "DIRECT_REUSE",
                    "estimated_value_usd": 38.0,
                    "shap_values": [{"feature": "Pin Integrity Index", "impact": 0.29}],
                    "lime_explanation": [{"feature": "Pin Integrity >= 0.80", "impact": 0.31}],
                    "rationale": "Clean CPU socket contacts and high recovery value.",
                }
            ],
            "recovery_summary": {
                "strategy": "MAX_VALUE_PER_MINUTE",
                "total_estimated_value_usd": 38.0,
                "total_estimated_minutes": 2.4,
                "sequence": [{"priority": 1, "component": "Xeon Workstation CPU", "net_value_usd": 38.0}],
            },
        }

    monkeypatch.setattr(get_ai_service(), "analyze_pcb_image", _mock_yolo_output)

    ana_post = client.post(f"/api/analysis/{image_id}", headers=headers_a)
    assert ana_post.status_code == 200
    assert ana_post.json()["detected_count"] == 1

    ana_get = client.get(f"/api/analysis/{analysis_id}", headers=headers_a)
    assert ana_get.status_code == 200
    assert len(ana_get.json()["components"]) == 1

    comps_res = client.get(f"/api/components/{analysis_id}", headers=headers_a)
    assert comps_res.status_code == 200
    comps_list = comps_res.json()
    assert len(comps_list) == 1
    component_id = comps_list[0]["id"]
    assert client.get(f"/api/components/{analysis_id}", headers=headers_b).json() == []

    # 7. Condition Assessment (`POST /api/assessment/{component_id}`, `GET /api/assessment/{component_id}`)
    cond_post = client.post(
        f"/api/assessment/{component_id}",
        headers=headers_a,
        json={
            "visible_damage_indicators": [],
            "physical_inspection": {"pin_condition": "INTACT", "casing_condition": "INTACT"},
            "functional_test_info": {"test_performed": True, "test_status": "PASSED"},
        },
    )
    assert cond_post.status_code == 201
    assert cond_post.json()["reusability_category"] == "Potentially Reusable"
    cond_get = client.get(f"/api/assessment/{component_id}", headers=headers_a)
    assert cond_get.status_code == 200
    assert client.get(f"/api/assessment/{component_id}", headers=headers_b).status_code == 404

    # 8. Reusability Prediction (`POST /api/reusability/{component_id}`, `GET /api/reusability/{component_id}`)
    reus_post = client.post(
        f"/api/reusability/{component_id}",
        headers=headers_a,
        json={"pin_integrity": 0.94, "package_intactness": 0.92, "functional_test_passed": True},
    )
    assert reus_post.status_code == 201
    assert reus_post.json()["reusability_score"] > 70
    assert len(reus_post.json()["shap_values"]) >= 1
    assert client.get(f"/api/reusability/{component_id}", headers=headers_a).status_code == 200

    # 9. Recovery Value Estimation (`POST /api/recovery/estimate/{component_id}`, `GET /api/recovery/{analysis_id}`)
    rec_val_post = client.post(
        f"/api/recovery/estimate/{component_id}",
        headers=headers_a,
        json={
            "quantity": 1,
            "physical_condition": "Good / Intact",
            "reusability_assessment": "Potentially Reusable",
            "functional_verification_status": "TEST_PASSED",
        },
    )
    assert rec_val_post.status_code == 201
    assert rec_val_post.json()["total_reuse_value_usd"] > 0
    rec_val_get = client.get(f"/api/recovery/{analysis_id}", headers=headers_a)
    assert rec_val_get.status_code == 200
    assert rec_val_get.json()["total_estimations"] == 1

    # 10. Explainable AI Recommendations (`POST /api/recommendations/{analysis_id}`, `GET /api/recommendations/{analysis_id}`)
    xai_post = client.post(
        f"/api/recommendations/{analysis_id}",
        headers=headers_a,
        json={"functional_test_status": "TEST_PASSED"},
    )
    assert xai_post.status_code == 201
    assert xai_post.json()[0]["recommended_pathway"] == "Reuse"
    xai_get = client.get(f"/api/recommendations/{analysis_id}", headers=headers_a)
    assert xai_get.status_code == 200
    assert xai_get.json()["total_recommendations"] >= 1

    # 11. Customer Dashboard (`/api/dashboard/summary`, `/api/dashboard/recent-activity`)
    dash_sum = client.get("/api/dashboard/summary", headers=headers_a)
    assert dash_sum.status_code == 200
    assert dash_sum.json()["summary"]["total_analyses"] == 1
    assert dash_sum.json()["summary"]["total_components_identified"] == 1

    dash_act = client.get("/api/dashboard/recent-activity", headers=headers_a)
    assert dash_act.status_code == 200
    assert len(dash_act.json()["history_events"]) >= 4

    # 12. Recyclers Directory (RBAC verification + pagination + search filtering)
    rec_reg = client.post(
        "/api/auth/register/recycler",
        data={
            "organization_name": "Metro Gold Recovery Inc.",
            "contact_person": "Raj Kapoor",
            "email": "raj@metrogold.org",
            "mobile_number": "+1 555 303 4040",
            "password": "RecyclerPass123",
            "confirm_password": "RecyclerPass123",
            "address": "500 Green Tech Park",
            "accepted_categories": '["CPUs", "Motherboards"]',
        },
        files=[("business_documents", ("license.pdf", b"%PDF-1.4 permit", "application/pdf"))],
    )
    assert rec_reg.status_code == 201
    recycler_user_id = rec_reg.json()["user"]["id"]

    # Unverified recycler hidden from verified-only directory; Admin approval makes it visible
    assert client.get("/api/recyclers", headers=headers_a).json()["total"] == 0
    insert_test_admin(mongo_db, "sysadmin@circuitrevive.org", "AdminPass123")
    admin_token = client.post(
        "/api/auth/login",
        json={"email": "sysadmin@circuitrevive.org", "password": "AdminPass123"},
    ).json()["access_token"]
    assert client.patch(
        f"/api/portal/admin/users/{recycler_user_id}/verify",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "VERIFIED"},
    ).status_code == 200

    rec_list = client.get("/api/recyclers?search=Metro&category=CPUs&page=1&page_size=5", headers=headers_a)
    assert rec_list.status_code == 200
    assert rec_list.json()["total"] == 1
    assert client.get(f"/api/recyclers/{recycler_user_id}", headers=headers_a).status_code == 200

    # 13. Recovery History (`GET /api/history` pagination & filters + `GET /api/history/{analysis_id}`)
    hist_res = client.get("/api/history?page=1&page_size=5&action_type=VALUATION", headers=headers_a)
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] == 1
    assert client.get(f"/api/history/{analysis_id}", headers=headers_a).status_code == 200
    assert client.get(f"/api/history/{analysis_id}", headers=headers_b).status_code == 404

    # 14. Confirm all 12 core MongoDB collections actually hold records in test DB
    required_collections = {
        "users",
        "customer_profiles",
        "uploaded_images",
        "analyses",
        "detected_components",
        "condition_assessments",
        "reusability_predictions",
        "recovery_estimations",
        "ai_recommendations",
        "recyclers",
        "recovery_history",
        "notifications",
    }
    existing_collections = set(mongo_db.list_collection_names())
    assert required_collections.issubset(existing_collections)
    for col_name in required_collections:
        assert mongo_db[col_name].count_documents({}) >= 1, f"Collection '{col_name}' is unexpectedly empty!"
