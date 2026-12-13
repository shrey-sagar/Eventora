import pytest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from test_events import (
    admin, customer, event, jwt_secret, create_headers
)


@pytest.fixture
def event_id(client, admin, event):
    response = client.post(
        "/api/events", json=event, headers=admin
    )
    assert response.status_code == 201
    return response.json()["id"]


def book(client, customer, event_id, tickets=2):
    return client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": tickets},
        headers=customer
    )


def cancel(client, customer, booking_id):
    return client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=customer
    )


def available_seats(client, customer, event_id):
    events = client.get(
        "/api/events", headers=customer
    ).json()

    return next(
        e["seats_available"]
        for e in events if e["id"] == event_id
    )


def test_successful_booking(client, customer, event_id):
    response = book(client, customer, event_id)

    assert response.status_code == 201
    assert response.json()["tickets"] == 2
    assert Decimal(response.json()["total_price"]) == 1000
    assert response.json()["status"] == "confirmed"
    assert available_seats(client, customer, event_id) == 98


@pytest.mark.parametrize("tickets", [0, -1, 1.5, True, "2"])
def test_invalid_ticket_quantity(
    client, customer, event_id, tickets
):
    response = book(client, customer, event_id, tickets)

    assert response.status_code == 422
    assert available_seats(client, customer, event_id) == 100


def test_insufficient_seats(client, customer, event_id):
    response = book(client, customer, event_id, 101)

    assert response.status_code == 409
    assert available_seats(client, customer, event_id) == 100


def test_past_event_booking(client, admin, customer, event):
    event["date_time"] = (
        datetime.now(timezone.utc) - timedelta(days=1)
    ).isoformat()

    response = client.post(
        "/api/events", json=event, headers=admin
    )

    assert response.status_code == 201

    result = book(
        client, customer, response.json()["id"]
    )

    assert result.status_code == 409


def test_my_bookings(client, customer, event_id):
    assert book(client, customer, event_id).status_code == 201

    response = client.get(
        "/api/bookings/me", headers=customer
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    other = create_headers(client, "other")

    assert client.get(
        "/api/bookings/me", headers=other
    ).json() == []


def test_cancel_booking(client, customer, event_id):
    booking = book(client, customer, event_id).json()

    response = cancel(client, customer, booking["id"])

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert available_seats(client, customer, event_id) == 100


def test_double_cancellation(client, customer, event_id):
    booking = book(client, customer, event_id).json()

    assert cancel(
        client, customer, booking["id"]
    ).status_code == 200

    assert cancel(
        client, customer, booking["id"]
    ).status_code == 409

    assert available_seats(client, customer, event_id) == 100


def test_other_user_cannot_cancel(client, customer, event_id):
    booking = book(client, customer, event_id).json()
    other = create_headers(client, "other")

    response = cancel(client, other, booking["id"])

    assert response.status_code == 404
    assert available_seats(client, customer, event_id) == 98


def test_cancel_after_event_starts(
    client, admin, customer, event_id, event
):
    booking = book(client, customer, event_id).json()

    event.pop("seats_available")
    event["date_time"] = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    ).isoformat()

    response = client.put(
        f"/api/events/{event_id}",
        json=event,
        headers=admin
    )
    assert response.status_code == 200

    assert cancel(
        client, customer, booking["id"]
    ).status_code == 409


def test_booking_requires_authentication(client, event_id):
    response = client.post(
        f"/api/events/{event_id}/book",
        json={"tickets": 2}
    )

    assert response.status_code == 401


def test_booking_history_preserved(
    client, admin, customer, event_id
):
    assert book(client, customer, event_id).status_code == 201

    response = client.delete(
        f"/api/events/{event_id}", headers=admin
    )

    assert response.status_code == 409


def test_concurrent_booking(client, customer, event_id):
    def reserve():
        return book(
            client, customer, event_id, 60
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(lambda _: reserve(), range(2))
        )

    assert sorted(results) == [201, 409]
    assert available_seats(client, customer, event_id) == 40


def test_concurrent_cancellation(client, customer, event_id):
    booking = book(client, customer, event_id).json()

    def cancel_ticket():
        return cancel(
            client, customer, booking["id"]
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(lambda _: cancel_ticket(), range(2))
        )

    assert sorted(results) == [200, 409]
    assert available_seats(client, customer, event_id) == 100


def test_booking_price_does_not_change(
    client, admin, customer, event_id, event
):
    assert book(client, customer, event_id).status_code == 201

    event.pop("seats_available")
    event["ticket_price"] = 900

    response = client.put(
        f"/api/events/{event_id}",
        json=event,
        headers=admin
    )
    assert response.status_code == 200

    bookings = client.get(
        "/api/bookings/me", headers=customer
    ).json()

    assert Decimal(bookings[0]["total_price"]) == 1000
