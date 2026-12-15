from pathlib import Path
import sys
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.notification_service import notification_service  # noqa: E402
from tests.mongo_test_utils import insert_test_admin, mongo_test_context  # noqa: E402


@pytest.fixture()
def api_client(tmp_path):
    """Provide an isolated FastAPI TestClient backed by a fresh MongoDB test database."""
    with mongo_test_context(tmp_path, "auth") as ctx:
        yield ctx


def test_customer_registration_login_and_rbac(api_client):
    client, mongo_db = api_client

    # Mismatched passwords rejected
    bad_res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Alex Rivera",
            "email": "alex@example.com",
            "mobile_number": "+1 555 234 5678",
            "password": "Password123",
            "confirm_password": "Mismatch123",
        },
    )
    assert bad_res.status_code == 422

    # Valid customer registration creates both `users` and `customer_profiles` documents in MongoDB
    reg_res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Alex Rivera",
            "email": "Alex@example.com",
            "mobile_number": "+1 555 234 5678",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert reg_res.status_code == 201
    data = reg_res.json()
    assert data["user"]["email"] == "alex@example.com"
    assert data["user"]["role"] == "customer"
    assert data["user"]["verification_status"] == "VERIFIED"

    # Verify password is never stored in plain text & customer profile exists in MongoDB
    stored = mongo_db["users"].find_one({"email": "alex@example.com"})
    assert stored is not None
    assert stored["hashed_password"] != "Password123"
    assert stored["hashed_password"].startswith("$2")
    assert mongo_db["customer_profiles"].find_one({"user_id": stored["_id"]}) is not None

    # Duplicate email returns 409
    dup_res = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Alex Rivera",
            "email": "alex@example.com",
            "mobile_number": "+1 555 234 5678",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert dup_res.status_code == 409

    # Wrong portal role rejected
    wrong_portal = client.post(
        "/api/v1/auth/login",
        json={
            "email": "alex@example.com",
            "password": "Password123",
            "expected_role": "administrator",
        },
    )
    assert wrong_portal.status_code == 403

    # Valid customer login
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "alex@example.com",
            "password": "Password123",
            "expected_role": "customer",
        },
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Customer accesses customer portal but is forbidden from agent/admin portals
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/portal/customer/overview", headers=headers).status_code == 200
    assert client.get("/api/v1/portal/agent/dashboard", headers=headers).status_code == 403
    assert client.get("/api/v1/portal/admin/overview", headers=headers).status_code == 403


