"""Integration tests for Prompt 11: Recycler Directory, Multi-Factor Matching, Delivery Workflow & Admin Governance."""

from pathlib import Path
import sys
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from tests.mongo_test_utils import insert_test_admin, mongo_test_context  # noqa: E402


@pytest.fixture()
def recycler_api(tmp_path):
    with mongo_test_context(tmp_path, "rmatch") as ctx:
        yield ctx


def _register_recycler(
    client,
    *,
    org: str,
    contact: str,
    email: str,
    address: str,
    service_location: str,
    ewaste_categories: str,
    component_categories: str,
    services: str,
) -> tuple[str, str]:
    res = client.post(
        "/api/auth/register/recycler",
        data={
            "organization_name": org,
            "contact_person": contact,
            "email": email,
            "mobile_number": "+1 555 019 4400",
            "password": "RecyclerPass123",
            "confirm_password": "RecyclerPass123",
            "address": address,
            "service_location": service_location,
            "accepted_categories": ewaste_categories,
            "accepted_component_categories": component_categories,
            "recycling_services": services,
        },
        files=[("business_documents", ("permit.pdf", b"%PDF-1.4 sample permit", "application/pdf"))],
    )
    assert res.status_code == 201, res.text
    body = res.json()
    return body["user"]["id"], body["access_token"]


