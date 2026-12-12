from pathlib import Path
import sys
from fastapi.testclient import TestClient
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from tests.mongo_test_utils import mongo_test_context  # noqa: E402


@pytest.fixture()
def recommendation_api(tmp_path):
    with mongo_test_context(tmp_path, "recs") as (client, _mongo_db):
        yield client


def _register_user(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "XAI Test User",
            "email": email,
            "mobile_number": "+1 555 314 1592",
            "password": "XaiPass123",
            "confirm_password": "XaiPass123",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_recommendation_metadata_and_four_pathways_with_shap_lime(recommendation_api):
    client = recommendation_api
    headers_a = _register_user(client, "xai_owner_a@circuitrevive.org")
    headers_b = _register_user(client, "xai_owner_b@circuitrevive.org")

    meta_res = client.get("/api/v1/recommendations/metadata")
    assert meta_res.status_code == 200
    meta = meta_res.json()
    assert meta["is_trained_model"] is False
    assert meta["active_algorithm"] == "rule_based_prototype"
    assert meta["model_status"] == "rule_based_prototype_pending_model_training"
    assert meta["recovery_categories"] == ["Reuse", "Repair", "Refurbishment", "Recycling"]
    assert "rule-based prototype" in meta["prototype_disclosure"].lower()

    cases = [
        ("Verified Desktop CPU", "CPU", "Good / Intact", "TEST_PASSED", "Potentially Reusable", 42.0, 0, False, "Reuse"),
        ("Unverified Laptop RAM", "RAM", "Minor Wear / Fair", "NOT_VERIFIED_PHOTO_ONLY", "Requires Inspection", 25.0, 0, False, "Refurbishment"),
        ("Faulty ATX Motherboard", "Motherboard", "Moderate Wear / Repairable", "TEST_FAILED", "Potentially Repairable", 24.0, 2, False, "Repair"),
        ("Charred Sub-Board PCB", "Circuit board", "Severe Physical Damage", "TEST_FAILED", "Suitable for Material Recovery", 5.2, 3, True, "Recycling"),
    ]

    for name, category, condition, func_status, reusability, value_usd, dmg_count, severe, expected_pathway in cases:
        res = client.post(
            "/api/v1/recommendations/predict",
            json={
                "component_name": name,
                "component_category": category,
                "physical_condition": condition,
                "functional_test_status": func_status,
                "reusability_assessment": reusability,
                "estimated_recovery_value_usd": value_usd,
                "damage_indicator_count": dmg_count,
                "severe_damage_present": severe,
                "preferred_algorithm": "auto",
                "persist": True,
            },
            headers=headers_a,
        )
        assert res.status_code == 201
        body = res.json()
        assert body["recommended_pathway"] == expected_pathway
        assert 0.0 < body["confidence_score"] <= 1.0
        assert set(body["class_probabilities"].keys()) == {"Reuse", "Repair", "Refurbishment", "Recycling"}
        assert abs(sum(body["class_probabilities"].values()) - 1.0) <= 0.02
        assert len(body["shap_feature_importance"]) == 10
        assert len(body["lime_local_explanation"]) >= 4
        assert len(body["important_decision_factors"]) >= 3
        assert body["is_trained_model"] is False
        assert body["shap_method"] == "shap_rule_attribution_prototype"
        assert body["lime_method"] == "local_rule_surrogate_prototype"
        assert "prototype" in body["transparency_notice"].lower()
        assert len(body["recommended_next_action"]) > 10

    hist_a = client.get("/api/v1/recommendations/history", headers=headers_a)
    assert hist_a.status_code == 200
    hist_body = hist_a.json()
    assert hist_body["total_recommendations"] == 4
    assert hist_body["pathway_distribution"] == {
        "Reuse": 1,
        "Repair": 1,
        "Refurbishment": 1,
        "Recycling": 1,
    }

    hist_b = client.get("/api/v1/recommendations/history", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json()["total_recommendations"] == 0

    first_id = hist_body["items"][0]["id"]
    assert client.get(f"/api/v1/recommendations/{first_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/recommendations/{first_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/recommendations/{first_id}", headers=headers_a).status_code == 200
    assert client.get("/api/v1/recommendations/history", headers=headers_a).json()["total_recommendations"] == 3
