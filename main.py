
from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
from fastapi import Query
import time
import logging
from advisories import ADVISORIES
from mock_llm import mock_embed

from advisories import ADVISORIES
from algo import merge_sorted, cosine_similarity

logging.basicConfig(
    filename="requests.log",
    level=logging.INFO,
    format="%(asctime)s - %(message)s"
)

logger = logging.getLogger("seatdesk")

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    BackgroundTasks,
    Query
)

from sqlalchemy import func
from sqlalchemy.orm import Session

from db import get_db

from models import (
    User,
    Trip,
    Route,
    Booking,
    Ledger
)

from schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    BookingCreate,
    AISearchRequest
)

from llm_client import extract_trip_query

from security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_roles
)


app = FastAPI(
    title="SeatDesk API",
    description="Secure Intercity Bus Booking System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500",
                   "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def process_time_middleware(request, call_next):
    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Process-Time"] = str(process_time)

    logger.info(
        "%s %s - Status: %s - Time: %.6f seconds",
        request.method,
        request.url.path,
        response.status_code,
        process_time
    )

    return response

# 1. Health Check
@app.get("/health")
def health_check():
    return {"status": "ok"}


# 2. Register a New User
@app.post(
    "/auth/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    # Check password byte length for bcrypt
    if len(request.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Password cannot exceed 72 bytes"
        )

    # Check whether email already exists
    existing_user = db.query(User).filter(
        User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Create new passenger
    new_user = User(
        email=request.email,
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        role="passenger"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Generate JWT
    token = create_access_token(new_user)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# 3. User Login
@app.post(
    "/auth/login",
    response_model=TokenResponse
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == request.email
    ).first()

    # Same error for unknown email and incorrect password
    if not user or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Wrong email or password"
        )

    token = create_access_token(user)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# 4. Get Current User
@app.get(
    "/auth/me",
    response_model=UserResponse
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user



# 5. Get Available Trips
@app.get("/trips")
def get_trips(
    origin: str | None = None,
    destination: str | None = None,
    bus_type: str | None = None,
    max_fare: int | None = None,
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    # Validate pagination
    if page < 1:
        raise HTTPException(
            status_code=422,
            detail="Page must be at least 1"
        )

    if limit < 1 or limit > 50:
        raise HTTPException(
            status_code=422,
            detail="Limit must be between 1 and 50"
        )

    if max_fare is not None and max_fare <= 0:
        raise HTTPException(
            status_code=422,
            detail="Maximum fare must be positive"
        )

    # Fixed project clock
    desk_now = datetime.strptime(
        "2026-12-01 09:00:00",
        "%Y-%m-%d %H:%M:%S"
    )

    query = db.query(Trip).filter(
        Trip.departure_at >= desk_now
    )

    # Apply filters
    if origin:
        query = query.join(Route).filter(
            func.lower(Route.origin) == origin.lower()
        )

    if destination:
        if not origin:
            query = query.join(Route)

        query = query.filter(
            func.lower(Route.destination) == destination.lower()
        )

    if bus_type:
        query = query.filter(
            func.lower(Trip.bus_type) == bus_type.lower()
        )

    if max_fare is not None:
        query = query.filter(Trip.fare_inr <= max_fare)

    # Count matching trips before pagination
    total = query.count()

    trips = (
        query.order_by(Trip.id)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "trips": [
            {
                "id": trip.id,
                "route_id": trip.route_id,
                "origin": trip.route.origin,
                "destination": trip.route.destination,
                "operator": trip.operator,
                "departure_at": (
    trip.departure_at.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(trip.departure_at, datetime)
    else trip.departure_at
),
                "bus_type": trip.bus_type,
                "fare_inr": trip.fare_inr,
                "total_seats": trip.total_seats
            }
            for trip in trips
        ]
    }



# 6. Get a Single Trip by ID
@app.get("/trips/{trip_id}")
def get_trip_by_id(
    trip_id: int,
    db: Session = Depends(get_db)
):
    trip = db.query(Trip).filter(
        Trip.id == trip_id
    ).first()

    # Check whether trip exists
    if trip is None:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )

    return {
        "id": trip.id,
        "route_id": trip.route_id,
        "origin": trip.route.origin,
        "destination": trip.route.destination,
        "operator": trip.operator,
        "departure_at": (
            trip.departure_at.strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(trip.departure_at, datetime)
            else trip.departure_at
        ),
        "bus_type": trip.bus_type,
        "fare_inr": trip.fare_inr,
        "total_seats": trip.total_seats
    }


# Helper function: Log booking notification

def log_booking(booking_id: int):
    with open("notifications.log", "a", encoding="utf-8") as file:
        file.write(f"booking {booking_id}: created\n")


# 7. Create a Bus Booking

@app.post(
    "/bookings",
    status_code=status.HTTP_201_CREATED
)
def create_booking(
    request: BookingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger"))
):
    # Fixed project clock
    desk_now = "2026-12-01 09:00:00"

    # Find trip
    trip = db.query(Trip).filter(
        Trip.id == request.trip_id
    ).first()

    if trip is None:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )

    # Check departure
    if trip.departure_at < desk_now:
        raise HTTPException(
            status_code=400,
            detail="Trip has already departed"
        )

    # Calculate occupied seats
    occupied_seats = (
        db.query(func.coalesce(func.sum(Booking.seats), 0))
        .filter(
            Booking.trip_id == trip.id,
            Booking.status != "cancelled"
        )
        .scalar()
    )

    available_seats = trip.total_seats - occupied_seats

    if request.seats > available_seats:
        raise HTTPException(
            status_code=400,
            detail="Not enough seats available"
        )

    # Calculate booking amount
    amount = trip.fare_inr * request.seats

    # Create booking
    new_booking = Booking(
        trip_id=trip.id,
        passenger_id=current_user.id,
        seats=request.seats,
        amount_inr=amount,
        status="held",
        created_at=desk_now
    )

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    # Add background notification
    background_tasks.add_task(
        log_booking,
        new_booking.id
    )

    return {
        "id": new_booking.id,
        "trip_id": new_booking.trip_id,
        "passenger_id": new_booking.passenger_id,
        "seats": new_booking.seats,
        "amount_inr": new_booking.amount_inr,
        "status": new_booking.status,
        "created_at": new_booking.created_at
    }


# 8. Get Bus Bookings

@app.get("/bookings")
def get_bookings(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    booking_status: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only passengers and operators can access this endpoint
    if current_user.role == "conductor":
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )

    if current_user.role not in ["passenger", "operator"]:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )

    # Start booking query
    query = db.query(Booking)

    # Passengers can see only their own bookings
    if current_user.role == "passenger":
        query = query.filter(
            Booking.passenger_id == current_user.id
        )

    # Filter by booking status
    if booking_status:
        query = query.filter(
            Booking.status == booking_status
        )

    # Sort bookings by ID
    query = query.order_by(Booking.id)

    # Apply pagination
    bookings = query.offset(
        (page - 1) * limit
    ).limit(limit).all()

    return [
        {
            "id": booking.id,
            "trip_id": booking.trip_id,
            "passenger_id": booking.passenger_id,
            "seats": booking.seats,
            "amount_inr": booking.amount_inr,
            "status": booking.status,
            "created_at": booking.created_at
        }
        for booking in bookings
    ]


# 9. Pay for a Booking

@app.post("/bookings/{booking_id}/pay")
def pay_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger"))
):
    # Find booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Check booking ownership
    if booking.passenger_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )

    # Payment is allowed only for held bookings
    if booking.status != "held":
        raise HTTPException(
            status_code=400,
            detail="Booking cannot be paid"
        )

    # Confirm booking
    booking.status = "confirmed"

    # Create ledger charge entry
    ledger_entry = Ledger(
        booking_id=booking.id,
        entry_type="charge",
        amount_inr=booking.amount_inr
    )

    db.add(ledger_entry)
    db.commit()
    db.refresh(booking)

    return {
        "message": "Payment successful",
        "booking_id": booking.id,
        "amount_inr": booking.amount_inr,
        "status": booking.status
    }


