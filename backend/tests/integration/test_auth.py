import pytest


@pytest.mark.asyncio
async def test_register_and_login(client, db):
    # Register
    response = await client.post("/api/v1/auth/register", json={
        "email": "newuser@test.com",
        "password": "SecurePass@123",
        "full_name": "New User",
        "role": "VIEWER",
        "tenant_name": "integration-test",
    })
    assert response.status_code == 201
    assert response.json()["email"] == "newuser@test.com"

    # Login
    response = await client.post("/api/v1/auth/login", json={
        "email": "newuser@test.com",
        "password": "SecurePass@123",
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

    # Me endpoint
    token = response.json()["access_token"]
    me_response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "newuser@test.com"


@pytest.mark.asyncio
async def test_login_invalid_password(client, admin_user):
    response = await client.post("/api/v1/auth/login", json={
        "email": admin_user.email,
        "password": "WrongPassword",
    })
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_without_token(client):
    response = await client.get("/api/v1/conversations")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_protected_route_invalid_token(client):
    response = await client.get("/api/v1/conversations", headers={"Authorization": "Bearer invalid.token.here"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_duplicate_email_registration(client, admin_user, tenant):
    response = await client.post("/api/v1/auth/register", json={
        "email": admin_user.email,
        "password": "AnotherPass@123",
        "full_name": "Duplicate",
        "role": "VIEWER",
        "tenant_name": tenant.slug,
    })
    assert response.status_code == 400
