import pytest
from datetime import datetime, timezone


@pytest.mark.asyncio
async def test_cross_tenant_isolation(client, db):
    """INVARIANT 6: Cross-tenant data access must be rejected."""
    # Create two tenants with users
    r1 = await client.post("/api/v1/auth/register", json={
        "email": "tenant1@test.com", "password": "Tenant1Pass@123",
        "full_name": "Tenant One", "role": "ADMIN", "tenant_name": "tenant-one-sec",
    })
    r2 = await client.post("/api/v1/auth/register", json={
        "email": "tenant2@test.com", "password": "Tenant2Pass@123",
        "full_name": "Tenant Two", "role": "ADMIN", "tenant_name": "tenant-two-sec",
    })
    assert r1.status_code == 201
    assert r2.status_code == 201

    # Login as tenant 1
    login1 = await client.post("/api/v1/auth/login", json={"email": "tenant1@test.com", "password": "Tenant1Pass@123"})
    headers1 = {"Authorization": f"Bearer {login1.json()['access_token']}"}

    # Login as tenant 2
    login2 = await client.post("/api/v1/auth/login", json={"email": "tenant2@test.com", "password": "Tenant2Pass@123"})
    headers2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}

    # Tenant 1 creates a conversation
    r = await client.post("/api/v1/conversations/events", headers=headers1, json={
        "event_id": "evt_tenant1_001", "conversation_id": "conv_tenant1_001",
        "agent_id": "agent_tenant1", "timestamp": datetime.now(timezone.utc).isoformat(),
        "speaker": "assistant", "transcript": "Tenant 1 private conversation",
    })
    assert r.status_code == 202

    # Tenant 2 should not see tenant 1's conversations
    list_r = await client.get("/api/v1/conversations", headers=headers2)
    tenant2_convs = list_r.json()["items"]
    for conv in tenant2_convs:
        # Tenant 2 should only see their own conversations
        assert "tenant1" not in conv.get("conversation_id", "").lower()


@pytest.mark.asyncio
async def test_role_based_access_control(client):
    """Test that VIEWER cannot create policies."""
    r = await client.post("/api/v1/auth/register", json={
        "email": "viewer_role@test.com", "password": "ViewerPass@123",
        "full_name": "Viewer", "role": "VIEWER", "tenant_name": "rbac-test",
    })
    login = await client.post("/api/v1/auth/login", json={"email": "viewer_role@test.com", "password": "ViewerPass@123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = await client.post("/api/v1/policies", headers=headers, json={
        "name": "Test Policy", "category": "TEST", "severity": "LOW",
    })
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_sql_injection_in_path(client, auth_headers):
    """Test SQL injection protection."""
    response = await client.get("/api/v1/incidents/1' OR '1'='1", headers=auth_headers)
    assert response.status_code in (404, 422)


@pytest.mark.asyncio
async def test_no_sensitive_data_in_errors(client):
    response = await client.post("/api/v1/auth/login", json={"email": "nonexistent@test.com", "password": "wrong"})
    error_text = response.text.lower()
    assert "password" not in error_text or "invalid email or password" in error_text
    assert "traceback" not in error_text
