import hashlib

password = "Admin@123"

hashed = hashlib.sha256(password.encode()).hexdigest()

print(hashed)