"""Pydantic schemas for brand administration, direct WhatsApp links, and chat simulation."""

from html import escape
import re
from pydantic import BaseModel, Field, field_validator


def normalize_phone_digits(raw_number: str) -> str:
    """Strip non-digits so wa.me links use clean international digits."""
    digits = re.sub(r"\D", "", raw_number)
    if len(digits) < 7 or len(digits) > 15:
        raise ValueError("whatsapp_display_number must contain between 7 and 15 digits")
    return digits


def build_wa_link(display_number: str) -> str:
    """Build the direct WhatsApp bot URL suitable for sharing in emails."""
    return f"https://wa.me/{normalize_phone_digits(display_number)}"


def build_email_html_snippet(brand_name: str, wa_link: str) -> str:
    """Generate a ready-to-paste HTML button/link for email campaigns."""
    safe_name = escape(brand_name)
    safe_url = escape(wa_link, quote=True)
    return (
        f'<a href="{safe_url}" '
        f'style="display:inline-block;padding:12px 20px;background:#25D366;color:#ffffff;'
        f'text-decoration:none;border-radius:6px;font-family:Arial,sans-serif;font-weight:bold;">'
        f"Chat with {safe_name} on WhatsApp</a>"
    )


class BrandCreate(BaseModel):
    """Payload to register a new isolated brand bot."""

    slug: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-z0-9-]+$")
    name: str = Field(..., min_length=2, max_length=120)
    whatsapp_phone_number_id: str = Field(..., min_length=3, max_length=64)
    whatsapp_display_number: str = Field(..., min_length=7, max_length=32)
    whatsapp_access_token: str | None = None
    greeting_text: str = Field(..., min_length=1)
    offers_text: str = Field(..., min_length=1)

    @field_validator("whatsapp_display_number")
    @classmethod
    def _clean_number(cls, value: str) -> str:
        return normalize_phone_digits(value)


class BrandOut(BaseModel):
    """Public brand summary including its direct WhatsApp bot link for emails."""

    id: int
    slug: str
    name: str
    whatsapp_phone_number_id: str
    whatsapp_display_number: str
    wa_link: str
    email_html_snippet: str


class EmailLinkOut(BaseModel):
    """Direct bot link and email-ready HTML snippet for a brand."""

    brand_slug: str
    brand_name: str
    whatsapp_display_number: str
    wa_link: str
    email_html_snippet: str


class VehicleCreate(BaseModel):
    """Payload to add a vehicle to a specific brand."""

    code: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-z0-9_-]+$")
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=64)
    price_range: str = Field(..., min_length=2, max_length=64)
    highlights: str = Field(..., min_length=2)


class BrandDocCreate(BaseModel):
    """Payload to add a knowledge-base document to a specific brand."""

    title: str = Field(..., min_length=2, max_length=160)
    content: str = Field(..., min_length=5)


class SimulateChatRequest(BaseModel):
    """Local simulation request for testing a brand's WhatsApp bot without Meta."""

    brand_slug: str = Field(..., min_length=2, max_length=64)
    user_phone: str = Field(default="919999999999", min_length=5, max_length=32)
    message: str = Field(..., min_length=1)
    interactive_id: str | None = None
