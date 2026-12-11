
from SeatDesk.inspect_seed import build

data = build()

print("Available keys:")
print(data.keys())

print("\nDemo password:")
print(data["demo_password"])

print("\nFirst user:")
print(data["users"][0])

print("\nFirst route:")
print(data["routes"][0])

print("\nFirst trip:")
print(data["trips"][0])

print("\nFirst booking:")
print(data["bookings"][0])

print("\nFirst ledger entry:")
print(data["ledger"][0])

print("\nRecord counts:")
for key in ["users", "routes", "trips", "bookings", "ledger"]:
    print(key, len(data[key]))
