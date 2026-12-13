from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Event, Booking
from app.schemas import BookTickets, BookingResponse
from app.auth import get_current_user
from app.events import utc_now


router = APIRouter(prefix="/api", tags=["Bookings"])


@router.post(
    "/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=201
)
def book_tickets(
    event_id: int,
    data: BookTickets,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    now = utc_now()

    result = db.execute(
        update(Event)
        .where(
            Event.id == event_id,
            Event.date_time > now,
            Event.seats_available >= data.tickets
        )
        .values(
            seats_available=(
                Event.seats_available - data.tickets
            )
        )
        .returning(Event.ticket_price)
    ).first()

    if result is None:
        db.rollback()

        event = db.get(Event, event_id)

        if event is None:
            raise HTTPException(404, "Event not found")

        if event.date_time <= now:
            raise HTTPException(
                409, "Event has already started"
            )

        raise HTTPException(
            409, "Not enough seats available"
        )

    ticket_price = result[0]

    booking = Booking(
        user_id=user.id,
        event_id=event_id,
        tickets=data.tickets,
        total_price=ticket_price * data.tickets,
        booked_at=now,
        status="confirmed"
    )

    db.add(booking)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(booking)

    return booking


@router.get(
    "/bookings/me",
    response_model=list[BookingResponse]
)
def my_bookings(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return db.query(Booking).filter(
        Booking.user_id == user.id
    ).order_by(Booking.booked_at.desc()).all()


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingResponse
)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    now = utc_now()
    user_id = user.id

    upcoming_events = select(Event.id).where(
        Event.date_time > now
    )

    result = db.execute(
        update(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
            Booking.status == "confirmed",
            Booking.event_id.in_(upcoming_events)
        )
        .values(status="cancelled")
        .returning(Booking.event_id, Booking.tickets)
    ).first()

    if result is None:
        db.rollback()

        booking = db.get(Booking, booking_id)

        if booking is None or booking.user_id != user_id:
            raise HTTPException(404, "Booking not found")

        if booking.status == "cancelled":
            raise HTTPException(
                409, "Booking already cancelled"
            )

        raise HTTPException(
            409, "Event has already started"
        )

    event_id, tickets = result

    db.execute(
        update(Event)
        .where(Event.id == event_id)
        .values(
            seats_available=Event.seats_available + tickets
        )
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return db.get(Booking, booking_id)