def test_agent_and_recycler_verification_gating_and_admin_approval(api_client):
    client, mongo_db = api_client
    insert_test_admin(mongo_db, "admin@circuitrevive.org", "AdminPass123")

    # 1. Register Collecting Agent with ID document
    agent_reg = client.post(
        "/api/v1/auth/register/agent",
        data={
            "full_name": "Samira Chen",
            "email": "samira.agent@example.com",
            "mobile_number": "+1 555 333 4444",
            "password": "AgentPass123",
            "confirm_password": "AgentPass123",
            "address": "420 Greenway Ave, Metro City",
            "service_area": "Metro North",
        },
        files={"identification_document": ("agent_id.pdf", b"%PDF-1.4 fake id bytes", "application/pdf")},
    )
    assert agent_reg.status_code == 201
    agent_payload = agent_reg.json()
    agent_id = agent_payload["user"]["id"]
    assert agent_payload["user"]["role"] == "collecting_agent"
    assert agent_payload["user"]["verification_status"] == "PENDING_VERIFICATION"
    assert agent_payload["user"]["agent_profile"]["service_area"] == "Metro North"

    # Unverified agent login succeeds, but operational dashboard is blocked (403)
    agent_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "samira.agent@example.com",
            "password": "AgentPass123",
            "expected_role": "collecting_agent",
        },
    )
    assert agent_login.status_code == 200
    agent_headers = {"Authorization": f"Bearer {agent_login.json()['access_token']}"}
    assert client.get("/api/v1/portal/agent/dashboard", headers=agent_headers).status_code == 403

    # 2. Register Recycler with categories and business verification documents
    recycler_reg = client.post(
        "/api/v1/auth/register/recycler",
        data={
            "organization_name": "EcoSilicon Recovery Ltd.",
            "contact_person": "Priya Nair",
            "email": "priya@ecosilicon.example",
            "mobile_number": "+1 555 777 8888",
            "password": "RecyclerPass123",
            "confirm_password": "RecyclerPass123",
            "address": "780 Circular Industrial Park",
            "accepted_categories": '["Printed Circuit Boards (PCBs)", "ICs & Microprocessors"]',
        },
        files=[
            ("business_documents", ("permit.pdf", b"%PDF-1.4 business permit", "application/pdf")),
            ("business_documents", ("cert.png", b"\x89PNG\r\n\x1a\n cert", "image/png")),
        ],
    )
    assert recycler_reg.status_code == 201
    recycler_payload = recycler_reg.json()
    recycler_id = recycler_payload["user"]["id"]
    assert recycler_payload["user"]["role"] == "recycler"
    assert recycler_payload["user"]["verification_status"] == "PENDING_VERIFICATION"
    assert len(recycler_payload["user"]["recycler_profile"]["business_documents"]) == 2
    assert mongo_db["recyclers"].find_one({"email": "priya@ecosilicon.example"}) is not None

    recycler_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "priya@ecosilicon.example",
            "password": "RecyclerPass123",
            "expected_role": "recycler",
        },
    )
    assert recycler_login.status_code == 200
    recycler_headers = {"Authorization": f"Bearer {recycler_login.json()['access_token']}"}
    assert client.get("/api/v1/portal/recycler/dashboard", headers=recycler_headers).status_code == 403

    # 3. Admin signs in, lists pending users, and verifies both Agent & Recycler
    admin_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@circuitrevive.org",
            "password": "AdminPass123",
            "expected_role": "administrator",
        },
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    overview = client.get("/api/v1/portal/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["total_users"] == 3

    analytics = client.get("/api/v1/portal/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert analytics.json()["monthly_analysis_trends"] == []

    activity = client.get("/api/v1/portal/admin/agent-activity", headers=admin_headers)
    assert activity.status_code == 200
    assert len(activity.json()) == 1

    ai_statistics = client.get("/api/v1/portal/admin/ai-statistics", headers=admin_headers)
    assert ai_statistics.status_code == 200
    assert ai_statistics.json()["analysis_status_distribution"] == []

    collection_indexes = mongo_db["collection_requests"].index_information()
    assert "idx_collections_agent_status" in collection_indexes
    assert mongo_db["password_reset_tokens"].index_information()["ttl_reset_tokens"]["expireAfterSeconds"] == 0
    assert mongo_db["verification_tokens"].index_information()["ttl_verif_tokens"]["expireAfterSeconds"] == 0

    pending_res = client.get("/api/v1/portal/admin/pending-verifications", headers=admin_headers)
    assert pending_res.status_code == 200
    assert len(pending_res.json()) == 2

    verify_agent = client.patch(
        f"/api/v1/portal/admin/users/{agent_id}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED", "notes": "ID confirmed"},
    )
    assert verify_agent.status_code == 200
    assert verify_agent.json()["verification_status"] == "VERIFIED"

    verify_recycler = client.patch(
        f"/api/v1/portal/admin/users/{recycler_id}/verify",
        headers=admin_headers,
        json={"status": "VERIFIED", "notes": "Permits confirmed"},
    )
    assert verify_recycler.status_code == 200

    # Now verified operational dashboards succeed (200)
    agent_dash = client.get("/api/v1/portal/agent/dashboard", headers=agent_headers)
    assert agent_dash.status_code == 200
    assert agent_dash.json()["service_area"] == "Metro North"

    recycler_dash = client.get("/api/v1/portal/recycler/dashboard", headers=recycler_headers)
    assert recycler_dash.status_code == 200
    assert recycler_dash.json()["organization_name"] == "EcoSilicon Recovery Ltd."

    # 4. Admin can also reject an account, keeping its operational dashboard blocked
    reject_agent = client.patch(
        f"/api/v1/portal/admin/users/{agent_id}/verify",
        headers=admin_headers,
        json={"status": "REJECTED", "notes": "Document expired"},
    )
    assert reject_agent.status_code == 200
    assert reject_agent.json()["verification_status"] == "REJECTED"
    assert client.get("/api/v1/portal/agent/dashboard", headers=agent_headers).status_code == 403


def test_profile_update_forgot_password_email_verify_and_logout_revocation(api_client):
    client, _ = api_client

    reg = client.post(
        "/api/v1/auth/register/customer",
        json={
            "full_name": "Taylor Morgan",
            "email": "taylor@example.com",
            "mobile_number": "+1 555 111 2222",
            "password": "InitialPass123",
            "confirm_password": "InitialPass123",
        },
    )
    assert reg.status_code == 201
    access_token = reg.json()["access_token"]
    refresh_token = reg.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Email verification token dispatched via notification service
    verify_token = notification_service.get_latest_token("taylor@example.com", "account_verification")
    assert verify_token is not None
    verify_res = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert verify_res.status_code == 200
    assert verify_res.json()["is_email_verified"] is True

    # Profile update
    patch_res = client.patch(
        "/api/v1/auth/profile",
        headers=headers,
        json={"full_name": "Taylor M. Morgan", "mobile_number": "+1 555 999 0000"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Taylor M. Morgan"

    # Forgot password workflow (response never leaks token)
    forgot_res = client.post("/api/v1/auth/forgot-password", json={"email": "taylor@example.com"})
    assert forgot_res.status_code == 200
    assert "token" not in forgot_res.text or "dispatched" in forgot_res.json()["message"]

    reset_token = notification_service.get_latest_token("taylor@example.com", "password_reset")
    assert reset_token is not None

    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "UpdatedPass456",
            "confirm_password": "UpdatedPass456",
        },
    )
    assert reset_res.status_code == 200

    # Prior JWT is invalidated immediately due to token_version bump
    assert client.get("/api/v1/auth/profile", headers=headers).status_code == 401

    # Login with new password works; old password fails
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "taylor@example.com", "password": "InitialPass123"},
        ).status_code
        == 401
    )
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "taylor@example.com", "password": "UpdatedPass456"},
    )
    assert new_login.status_code == 200
    new_refresh = new_login.json()["refresh_token"]

    # Refresh token works before logout
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert refreshed.status_code == 200
    refreshed_access = refreshed.json()["access_token"]

    # Explicit server-side logout revokes active access + refresh tokens
    logout_res = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {refreshed_access}"},
        json={"refresh_token": new_refresh},
    )
    assert logout_res.status_code == 200
    assert (
        client.get("/api/v1/auth/profile", headers={"Authorization": f"Bearer {refreshed_access}"}).status_code
        == 401
    )
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token}).status_code == 401

    # Verify authenticated password change using another valid session
    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "taylor@example.com", "password": "UpdatedPass456"},
    )
    assert relogin.status_code == 200
    relogin_token = relogin.json()["access_token"]
    change_res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {relogin_token}"},
        json={
            "current_password": "UpdatedPass456",
            "new_password": "ChangedPass789",
            "confirm_password": "ChangedPass789",
        },
    )
    assert change_res.status_code == 200
    assert (
        client.get("/api/v1/auth/profile", headers={"Authorization": f"Bearer {relogin_token}"}).status_code
        == 401
    )
