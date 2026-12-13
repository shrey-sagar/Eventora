import pytest

USER = {
    "name": "Test User",
    "email": "test@example.com",
    "password": "Test@12345"
}


@pytest.fixture(autouse=True)
def jwt_test_secret(monkeypatch):
    monkeypatch.setenv(
        "EVENTORA_SECRET_KEY",
        "test-only-secret-not-for-production-123456789"
    )


def login(client):
    client.post("/api/auth/register", json=USER)

    return client.post(
        "/api/auth/login",
        json={
            "email": USER["email"],
            "password": USER["password"]
        }
    )


def test_successful_login(client):
    response = login(client)

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_wrong_password(client):
    client.post("/api/auth/register", json=USER)

    response = client.post(
        "/api/auth/login",
        json={
            "email": USER["email"],
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_unknown_user(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "Test@12345"
        }
    )

    assert response.status_code == 401


def test_protected_route_without_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_protected_route_with_token(client):
    token = login(client).json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == USER["email"]


def test_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
