from fastapi import FastAPI

app = FastAPI(
    title="Eventora API",
    description="Event Ticket Booking System",
    version="1.0.0"
)

@app.get("/")
def home():
    return {"message": "Welcome to Eventora API"}
