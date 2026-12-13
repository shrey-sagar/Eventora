from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


from datetime import datetime, timezone
from decimal import Decimal
from pydantic import AwareDatetime, field_validator


class EventDetails(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)
    venue: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=100)
    date_time: AwareDatetime

    ticket_price: Decimal = Field(
        ge=0, max_digits=12, decimal_places=2
    )

    @field_validator("event_code")
    @classmethod
    def normalize_code(cls, value):
        return value.upper()


class EventCreate(EventDetails):
    seats_available: int = Field(ge=0, strict=True)


class EventUpdate(EventDetails):
    pass


class EventResponse(EventCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int

    @field_validator("date_time", mode="before")
    @classmethod
    def restore_timezone(cls, value):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class AddSeats(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seats: int = Field(gt=0, strict=True)


class BookTickets(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tickets: int = Field(
        ge=1, le=2147483647, strict=True
    )


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    event_name: str
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str

    @field_validator("booked_at", mode="before")
    @classmethod
    def restore_booking_timezone(cls, value):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
