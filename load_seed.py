
import bcrypt

from db import Base, engine, SessionLocal
from models import User, Route, Trip, Booking, Ledger
import seed_data


def load():
    # 1. Recreate all database tables
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    # 2. Get the supplied seed data
    data = seed_data.build()

    db = SessionLocal()

    try:
        # 3. Insert users with hashed passwords
        users = [
            User(
                id=user["id"],
                email=user["email"],
                password_hash=bcrypt.hashpw(
                    data["demo_password"].encode("utf-8"),
                    bcrypt.gensalt()
                ).decode("utf-8"),
                full_name=user["full_name"],
                role=user["role"]
            )
            for user in data["users"]
        ]

        db.add_all(users)
        db.flush()

        # 4. Insert routes
        routes = [
            Route(**route)
            for route in data["routes"]
        ]

        db.add_all(routes)
        db.flush()

        # 5. Insert trips
        trips = [
            Trip(**trip)
            for trip in data["trips"]
        ]

        db.add_all(trips)
        db.flush()

        # 6. Insert bookings
        bookings = [
            Booking(**booking)
            for booking in data["bookings"]
        ]

        db.add_all(bookings)
        db.flush()

        # 7. Insert ledger entries
        ledger_entries = [
            Ledger(**entry)
            for entry in data["ledger"]
        ]

        db.add_all(ledger_entries)

        # 8. Save everything
        db.commit()

        # 9. Print the required result
        print(
            f"loaded: users={len(users)} "
            f"routes={len(routes)} "
            f"trips={len(trips)} "
            f"bookings={len(bookings)} "
            f"ledger={len(ledger_entries)}"
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    load()
