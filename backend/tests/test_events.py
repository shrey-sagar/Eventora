import pytest
from datetime import datetime, timedelta, timezone

from app.main import app
from app.database import get_db
from app.models import User


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch):
    monkeypatch.setenv(
        "EVENTORA_SECRET_KEY",
        "test-only-secret-not-for-production-123456789"
    )


def create_headers(client, role="user"):
    email = f"{role}@example.com"

    response = client.post("/api/auth/register", json={
        "name": "Test User",
        "email": email,
        "password": "Test@12345"
    })
    assert response.status_code == 201

    if role == "admin":
        generator = app.dependency_overrides[get_db]()
        db = next(generator)

        try:
            user = db.query(User).filter(
                User.email == email
            ).first()

            user.role = "admin"
            db.commit()
        finally:
            generator.close()

    response = client.post("/api/auth/login", json={
        "email": email,
        "password": "Test@12345"
    })

    assert response.status_code == 200
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(client):
    return create_headers(client, "admin")


@pytest.fixture
def customer(client):
    return create_headers(client)


@pytest.fixture
def event():
    return {
        "event_code": "EV001",
        "name": "Music Festival",
        "venue": "Ahmedabad",
        "category": "Concert",
        "date_time": (
            datetime.now(timezone.utc) + timedelta(days=10)
        ).isoformat(),
        "ticket_price": 500,
        "seats_available": 100
    }


def test_create_event(client, admin, event):
    response = client.post(
        "/api/events", json=event, headers=admin
    )
    assert response.status_code == 201
    assert response.json()["event_code"] == "EV001"


def test_unauthorized_events(client):
    assert client.get("/api/events").status_code == 401


def test_customer_cannot_create_event(client, customer, event):
    response = client.post(
        "/api/events", json=event, headers=customer
    )
    assert response.status_code == 403


def test_duplicate_event_code(client, admin, event):
    client.post("/api/events", json=event, headers=admin)
    response = client.post(
        "/api/events", json=event, headers=admin
    )
    assert response.status_code == 409


def test_get_upcoming_events(client, admin, event):
    client.post("/api/events", json=event, headers=admin)

    past_event = {
        **event,
        "event_code": "OLD001",
        "date_time": (
            datetime.now(timezone.utc) - timedelta(days=1)
        ).isoformat()
    }

    client.post("/api/events", json=past_event, headers=admin)

    response = client.get("/api/events", headers=admin)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_code"] == "EV001"


def test_search_events(client, admin, event):
    client.post("/api/events", json=event, headers=admin)

    response = client.get(
        "/api/events/search",
        params={
            "name": "Music",
            "venue": "Ahmedabad",
            "category": "Concert",
            "min_price": 100,
            "max_price": 600
        },
        headers=admin
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_update_event(client, admin, event):
    created = client.post(
        "/api/events", json=event, headers=admin
    ).json()

    updated = {
        key: value for key, value in event.items()
        if key != "seats_available"
    }

    updated["name"] = "Updated Music Festival"

    response = client.put(
        f"/api/events/{created['id']}",
        json=updated,
        headers=admin
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Music Festival"


def test_delete_event(client, admin, event):
    created = client.post(
        "/api/events", json=event, headers=admin
    ).json()

    response = client.delete(
        f"/api/events/{created['id']}",
        headers=admin
    )

    assert response.status_code == 204
    assert client.get(
        "/api/events", headers=admin
    ).json() == []


def test_add_seats(client, admin, event):
    created = client.post(
        "/api/events", json=event, headers=admin
    ).json()

    response = client.post(
        f"/api/events/{created['id']}/add-seats",
        json={"seats": 50},
        headers=admin
    )

    assert response.status_code == 200
    assert response.json()["seats_available"] == 150


def test_invalid_seats(client, admin, event):
    created = client.post(
        "/api/events", json=event, headers=admin
    ).json()

    response = client.post(
        f"/api/events/{created['id']}/add-seats",
        json={"seats": -10},
        headers=admin
    )

    assert response.status_code == 422


def test_invalid_price_range(client, admin):
    response = client.get(
        "/api/events/search",
        params={"min_price": 1000, "max_price": 100},
        headers=admin
    )

    assert response.status_code == 422


def test_duplicate_code_on_update(client, admin, event):
    client.post("/api/events", json=event, headers=admin)

    second = client.post(
        "/api/events",
        json={**event, "event_code": "EV002"},
        headers=admin
    ).json()

    updated = {
        key: value for key, value in event.items()
        if key != "seats_available"
    }

    response = client.put(
        f"/api/events/{second['id']}",
        json=updated,
        headers=admin
    )

    assert response.status_code == 409