# 10. Update Booking Status

@app.patch("/bookings/{booking_id}/status")
def update_booking_status(
    booking_id: int,
    new_status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only operators and conductors can update status
    if current_user.role not in ["operator", "conductor"]:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )

    # Validate requested status
    if new_status not in ["boarded", "completed"]:
        raise HTTPException(
            status_code=422,
            detail="Invalid status"
        )

    # Find booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Validate status transition
    if booking.status == "confirmed" and new_status == "boarded":
        booking.status = "boarded"

    elif booking.status == "boarded" and new_status == "completed":
        booking.status = "completed"

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid booking status transition"
        )

    db.commit()
    db.refresh(booking)

    return {
        "message": "Booking status updated",
        "booking_id": booking.id,
        "status": booking.status
    }


# 11. Cancel a Booking

@app.post("/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger"))
):
    # Find booking
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Check ownership
    if booking.passenger_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not enough permissions"
        )

    # Only held or confirmed bookings can be cancelled
    if booking.status not in ["held", "confirmed"]:
        raise HTTPException(
            status_code=400,
            detail="Booking cannot be cancelled"
        )

    refund_amount = 0

    # Held bookings receive no refund
    if booking.status == "confirmed":

        # Fixed project clock
        desk_now = datetime.strptime(
            "2026-12-01 09:00:00",
            "%Y-%m-%d %H:%M:%S"
        )

        # Get trip departure time
        trip = db.query(Trip).filter(
            Trip.id == booking.trip_id
        ).first()

        departure_at = trip.departure_at

        if isinstance(departure_at, str):
            departure_at = datetime.strptime(
                departure_at,
                "%Y-%m-%d %H:%M:%S"
            )

        # Calculate hours remaining
        hours_remaining = (
            departure_at - desk_now
        ).total_seconds() / 3600

        # Apply refund rules
        if hours_remaining >= 24:
            refund_amount = int(
                booking.amount_inr * 0.90
            )

        elif hours_remaining >= 12:
            refund_amount = int(
                booking.amount_inr * 0.50
            )

        else:
            refund_amount = 0

    # Cancel booking
    booking.status = "cancelled"

    # Add refund to ledger only when refund is greater than zero
    if refund_amount > 0:
        refund_entry = Ledger(
            booking_id=booking.id,
            entry_type="refund",
            amount_inr=refund_amount
        )

        db.add(refund_entry)

    db.commit()
    db.refresh(booking)

    return {
        "message": "Booking cancelled successfully",
        "booking_id": booking.id,
        "status": booking.status,
        "refund_inr": refund_amount
    }



