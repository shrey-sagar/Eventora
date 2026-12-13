from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import AwareDatetime
from sqlalchemy import update, delete, select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Event, User, Booking
from app.auth import get_current_user, require_admin

from app.schemas import (
    EventCreate,
    EventUpdate,
    EventResponse,
    AddSeats
)


router = APIRouter(
    prefix="/api/events",
    tags=["Events"]
)


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_utc(value):
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def find_event(event_id, db):
    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(404, "Event not found")

    return event


def save_event(event, db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Event code already exists")

    db.refresh(event)
    return event


@router.post("", response_model=EventResponse, status_code=201)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    values = data.model_dump()
    values["date_time"] = to_utc(data.date_time)

    event = Event(**values)
    db.add(event)

    return save_event(event, db)


@router.get("", response_model=list[EventResponse])
def get_events(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return db.query(Event).filter(
        Event.date_time > utc_now()
    ).order_by(Event.date_time).all()


@router.get("/search", response_model=list[EventResponse])
def search_events(
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    date_from: AwareDatetime | None = None,
    date_to: AwareDatetime | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    query = db.query(Event).filter(
        Event.date_time > utc_now()
    )

    for price in (min_price, max_price):
        if price is not None and (
            not price.is_finite() or price < 0
        ):
            raise HTTPException(422, "Invalid price")

    if (
        min_price is not None and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(422, "Invalid price range")

    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "Invalid date range")

    if name:
        query = query.filter(
            Event.name.icontains(name, autoescape=True)
        )

    if venue:
        query = query.filter(
            Event.venue.icontains(venue, autoescape=True)
        )

    if category:
        query = query.filter(
            Event.category.icontains(category, autoescape=True)
        )

    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)

    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)

    if date_from:
        query = query.filter(Event.date_time >= to_utc(date_from))

    if date_to:
        query = query.filter(Event.date_time <= to_utc(date_to))

    return query.order_by(Event.date_time).all()


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    event = find_event(event_id, db)

    values = data.model_dump()
    values["date_time"] = to_utc(data.date_time)

    for key, value in values.items():
        setattr(event, key, value)

    return save_event(event, db)


@router.delete("/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    result = db.execute(
        delete(Event).where(
            Event.id == event_id,
            ~select(Booking.id).where(
                Booking.event_id == event_id
            ).exists()
        )
    )

    if result.rowcount == 0:
        db.rollback()

        if db.get(Event, event_id) is None:
            raise HTTPException(404, "Event not found")

        raise HTTPException(
            409, "Cannot delete an event with booking history"
        )

    db.commit()

    return Response(status_code=204)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    data: AddSeats,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    result = db.execute(
        update(Event)
        .where(Event.id == event_id)
        .values(
            seats_available=Event.seats_available + data.seats
        )
    )

    if result.rowcount == 0:
        db.rollback()
        raise HTTPException(404, "Event not found")

    db.commit()

    return find_event(event_id, db)

