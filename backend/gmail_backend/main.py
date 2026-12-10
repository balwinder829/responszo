import base64
import html
import os
import re
from email.utils import parseaddr
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
import bcrypt
from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from pydantic import BaseModel

from db import emails_collection, tokens_collection, users_collection

load_dotenv(find_dotenv())

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8001/api/gmail/callback")
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str


def build_oauth_flow() -> Flow:
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth credentials not set in .env")

    client_config = {
        "web": {
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [GOOGLE_REDIRECT_URI],
        }
    }
    return Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        redirect_uri=GOOGLE_REDIRECT_URI,
        autogenerate_code_verifier=False,
    )


@app.post("/api/register")
def register(payload: RegisterRequest):
    if users_collection.find_one({"email": payload.email}):
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    users_collection.insert_one({
        "email": payload.email,
        "password": hashed_password,
    })
    return {"message": "Registration successful", "email": payload.email}


@app.post("/api/login")
def login(payload: LoginRequest):
    user = users_collection.find_one({"email": payload.email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    stored_hash = user["password"].encode("utf-8")
    if not bcrypt.checkpw(payload.password.encode("utf-8"), stored_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {"message": "Login successful", "email": user["email"]}


@app.get("/api/gmail/auth-url")
def get_gmail_auth_url():
    flow = build_oauth_flow()
    auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
    return {"auth_url": auth_url}


@app.get("/api/gmail/callback")
def gmail_callback(code: str):
    flow = build_oauth_flow()
    flow.fetch_token(code=code)
    creds = flow.credentials

    tokens_collection.update_one(
        {"_id": "default_gmail"},
        {
            "$set": {
                "token": creds.token,
                "refresh_token": creds.refresh_token,
                "token_uri": creds.token_uri,
                "client_id": creds.client_id,
                "client_secret": creds.client_secret,
                "scopes": list(creds.scopes or SCOPES),
            }
        },
        upsert=True,
    )
    return RedirectResponse(url="http://localhost:5173/?gmail=connected")


def _find_part_text(payload: dict, mime_type: str) -> str:
    if "parts" in payload:
        for part in payload["parts"]:
            if part.get("mimeType") == mime_type and part.get("body", {}).get("data"):
                return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="ignore")
            nested = _find_part_text(part, mime_type)
            if nested:
                return nested
    if payload.get("mimeType") == mime_type and payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")
    return ""


def extract_body_text(payload: dict) -> str:
    plain = _find_part_text(payload, "text/plain")
    if plain:
        return plain
    raw_html = _find_part_text(payload, "text/html")
    if raw_html:
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<br\s*/?>|</p>|</div>|</tr>|</li>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
        return re.sub(r"[ \t]+", " ", text)
    return ""


def extract_phone(text: str) -> str:
    match = re.search(r"(\+?\d[\d\s\-().]{7,16}\d)", text)
    return match.group(1).strip() if match else ""


def parse_99acres_email(subject: str, body_text: str, date_str: str) -> dict:
    combined = f"{subject}\n{body_text}"

    bhk_match = re.search(r"\b(\d+\s*BHK)\b", combined, re.IGNORECASE)
    price_match = re.search(r"(Rs\.?\s*[\d.,]+\s*(?:Cr|Lac|Lakh|Crore)?)", combined, re.IGNORECASE)
    location_match = re.search(
        r"(?:Flat|Apartment|House|Villa|Plot)\s+in\s+[^\n,|]+",
        combined,
        re.IGNORECASE,
    )
    emails_found = re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", body_text)
    lead_email = next((e for e in emails_found if "99acres" not in e.lower()), "")
    phone = extract_phone(body_text)
    name = ""
    name_match = re.search(
        r"(?:Name|Buyer|Lead)\s*[:\-]\s*([A-Za-z][A-Za-z\s]{1,40})",
        body_text,
        re.IGNORECASE,
    )
    if name_match:
        name = name_match.group(1).strip()
    elif phone:
        before_phone = re.search(
            r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s*(?:[\r\n]+|\s+)" + re.escape(phone),
            body_text,
        )
        if before_phone:
            name = before_phone.group(1).strip()

    return {
        "name": name,
        "phone": phone,
        "lead_email": lead_email,
        "bhk": bhk_match.group(1).strip() if bhk_match else "",
        "location": location_match.group(0).strip() if location_match else "",
        "price": price_match.group(1).strip() if price_match else "",
        "date": date_str,
        "subject": subject,
        "body": body_text.strip(),
    }


def sync_99acres_emails() -> list:
    token_doc = tokens_collection.find_one({"_id": "default_gmail"})
    if not token_doc:
        return []

    creds = Credentials(
        token=token_doc["token"],
        refresh_token=token_doc.get("refresh_token"),
        token_uri=token_doc.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=token_doc.get("scopes", SCOPES),
    )

    if creds.expired and creds.refresh_token:
        creds.refresh(GoogleRequest())
        tokens_collection.update_one(
            {"_id": "default_gmail"},
            {"$set": {"token": creds.token}},
        )

    service = build("gmail", "v1", credentials=creds)
    results = service.users().messages().list(
        userId="me",
        q="99acres.com",
        maxResults=20,
    ).execute()
    messages = results.get("messages", [])

    extracted = []
    for msg in messages:
        detail = service.users().messages().get(
            userId="me",
            id=msg["id"],
            format="full",
        ).execute()

        payload = detail.get("payload", {})
        headers = {h["name"]: h["value"] for h in payload.get("headers", [])}
        body_text = extract_body_text(payload) or detail.get("snippet", "")
        parsed = parse_99acres_email(
            headers.get("Subject", "(No Subject)"),
            body_text,
            headers.get("Date", ""),
        )

        email_doc = {"gmail_id": msg["id"], **parsed}
        emails_collection.update_one({"gmail_id": msg["id"]}, {"$set": email_doc}, upsert=True)
        extracted.append(email_doc)

    return extracted


@app.post("/api/gmail/extract")
def extract_gmail_emails():
    if not tokens_collection.find_one({"_id": "default_gmail"}):
        raise HTTPException(status_code=400, detail="Gmail is not connected yet")
    extracted = sync_99acres_emails()
    return {"count": len(extracted), "emails": extracted}


@app.get("/api/gmail/emails")
def list_extracted_emails():
    emails = list(emails_collection.find({}, {"_id": 0}))
    return {"emails": emails}
