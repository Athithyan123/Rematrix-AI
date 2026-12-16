"""Opt-in real-model integration test against a disposable MongoDB test database."""

import io
import os
from pathlib import Path
import sys

import pytest
from bson import ObjectId

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
AI_ROOT = REPO_ROOT / "ai_engine"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from tests.mongo_test_utils import insert_test_admin, mongo_test_context  # noqa: E402

MODEL_PATH = AI_ROOT / "weights" / "pcb_yolo_best.pt"
SAMPLE_IMAGE = (
    AI_ROOT
    / "datasets"
    / "processed"
    / "smd_component_detection"
    / "images"
    / "val"
    / "3COM-3CCFE574BT-MOTHERBOARD-0006_jpg.rf.aeff36ffa6931bab67d3aa76f904dc49.jpg"
)
SMD_CLASSES = [
    "Capacitor",
    "Cylindrical_Cap",
    "IC",
    "L_or_FB",
    "Passive_Array",
    "Res_Array",
    "Resistor",
    "Transistor",
]


@pytest.mark.skipif(
    os.environ.get("RUN_REAL_YOLO_E2E") != "1",
    reason="Set RUN_REAL_YOLO_E2E=1 to run real checkpoint inference.",
)
@pytest.mark.skipif(
    not MODEL_PATH.is_file() or not SAMPLE_IMAGE.is_file(),
    reason="The promoted checkpoint and real validation image are required.",
)
def test_real_smd_model_upload_analysis_history_and_admin_metrics(tmp_path):
    with mongo_test_context(tmp_path, "smd-yolo-e2e") as (client, mongo_db):
        registration = client.post(
            "/api/v1/auth/register/customer",
            json={
                "full_name": "SMD Pilot Tester",
                "email": "smd-pilot@example.org",
                "mobile_number": "+1 555 407 1188",
                "password": "SmdPilotPass123",
                "confirm_password": "SmdPilotPass123",
            },
        )
        assert registration.status_code == 201
        customer_headers = {
            "Authorization": f"Bearer {registration.json()['access_token']}"
        }

        upload = client.post(
            "/api/v1/scans/upload",
            headers=customer_headers,
            data={"board_name": "SMD validation motherboard", "board_type": "Motherboards"},
            files={
                "file": (
                    SAMPLE_IMAGE.name,
                    io.BytesIO(SAMPLE_IMAGE.read_bytes()),
                    "image/jpeg",
                )
            },
        )
        assert upload.status_code == 201
        scan_id = upload.json()["id"]

        analysis = client.post(
            f"/api/v1/scans/{scan_id}/analyze",
            headers=customer_headers,
        )
        assert analysis.status_code == 200
        result = analysis.json()
        assert result["status"] == "ANALYZED"
        assert result["ai_available"] is True
        assert result["model_class_names"] == SMD_CLASSES
        assert result["detected_count"] > 0
        assert sum(result["component_counts"].values()) == result["detected_count"]
        assert all(
            component["model_class"] in SMD_CLASSES
            and component["model_class_id"] in range(len(SMD_CLASSES))
            and component["bbox"]
            and 0.0 <= component["confidence"] <= 1.0
            for component in result["components"]
        )
        assert result["has_annotated_image"] is True
        assert "does not verify electrical functionality" in result["message"]

        annotated = client.get(
            f"/api/v1/scans/{scan_id}/annotated-image",
            headers=customer_headers,
        )
        assert annotated.status_code == 200
        assert annotated.headers["content-type"] == "image/png"
        assert annotated.content.startswith(b"\x89PNG")

        detail = client.get(
            f"/api/v1/customer/analyses/{scan_id}",
            headers=customer_headers,
        )
        assert detail.status_code == 200
        detail_body = detail.json()
        assert detail_body["status"] == "ANALYZED"
        assert detail_body["model_class_names"] == SMD_CLASSES
        assert detail_body["component_counts"] == result["component_counts"]
        assert len(detail_body["components"]) == result["detected_count"]

        stored_analysis = mongo_db["analyses"].find_one({"image_id": ObjectId(scan_id)})
        assert stored_analysis is not None
        assert stored_analysis["status"] == "ANALYZED"
        assert stored_analysis["model_class_names"] == SMD_CLASSES
        stored_components = list(
            mongo_db["detected_components"].find({"image_id": stored_analysis["image_id"]})
        )
        assert len(stored_components) == result["detected_count"]
        assert all("model_class_id" in component for component in stored_components)
        stored_reusability = list(
            mongo_db["reusability_predictions"].find(
                {"analysis_id": stored_analysis["_id"]}
            )
        )
        assert all(not prediction["is_trained_model"] for prediction in stored_reusability)

        insert_test_admin(mongo_db, "smd-admin@example.org", "SmdAdminPass123")
        admin_login = client.post(
            "/api/v1/auth/login",
            json={"email": "smd-admin@example.org", "password": "SmdAdminPass123"},
        )
        assert admin_login.status_code == 200
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }
        statistics = client.get(
            "/api/v1/portal/admin/ai-statistics",
            headers=admin_headers,
        )
        assert statistics.status_code == 200
        body = statistics.json()
        assert body["runtime"]["ai_available"] is True
        assert body["runtime"]["model_name"] == "YOLOv8n SMD PCB Component Detector"
        assert body["runtime"]["model_class_names"] == SMD_CLASSES
        assert body["evaluation_results"]["validation"]["map50"] == 0.8614
        assert body["evaluation_results"]["held_out_test"]["map50_95"] == 0.5526
