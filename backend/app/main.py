from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import Base, engine
from app import models

from app.auth import router as auth_router
from app.events import router as events_router
from app.bookings import router as bookings_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Eventora API",
    description="Event Ticket Booking System",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)


@app.get("/")
def home():
    return {"message": "Welcome to Eventora API"}
