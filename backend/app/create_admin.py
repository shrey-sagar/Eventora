from getpass import getpass

from app.database import Base, engine, SessionLocal
from app.models import User
from app.schemas import UserRegister
from app.security import hash_password


def create_admin():
    Base.metadata.create_all(bind=engine)

    data = UserRegister(
        name=input("Admin name: "),
        email=input("Admin email: "),
        password=getpass("Admin password: ")
    )

    with SessionLocal() as db:
        existing = db.query(User).filter(
            User.email == data.email.lower()
        ).first()

        if existing:
            print("Email already exists.")
            return

        admin = User(
            name=data.name,
            email=data.email.lower(),
            password_hash=hash_password(data.password),
            role="admin"
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully.")


if __name__ == "__main__":
    create_admin()
