import os
import certifi
from dotenv import find_dotenv, load_dotenv
from pymongo import MongoClient

load_dotenv(find_dotenv())

MONGO_URI = os.getenv("MONGO_URI") or os.getenv("MONGODB_URI")
DB_NAME = os.getenv("DB_NAME", "responszo_gmail")

if not MONGO_URI:
    raise ValueError("MONGO_URI or MONGODB_URI is not set in .env")

client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
db = client[DB_NAME]
users_collection = db["users"]
tokens_collection = db["gmail_tokens"]
emails_collection = db["emails"]
payments_collection = db["payments"]
