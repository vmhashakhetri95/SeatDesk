
from pydantic import BaseModel, ConfigDict, Field


# Registration request
class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str


# Login request
class LoginRequest(BaseModel):
    email: str
    password: str


# JWT token response
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Safe user response
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str



class BookingCreate(BaseModel):
    trip_id: int
    seats: int = Field(ge=1, le=6)


class TripQuery(BaseModel):
    origin: str | None = None
    destination: str | None = None
    max_fare_inr: int | None = None
    bus_type: str | None = None


class AISearchRequest(BaseModel):
    query: str