# 12. Operator Summary

@app.get("/operator/summary")
def operator_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("operator"))
):
    # Calculate total charges and refunds
    ledger_totals = db.query(
        Ledger.entry_type,
        func.coalesce(func.sum(Ledger.amount_inr), 0)
    ).group_by(
        Ledger.entry_type
    ).all()

    total_charges = 0
    total_refunds = 0

    for entry_type, amount in ledger_totals:
        if entry_type == "charge":
            total_charges = amount
        elif entry_type == "refund":
            total_refunds = amount

    total_revenue = total_charges - total_refunds

    # Count bookings by status
    status_results = db.query(
        Booking.status,
        func.count(Booking.id)
    ).group_by(
        Booking.status
    ).all()

    booking_counts = {
        "held": 0,
        "confirmed": 0,
        "boarded": 0,
        "completed": 0,
        "cancelled": 0
    }

    for booking_status, count in status_results:
        booking_counts[booking_status] = count

    # Find the busiest route by booked seats
    busiest_route = db.query(
        Route.id,
        Route.origin,
        Route.destination,
        func.sum(Booking.seats).label("total_seats")
    ).join(
        Trip,
        Trip.route_id == Route.id
    ).join(
        Booking,
        Booking.trip_id == Trip.id
    ).filter(
        Booking.status != "cancelled"
    ).group_by(
        Route.id,
        Route.origin,
        Route.destination
    ).order_by(
        func.sum(Booking.seats).desc(),
        Route.id.asc()
    ).first()

    # Prepare busiest route response
    busiest_route_data = None

    if busiest_route:
        busiest_route_data = {
            "route_id": busiest_route.id,
            "origin": busiest_route.origin,
            "destination": busiest_route.destination,
            "total_seats_booked": busiest_route.total_seats
        }

    return {
        "total_revenue_inr": total_revenue,
        "booking_counts": booking_counts,
        "busiest_route": busiest_route_data
    }


# 13. Release Stale Holds

@app.post("/operator/release-stale-holds")
def release_stale_holds(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("operator"))
):
    # Fixed project clock
    desk_now = "2026-12-01 09:00:00"

    # Calculate the 15-minute cutoff
    cutoff_time = datetime.strptime(
        desk_now,
        "%Y-%m-%d %H:%M:%S"
    )

    from datetime import timedelta

    cutoff_time = (
        cutoff_time - timedelta(minutes=15)
    ).strftime("%Y-%m-%d %H:%M:%S")

    # Find held bookings older than 15 minutes
    stale_bookings = db.query(Booking).filter(
        Booking.status == "held",
        Booking.created_at < cutoff_time
    ).order_by(
        Booking.id
    ).all()

    # Collect released booking IDs
    booking_ids = []

    for booking in stale_bookings:
        booking.status = "cancelled"
        booking_ids.append(booking.id)

    # Save changes
    db.commit()

    return {
        "released": len(booking_ids),
        "booking_ids": booking_ids
    }


