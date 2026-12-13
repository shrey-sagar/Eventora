from sqlalchemy import Column, Integer, String
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="user", nullable=False)


from sqlalchemy import DateTime, Numeric, CheckConstraint


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)

    event_code = Column(
        String(50), unique=True, nullable=False, index=True
    )

    name = Column(String(150), nullable=False)
    venue = Column(String(200), nullable=False)
    category = Column(String(100), nullable=False)
    date_time = Column(DateTime, nullable=False, index=True)
    ticket_price = Column(Numeric(12, 2), nullable=False)
    seats_available = Column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("ticket_price >= 0"),
        CheckConstraint("seats_available >= 0"),
    )


from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer, ForeignKey("users.id"),
        nullable=False, index=True
    )

    event_id = Column(
        Integer, ForeignKey("events.id"),
        nullable=False, index=True
    )

    tickets = Column(Integer, nullable=False)

    total_price = Column(Numeric(22, 2), nullable=False)

    booked_at = Column(DateTime, nullable=False)

    status = Column(
        String(20), default="confirmed", nullable=False
    )

    event = relationship("Event")

    __table_args__ = (
        CheckConstraint("tickets > 0"),
        CheckConstraint("total_price >= 0"),
        CheckConstraint(
            "status IN ('confirmed', 'cancelled')"
        ),
    )

    @property
    def event_name(self):
        return self.event.name
