import os
from datetime import datetime, timedelta, timezone
from app.database import Base, engine, SessionLocal
from app.models import Event, User
from app.security import hash_password

Base.metadata.create_all(bind=engine)

events = [
    ("EV001", "Ahmedabad Music Festival", "Concert", 499, 100),
    ("EV002", "Gujarat Technology Summit", "Conference", 299, 150),
    ("EV003", "Cricket Championship", "Sports", 799, 200),
    ("EV004", "Stand-Up Comedy Night", "Theatre", 399, 80),
    ("EV005", "AI and Python Masterclass", "Workshop", 199, 60),
    ("EV006", "New Year Music Night", "Concert", 999, 250)
]

with SessionLocal() as db:
    for i, (code, name, category, price, seats) in enumerate(events):
        if not db.query(Event).filter_by(event_code=code).first():
            db.add(Event(
                event_code=code,
                name=name,
                venue="Ahmedabad, Gujarat",
                category=category,
                date_time=datetime.now(timezone.utc).replace(tzinfo=None)
                          + timedelta(days=10+i),
                ticket_price=price,
                seats_available=seats
            ))

    password = os.getenv("EVENTORA_ADMIN_PASSWORD")

    if password and len(password) >= 8:
        if not db.query(User).filter_by(email="admin@eventora.com").first():
            db.add(User(
                name="Eventora Admin",
                email="admin@eventora.com",
                password_hash=hash_password(password),
                role="admin"
            ))

    db.commit()

print("Demo database initialized successfully.")