@app.get("/routes/{route_id}/timetable")
def get_combined_timetable(
    route_id: int,
    operator_a: str,
    operator_b: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("operator"))
):
    # Check whether the route exists
    route = db.query(Route).filter(
        Route.id == route_id
    ).first()

    if route is None:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    desk_now = "2026-12-01 09:00:00"

    # Get future trips for operator A
    trips_a = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.operator == operator_a,
        Trip.departure_at >= desk_now
    ).order_by(Trip.departure_at).all()

    # Get future trips for operator B
    trips_b = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.operator == operator_b,
        Trip.departure_at >= desk_now
    ).order_by(Trip.departure_at).all()

    # Convert SQLAlchemy objects into dictionaries
    list_a = [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at
        }
        for trip in trips_a
    ]

    list_b = [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at
        }
        for trip in trips_b
    ]

    # Merge both sorted lists
    combined = merge_sorted(
        list_a,
        list_b,
        key=lambda trip: trip["departure_at"]
    )

    return combined


@app.post("/ai/search")
def ai_search(
    request: AISearchRequest,
    db: Session = Depends(get_db)
):
    # Convert the traveller's sentence into structured filters
    try:
        parsed = extract_trip_query(request.query)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI search could not understand the request"
        )

    # Start with future trips
    query = db.query(Trip).join(Route).filter(
        Trip.departure_at >= "2026-12-01 09:00:00"
    )

    # Apply origin filter
    if parsed.origin:
        query = query.filter(
            func.lower(Route.origin) == parsed.origin.lower()
        )

    # Apply destination filter
    if parsed.destination:
        query = query.filter(
            func.lower(Route.destination) == parsed.destination.lower()
        )

    # Apply maximum fare filter
    if parsed.max_fare_inr is not None:
        query = query.filter(
            Trip.fare_inr <= parsed.max_fare_inr
        )

    # Apply bus type filter
    if parsed.bus_type:
        query = query.filter(
            func.lower(Trip.bus_type) == parsed.bus_type.lower()
        )

    # Count all matching trips
    total = query.count()

    # Get first five trips, sorted by ID
    trips = query.order_by(Trip.id).limit(5).all()

    results = []

    for trip in trips:
        occupied_seats = (
            db.query(func.coalesce(func.sum(Booking.seats), 0))
            .filter(
                Booking.trip_id == trip.id,
                Booking.status.in_([
                    "held",
                    "confirmed",
                    "boarded",
                    "completed"
                ])
            )
            .scalar()
        )

        seats_left = trip.total_seats - occupied_seats

        results.append({
            "id": trip.id,
            "origin": trip.route.origin,
            "destination": trip.route.destination,
            "operator": trip.operator,
            "departure_at": trip.departure_at,
            "bus_type": trip.bus_type,
            "fare_inr": trip.fare_inr,
            "seats_left": seats_left
        })

    return {
        "parsed": parsed.model_dump(),
        "total": total,
        "trips": results
    }

@app.get("/advisories/search")
def search_advisories(
    q: str,
    top_k: int = 5
):
    if len(q.strip()) < 3:
        raise HTTPException(
            status_code=422,
            detail="Search query must contain at least 3 characters"
        )

    if top_k < 1 or top_k > 8:
        raise HTTPException(
            status_code=422,
            detail="top_k must be between 1 and 8"
        )

    query_vector = mock_embed(q)

    results = []

    for advisory in ADVISORIES:
        advisory_vector = mock_embed(advisory["text"])

        score = cosine_similarity(
            query_vector,
            advisory_vector
        )

        results.append({
            "id": advisory["id"],
            "text": advisory["text"],
            "score": round(score, 4)
        })

    results.sort(
        key=lambda item: (-item["score"], item["id"])
    )

    return {
        "query": q,
        "results": results[:top_k]
    }

@app.get("/advisories/search")
def search_advisories(
    q: str = Query(..., min_length=3),
    top_k: int = Query(3, ge=1, le=8)
):
    query_vector = mock_embed(q)

    results = []

    for advisory in ADVISORIES:
        advisory_text = (
            advisory["title"] + " " + advisory["text"]
        )

        advisory_vector = mock_embed(advisory_text)

        score = cosine_similarity(
            query_vector,
            advisory_vector
        )

        results.append({
            "id": advisory["id"],
            "title": advisory["title"],
            "score": round(score, 4)
        })

    results.sort(
        key=lambda item: (-item["score"], item["id"])
    )

    return results[:top_k]