def test_recycler_registration_directory_filters_matching_delivery_and_admin_workflow(recycler_api):
    client, mongo_db = recycler_api

    # 1. Metadata endpoint
    meta_res = client.get("/api/recyclers/metadata")
    assert meta_res.status_code == 200
    meta = meta_res.json()
    assert "CPU" in meta["component_categories"]
    assert "Component Harvesting" in meta["recycling_services"]
    assert "Direct Component Reuse" in meta["recovery_requirements"]

    # 2. Register Customer, 2 Recyclers, and Admin
    cust_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kiran Rao",
            "email": "kiran@circuitrevive.org",
            "mobile_number": "+1 555 018 7700",
            "password": "CustomerPass123",
            "confirm_password": "CustomerPass123",
        },
    )
    assert cust_res.status_code == 201
    cust_headers = {"Authorization": f"Bearer {cust_res.json()['access_token']}"}

    rec1_id, rec1_token = _register_recycler(
        client,
        org="ChipHarvest Bengaluru Ltd",
        contact="Meera Iyer",
        email="meera@chipharvest.example",
        address="Plot 12, Whitefield Hub",
        service_location="Bengaluru, Karnataka",
        ewaste_categories='["ICs & Microprocessors", "CPUs", "Motherboards"]',
        component_categories='["CPU", "RAM", "Motherboard", "Circuit board"]',
        services='["Component Harvesting", "Refurbishment & Re-Testing"]',
    )
    rec2_id, rec2_token = _register_recycler(
        client,
        org="MetalRefine Hyderabad Corp",
        contact="Vikram Sen",
        email="vikram@metalrefine.example",
        address="Zone 9, Patancheru Park",
        service_location="Hyderabad, Telangana",
        ewaste_categories='["SMPS & Industrial Power Units", "Precious Metal Recovery Scrap"]',
        component_categories='["Power supply component", "Capacitor", "Resistor"]',
        services='["PCB Precious Metal Recovery", "Hazardous Capacitor & Battery Handling"]',
    )
    rec3_id, _ = _register_recycler(
        client,
        org="Pending Unapproved Plant",
        contact="Hold User",
        email="pending@holdplant.example",
        address="Lot 3, Sample City",
        service_location="Delhi",
        ewaste_categories='["Printed Circuit Boards (PCBs)"]',
        component_categories='["Circuit board"]',
        services='["Automated Sorting & Shredding"]',
    )

    rec1_headers = {"Authorization": f"Bearer {rec1_token}"}
    rec2_headers = {"Authorization": f"Bearer {rec2_token}"}

    # Unverified recyclers blocked from operational portal & public verified directory
    assert client.get("/api/portal/recycler/dashboard", headers=rec1_headers).status_code == 403
    assert client.get("/api/recyclers", headers=cust_headers).json()["total"] == 0

    insert_test_admin(mongo_db, "admin.rec@circuitrevive.org", "AdminPass123")
    admin_tok = client.post(
        "/api/auth/login",
        json={"email": "admin.rec@circuitrevive.org", "password": "AdminPass123"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_tok}"}

    # Approve rec1 and rec2; reject rec3
    assert (
        client.patch(
            f"/api/portal/admin/users/{rec1_id}/verify",
            headers=admin_headers,
            json={"status": "VERIFIED", "notes": "ISO permit confirmed"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/portal/admin/users/{rec2_id}/verify",
            headers=admin_headers,
            json={"status": "VERIFIED", "notes": "EPA/CPCB permit confirmed"},
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/portal/admin/users/{rec3_id}/verify",
            headers=admin_headers,
            json={"status": "REJECTED", "notes": "Missing operating license"},
        ).status_code
        == 200
    )

    # 3. Directory search & filters (location, component_category, category, service_type)
    dir_all = client.get("/api/recyclers", headers=cust_headers).json()
    assert dir_all["total"] == 2

    by_loc = client.get("/api/recyclers?location=Bengaluru", headers=cust_headers).json()
    assert by_loc["total"] == 1
    assert by_loc["items"][0]["organization_name"] == "ChipHarvest Bengaluru Ltd"

    by_comp = client.get("/api/recyclers?component_category=Capacitor", headers=cust_headers).json()
    assert by_comp["total"] == 1
    assert by_comp["items"][0]["organization_name"] == "MetalRefine Hyderabad Corp"

    by_service = client.get("/api/recyclers?service_type=Component%20Harvesting", headers=cust_headers).json()
    assert by_service["total"] == 1
    assert by_service["items"][0]["id"] == rec1_id

    # 4. Intelligent matching based on component categories, service location & recovery requirement
    match_res = client.post(
        "/api/recyclers/match",
        headers=cust_headers,
        json={
            "component_categories": ["CPU", "RAM"],
            "ewaste_categories": ["ICs & Microprocessors"],
            "service_location": "Bengaluru",
            "recovery_requirement": "Direct Component Reuse",
        },
    )
    assert match_res.status_code == 200, match_res.text
    matches = match_res.json()["matches"]
    assert len(matches) == 2
    assert matches[0]["recycler"]["id"] == rec1_id
    assert matches[0]["match_score"] > matches[1]["match_score"]
    assert matches[0]["location_match"] is True
    assert "CPU" in matches[0]["matched_component_categories"]

    # Create a customer pickup collection request and match from it directly
    col_res = client.post(
        "/api/v1/customer/collections",
        headers=cust_headers,
        json={
            "device_name": "Retired Power Supply Units",
            "ewaste_category": "SMPS & Industrial Power Units",
            "quantity": 3,
            "estimated_weight_kg": 4.5,
            "pickup_address": "18 Tech Road, Hyderabad",
        },
    )
    assert col_res.status_code == 201
    collection_id = col_res.json()["id"]

    col_match = client.post(
        "/api/recyclers/match",
        headers=cust_headers,
        json={
            "collection_request_id": collection_id,
            "recovery_requirement": "Hazardous Material Containment",
        },
    )
    assert col_match.status_code == 200
    assert col_match.json()["matches"][0]["recycler"]["id"] == rec2_id

    # 5. Delivery Request dispatch, rejection gate on unverified recycler, and full status progression
    bad_del = client.post(
        "/api/recyclers/deliveries",
        headers=cust_headers,
        json={
            "recycler_id": rec3_id,
            "batch_title": "Should Fail Unverified",
            "ewaste_category": "Printed Circuit Boards (PCBs)",
            "pickup_address": "10 Main Road, Sample",
        },
    )
    assert bad_del.status_code == 400

    del_res = client.post(
        "/api/recyclers/deliveries",
        headers=cust_headers,
        json={
            "recycler_id": rec1_id,
            "batch_title": "Server CPU & DDR4 Batch",
            "ewaste_category": "ICs & Microprocessors",
            "component_categories": ["CPU", "RAM"],
            "recovery_requirement": "Direct Component Reuse",
            "quantity": 4,
            "estimated_weight_kg": 1.8,
            "pickup_address": "44 Indiranagar, Bengaluru",
        },
    )
    assert del_res.status_code == 201, del_res.text
    delivery_id = del_res.json()["id"]
    assert del_res.json()["status"] == "PENDING"
    assert del_res.json()["match_score"] > 75.0

    # Recycler 1 dashboard shows matched delivery; Recycler 2 cannot see or mutate it
    rec1_dash = client.get("/api/portal/recycler/dashboard", headers=rec1_headers)
    assert rec1_dash.status_code == 200
    assert len(rec1_dash.json()["delivery_requests"]) == 1
    assert rec1_dash.json()["delivery_requests"][0]["id"] == delivery_id

    assert (
        client.patch(
            f"/api/recyclers/deliveries/{delivery_id}/status",
            headers=rec2_headers,
            json={"status": "ACCEPTED"},
        ).status_code
        == 404
    )

    for next_status in ["ACCEPTED", "IN_TRANSIT", "RECEIVED", "PROCESSING", "COMPLETED"]:
        upd = client.patch(
            f"/api/recyclers/deliveries/{delivery_id}/status",
            headers=rec1_headers,
            json={"status": next_status},
        )
        assert upd.status_code == 200
        assert upd.json()["status"] == next_status

    # Customer cannot cancel a COMPLETED delivery
    assert (
        client.patch(
            f"/api/recyclers/deliveries/{delivery_id}/status",
            headers=cust_headers,
            json={"status": "CANCELLED"},
        ).status_code
        == 400
    )

    # 6. Admin recycler management, delivery monitor, and clearly labeled demo seed
    admin_recs = client.get("/api/portal/admin/recyclers", headers=admin_headers)
    assert admin_recs.status_code == 200
    assert len(admin_recs.json()) == 3

    edit_rec = client.patch(
        f"/api/portal/admin/recyclers/{rec1_id}",
        headers=admin_headers,
        json={
            "service_location": "Bengaluru, Mysuru & Pan-India",
            "recycling_services": [
                "Component Harvesting",
                "Refurbishment & Re-Testing",
                "Certified Data Sanitization",
            ],
        },
    )
    assert edit_rec.status_code == 200
    assert edit_rec.json()["service_location"] == "Bengaluru, Mysuru & Pan-India"
    assert "Certified Data Sanitization" in edit_rec.json()["recycling_services"]

    admin_deliveries = client.get("/api/portal/admin/deliveries", headers=admin_headers)
    assert admin_deliveries.status_code == 200
    assert len(admin_deliveries.json()) == 1
    assert admin_deliveries.json()[0]["status"] == "COMPLETED"

    seed_res = client.post("/api/portal/admin/recyclers/demo-seed", headers=admin_headers)
    assert seed_res.status_code == 200
    assert seed_res.json()["inserted_count"] == 3
    assert seed_res.json()["is_demonstration_data"] is True

    demo_listed = client.get("/api/recyclers?search=Sample%20Demo", headers=cust_headers).json()
    assert demo_listed["total"] == 3
    for item in demo_listed["items"]:
        assert item["is_demonstration_data"] is True
        assert "[Sample Demo]" in item["organization_name"]
