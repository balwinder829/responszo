from datetime import datetime, timedelta, timezone
import base64
import html
import os
import re
from email.utils import parseaddr
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
import bcrypt
import jwt
import stripe
from dotenv import find_dotenv, load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from pydantic import BaseModel

from db import emails_collection, payments_collection, tokens_collection, users_collection

load_dotenv(find_dotenv())

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "")
JWT_SECRET = os.getenv("JWT_SECRET", "")
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
GOOGLE_PUBSUB_TOPIC = os.getenv("GOOGLE_PUBSUB_TOPIC", "")
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", FRONTEND_URL).split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    name: str
    email: str
    phone: str
    password: str
    confirm_password: str


class PurchasePlanRequest(BaseModel):
    email: str
    plan_name: str
    plan_price: str


class StripeCheckoutRequest(BaseModel):
    email: str


class StripeVerifyRequest(BaseModel):
    session_id: str


def create_jwt(email: str) -> str:
    payload = {
        "sub": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def get_current_user(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    token = authorization.split(" ", 1)[1]
    try:
        decoded = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = users_collection.find_one({"email": decoded.get("sub")})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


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
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Full name is required")
    if not re.match(r"^[\w.+-]+@[\w-]+\.[\w.-]+$", payload.email.strip()):
        raise HTTPException(status_code=400, detail="Valid email address is required")
    if len(payload.phone.strip()) < 7:
        raise HTTPException(status_code=400, detail="Valid phone number is required")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    if users_collection.find_one({"email": payload.email.strip()}):
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    users_collection.insert_one({
        "name": payload.name.strip(),
        "email": payload.email.strip(),
        "phone": payload.phone.strip(),
        "password": hashed_password,
    })
    return {"message": "Registration successful", "email": payload.email.strip()}


@app.post("/api/login")
def login(payload: LoginRequest):
    if not payload.email.strip() or not payload.password:
        raise HTTPException(status_code=400, detail="Email and password are required")

    user = users_collection.find_one({"email": payload.email.strip()})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    stored_hash = user["password"].encode("utf-8")
    if not bcrypt.checkpw(payload.password.encode("utf-8"), stored_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {
        "message": "Login successful",
        "email": user["email"],
        "plan": user.get("plan"),
        "access_token": create_jwt(user["email"]),
    }


@app.post("/api/plan/purchase")
def purchase_plan(payload: PurchasePlanRequest):
    plan_data = {
        "name": payload.plan_name,
        "price": payload.plan_price,
        "status": "Active",
        "purchased_at": datetime.now(timezone.utc).strftime("%d %b %Y, %I:%M %p UTC"),
    }
    result = users_collection.update_one(
        {"email": payload.email},
        {"$set": {"plan": plan_data}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "message": "Plan purchased",
        "plan": plan_data,
        "access_token": create_jwt(payload.email),
    }


@app.post("/api/stripe/create-checkout-session")
def create_stripe_checkout_session(payload: StripeCheckoutRequest):
    if not STRIPE_SECRET_KEY:
        raise HTTPException(status_code=500, detail="STRIPE_SECRET_KEY is not set in .env")
    stripe.api_key = STRIPE_SECRET_KEY
    session = stripe.checkout.Session.create(
        mode="payment",
        customer_email=payload.email,
        line_items=[
            {
                "price_data": {
                    "currency": "inr",
                    "product_data": {"name": "Responszo Pro Plan (1 Month)"},
                    "unit_amount": 99900,
                },
                "quantity": 1,
            }
        ],
        success_url=f"{FRONTEND_URL}/?stripe_session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{FRONTEND_URL}/?payment=cancelled",
    )
    return {"checkout_url": session.url}


@app.post("/api/stripe/verify-session")
def verify_stripe_session(payload: StripeVerifyRequest):
    if not STRIPE_SECRET_KEY:
        raise HTTPException(status_code=500, detail="STRIPE_SECRET_KEY is not set in .env")
    stripe.api_key = STRIPE_SECRET_KEY
    session = stripe.checkout.Session.retrieve(payload.session_id)
    if session.payment_status != "paid":
        raise HTTPException(status_code=400, detail="Payment not completed")

    email = session.customer_email
    paid_at = datetime.now(timezone.utc).strftime("%d %b %Y, %I:%M %p UTC")
    plan_data = {
        "name": "Pro Plan",
        "price": "₹999/month",
        "status": "Active",
        "purchased_at": paid_at,
    }
    payments_collection.update_one(
        {"stripe_session_id": session.id},
        {
            "$set": {
                "email": email,
                "stripe_session_id": session.id,
                "payment_intent": session.payment_intent,
                "amount": (session.amount_total or 99900) / 100,
                "currency": (session.currency or "inr").upper(),
                "payment_status": session.payment_status,
                "plan_name": "Pro Plan",
                "paid_at": paid_at,
            }
        },
        upsert=True,
    )
    users_collection.update_one({"email": email}, {"$set": {"plan": plan_data}})
    return {
        "email": email,
        "plan": plan_data,
        "access_token": create_jwt(email),
    }


@app.get("/api/gmail/auth-url")
def get_gmail_auth_url(user: dict = Depends(get_current_user)):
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
    if GOOGLE_PUBSUB_TOPIC:
        try:
            service = build("gmail", "v1", credentials=creds)
            service.users().watch(
                userId="me",
                body={"topicName": GOOGLE_PUBSUB_TOPIC, "labelIds": ["INBOX"]},
            ).execute()
        except Exception as exc:
            print(f"Gmail watch error: {exc}")

    try:
        sync_99acres_emails()
    except Exception as exc:
        print(f"Initial sync error: {exc}")

    return RedirectResponse(url=f"{FRONTEND_URL}/?gmail=connected")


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

    property_type = "just listed" if "just listed" in combined.lower() else "inquiry"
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
        "property_type": property_type,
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
        if emails_collection.find_one({"gmail_id": msg["id"]}):
            continue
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


@app.post("/api/gmail/webhook")
def gmail_webhook(payload: dict):
    if "message" in payload:
        sync_99acres_emails()
    return {"status": "ok"}


@app.post("/api/gmail/extract")
def extract_gmail_emails(user: dict = Depends(get_current_user)):
    if not tokens_collection.find_one({"_id": "default_gmail"}):
        raise HTTPException(status_code=400, detail="Gmail is not connected yet")
    extracted = sync_99acres_emails()
    return {"count": len(extracted), "emails": extracted}


@app.get("/api/gmail/emails")
def list_extracted_emails(user: dict = Depends(get_current_user)):
    emails = list(emails_collection.find({}, {"_id": 0}))
    return {"emails": emails}
