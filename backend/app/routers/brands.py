"""Brand management, direct email wa.me link generation, catalog ingestion, and local simulation."""

import sqlite3
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.models import Brand
from app.schemas import (
    BrandCreate,
    BrandDocCreate,
    BrandOut,
    EmailLinkOut,
    SimulateChatRequest,
    VehicleCreate,
    build_email_html_snippet,
    build_wa_link,
)
from app.services.brand_resolver import resolve_brand_by_slug
from app.services.menu_engine import process_brand_message

router = APIRouter(tags=["Brands & Simulation"])


def _to_brand_out(brand: Brand) -> BrandOut:
    wa_link = build_wa_link(brand.whatsapp_display_number)
    return BrandOut(
        id=brand.id,
        slug=brand.slug,
        name=brand.name,
        whatsapp_phone_number_id=brand.whatsapp_phone_number_id,
        whatsapp_display_number=brand.whatsapp_display_number,
        wa_link=wa_link,
        email_html_snippet=build_email_html_snippet(brand.name, wa_link),
    )


def _require_brand(conn: sqlite3.Connection, slug: str) -> Brand:
    brand = resolve_brand_by_slug(conn, slug)
    if brand is None:
        raise HTTPException(status_code=404, detail=f"Brand '{slug}' not found")
    return brand


@router.get("/brands", response_model=list[BrandOut])
def list_brands(conn: sqlite3.Connection = Depends(get_db)) -> list[BrandOut]:
    """List all configured brand bots with their direct wa.me email links."""
    rows = conn.execute("SELECT * FROM brands ORDER BY id").fetchall()
    return [_to_brand_out(Brand.from_row(r)) for r in rows]


@router.get("/brands/{slug}/email-link", response_model=EmailLinkOut)
def get_brand_email_link(slug: str, conn: sqlite3.Connection = Depends(get_db)) -> EmailLinkOut:
    """Return the direct WhatsApp link and HTML snippet to paste into customer emails."""
    brand = _require_brand(conn, slug)
    wa_link = build_wa_link(brand.whatsapp_display_number)
    return EmailLinkOut(
        brand_slug=brand.slug,
        brand_name=brand.name,
        whatsapp_display_number=brand.whatsapp_display_number,
        wa_link=wa_link,
        email_html_snippet=build_email_html_snippet(brand.name, wa_link),
    )


@router.post("/brands", response_model=BrandOut, status_code=201)
def create_brand(payload: BrandCreate, conn: sqlite3.Connection = Depends(get_db)) -> BrandOut:
    """Register a new isolated brand bot with its own WhatsApp number."""
    conflict = conn.execute(
        """
        SELECT id FROM brands
        WHERE slug = ? OR whatsapp_phone_number_id = ? OR whatsapp_display_number = ?
        """,
        (payload.slug, payload.whatsapp_phone_number_id, payload.whatsapp_display_number),
    ).fetchone()
    if conflict is not None:
        raise HTTPException(
            status_code=409,
            detail="A brand with that slug, phone_number_id, or display_number already exists",
        )

    cur = conn.execute(
        """
        INSERT INTO brands (
            slug, name, whatsapp_phone_number_id, whatsapp_display_number,
            whatsapp_access_token, greeting_text, offers_text
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.slug,
            payload.name,
            payload.whatsapp_phone_number_id,
            payload.whatsapp_display_number,
            payload.whatsapp_access_token,
            payload.greeting_text,
            payload.offers_text,
        ),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM brands WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _to_brand_out(Brand.from_row(row))


@router.post("/brands/{slug}/vehicles", status_code=201)
def add_vehicle(slug: str, payload: VehicleCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """Add a vehicle exclusively to one brand's catalog."""
    brand = _require_brand(conn, slug)
    existing = conn.execute(
        "SELECT id FROM vehicles WHERE brand_id = ? AND code = ?",
        (brand.id, payload.code),
    ).fetchone()
    if existing is not None:
        raise HTTPException(status_code=409, detail=f"Vehicle '{payload.code}' already exists for {brand.name}")

    cur = conn.execute(
        """
        INSERT INTO vehicles (brand_id, code, name, category, price_range, highlights)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (brand.id, payload.code, payload.name, payload.category, payload.price_range, payload.highlights),
    )
    conn.commit()
    return {"id": cur.lastrowid, "brand_slug": brand.slug, "code": payload.code, "name": payload.name}


@router.post("/brands/{slug}/docs", status_code=201)
def add_brand_doc(slug: str, payload: BrandDocCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """Add a knowledge-base document exclusively to one brand's RAG store."""
    brand = _require_brand(conn, slug)
    cur = conn.execute(
        "INSERT INTO brand_docs (brand_id, title, content) VALUES (?, ?, ?)",
        (brand.id, payload.title, payload.content),
    )
    conn.commit()
    return {"id": cur.lastrowid, "brand_slug": brand.slug, "title": payload.title}


@router.get("/brands/{slug}/leads")
def list_brand_leads(slug: str, conn: sqlite3.Connection = Depends(get_db)) -> list[dict]:
    """List test-drive leads strictly belonging to one brand."""
    brand = _require_brand(conn, slug)
    rows = conn.execute(
        "SELECT id, user_phone, customer_name, city, interested_model FROM leads WHERE brand_id = ? ORDER BY id DESC",
        (brand.id,),
    ).fetchall()
    return [dict(row) for row in rows]


from pydantic import BaseModel
from app.services.whatsapp_client import send_whatsapp_message


class SendTemplateRequest(BaseModel):
    to_phone: str
    template_name: str = "hello_world"
    language_code: str = "en_US"


@router.post("/brands/{slug}/send-template")
async def send_template_to_customer(
    slug: str,
    payload: SendTemplateRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Send an approved WhatsApp template message to initiate chat with a customer."""
    brand = _require_brand(conn, slug)
    wa_payload = {
        "messaging_product": "whatsapp",
        "to": payload.to_phone.strip(),
        "type": "template",
        "template": {
            "name": payload.template_name.strip(),
            "language": {"code": payload.language_code.strip()},
        },
    }
    sent = await send_whatsapp_message(brand, wa_payload)
    return {"status": "sent" if sent else "failed", "to": payload.to_phone, "template": payload.template_name}


@router.post("/simulate/chat")
async def simulate_chat(payload: SimulateChatRequest, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """Simulate an incoming WhatsApp message for a given brand without hitting Meta."""
    brand = _require_brand(conn, payload.brand_slug)
    reply_payload = await process_brand_message(
        conn=conn,
        brand=brand,
        user_phone=payload.user_phone,
        text=payload.message,
        interactive_id=payload.interactive_id,
    )
    return {
        "brand": brand.slug,
        "wa_link": build_wa_link(brand.whatsapp_display_number),
        "whatsapp_reply": reply_payload,
    }
