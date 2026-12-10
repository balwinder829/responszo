import os
import bcrypt
from dotenv import find_dotenv, load_dotenv
from db import users_collection

load_dotenv(find_dotenv())

email = os.getenv("ADMIN_EMAIL")
password = os.getenv("ADMIN_PASSWORD")

if not email or not password:
    raise ValueError("ADMIN_EMAIL and ADMIN_PASSWORD must be set in .env")

if users_collection.find_one({"email": email}):
    print(f"User already exists: {email}")
else:
    hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    users_collection.insert_one({
        "email": email,
        "password": hashed_password,
    })
    print(f"User created: {email}")
