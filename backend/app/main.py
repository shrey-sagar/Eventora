from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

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
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

@app.get("/")
def home():
    if (DIST / "index.html").is_file():
        return FileResponse(DIST / "index.html")
    return {"message": "Welcome to Eventora API"}
