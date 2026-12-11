from security import hash_password, verify_password

password = "SeatDesk@2026"

hashed = hash_password(password)

print("Password:", password)
print("Hashed password:", hashed)

print(
    "Correct password:",
    verify_password(password, hashed)
)

print(
    "Wrong password:",
    verify_password("WrongPassword", hashed)
)