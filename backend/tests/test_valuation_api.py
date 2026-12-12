from pathlib import Path
import sys
from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from tests.mongo_test_utils import mongo_test_context  # noqa: E402


@pytest.fixture()
def valuation_api(tmp_path):
    with mongo_test_context(tmp_path, "valuation") as (client, _mongo_db):
        yield client


def _register_user(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Valuation User",
            "email": email,
            "mobile_number": "+1 555 812 9090",
            "password": "ValuePass123",
            "confirm_password": "ValuePass123",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_valuation_references_and_metadata_disclosures(valuation_api):
    client = valuation_api
    headers = _register_user(client, "val_meta@circuitrevive.org")

    meta_res = client.get("/api/v1/valuation/metadata")
    assert meta_res.status_code == 200
    meta = meta_res.json()
    assert meta["is_trained_regression_model"] is False
    assert meta["model_status"] == "parametric_baseline_pending_regression_training"
    assert "not a guaranteed selling price" in meta["non_guarantee_disclaimer"].lower()
    assert "demonstration" in meta["demonstration_data_notice"].lower()
    assert len(meta["component_categories"]) == 10

    refs_res = client.get("/api/v1/valuation/references", headers=headers)
    assert refs_res.status_code == 200
    refs = refs_res.json()
    assert len(refs) == 10
    for row in refs:
        assert row["is_demonstration_data"] is True
        assert row["reference_date"] == "2026-03-01"
        assert row["currency"] == "USD"
        assert row["reuse_reference_unit_usd"] > row["repair_reference_unit_usd"] > row["material_recovery_unit_usd"]


def test_three_category_valuation_batch_uncertainty_and_user_isolation(valuation_api):
    client = valuation_api
    headers_a = _register_user(client, "val_owner_a@circuitrevive.org")
    headers_b = _register_user(client, "val_owner_b@circuitrevive.org")

    payload = {
        "persist": True,
        "items": [
            {
                "component_name": "Intel Core Desktop CPU",
                "component_category": "CPU",
                "quantity": 2,
                "physical_condition": "Good / Intact",
                "reusability_assessment": "Potentially Reusable",
                "functional_verification_status": "TEST_PASSED",
            },
            {
                "component_name": "DDR4 Memory Module",
                "component_category": "RAM",
                "quantity": 2,
                "physical_condition": "Minor Wear / Fair",
                "reusability_assessment": "Requires Inspection",
                "functional_verification_status": "NOT_VERIFIED_PHOTO_ONLY",
            },
            {
                "component_name": "Burned ATX Mainboard",
                "component_category": "Motherboard",
                "quantity": 1,
                "physical_condition": "Severe Physical Damage",
                "reusability_assessment": "Suitable for Material Recovery",
                "functional_verification_status": "TEST_FAILED",
            },
        ],
    }

    est_res = client.post("/api/v1/valuation/estimate", json=payload, headers=headers_a)
    assert est_res.status_code == 201
    body = est_res.json()

    assert body["component_count"] == 3
    assert body["total_quantity"] == 5
    assert body["is_demonstration_data"] is True
    assert body["is_trained_regression_model"] is False
    assert "not a guaranteed selling price" in body["disclaimer"].lower()
    assert len(body["comparison_breakdown"]) == 3
    assert body["total_estimated_value_usd"] > 0
    assert body["uncertainty_low_usd"] <= body["total_estimated_value_usd"] <= body["uncertainty_high_usd"]

    cpu_est, ram_est, mobo_est = body["estimates"]

    assert cpu_est["recommended_pathway"] == "Direct Reuse"
    assert cpu_est["reuse_value_usd"] > cpu_est["repair_value_usd"] > cpu_est["material_recovery_value_usd"]
    assert cpu_est["uncertainty_percent"] < ram_est["uncertainty_percent"]
    assert any("not yet verified" in note.lower() for note in ram_est["assumptions"])

    assert mobo_est["reuse_value_usd"] == 0.0
    assert mobo_est["repair_value_usd"] == 0.0
    assert mobo_est["material_recovery_value_usd"] > 0.0
    assert mobo_est["recommended_pathway"] == "Material Recovery"

    hist_a = client.get("/api/v1/valuation/history", headers=headers_a)
    assert hist_a.status_code == 200
    assert hist_a.json()["total_estimates"] == 3
    assert hist_a.json()["total_quantity"] == 5

    hist_b = client.get("/api/v1/valuation/history", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json()["total_estimates"] == 0

    first_id = hist_a.json()["estimates"][0]["id"]
    assert client.delete(f"/api/v1/valuation/history/{first_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/valuation/history/{first_id}", headers=headers_a).status_code == 200
    assert client.get("/api/v1/valuation/history", headers=headers_a).json()["total_estimates"] == 2
