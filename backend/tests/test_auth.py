USER = {
    "name": "Test User",
    "email": "test@example.com",
    "password": "Test@12345"
}


def test_user_registration(client):
    response = client.post("/api/auth/register", json=USER)

    assert response.status_code == 201
    assert response.json()["email"] == USER["email"]
    assert response.json()["role"] == "user"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_duplicate_email(client):
    client.post("/api/auth/register", json=USER)

    response = client.post("/api/auth/register", json=USER)

    assert response.status_code == 409


def test_invalid_email(client):
    response = client.post(
        "/api/auth/register",
        json={**USER, "email": "invalid-email"}
    )

    assert response.status_code == 422


def test_short_password(client):
    response = client.post(
        "/api/auth/register",
        json={**USER, "password": "123"}
    )

    assert response.status_code == 422


def test_admin_self_registration_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={**USER, "role": "admin"}
    )

    assert response.status_code == 422
