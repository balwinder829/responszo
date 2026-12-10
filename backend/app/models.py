"""Typed domain models for brand-isolated WhatsApp bots."""

from dataclasses import dataclass
import sqlite3


@dataclass(slots=True)
class Brand:
    """Represents one isolated brand bot with its own WhatsApp number & credentials."""

    id: int
    slug: str
    name: str
    whatsapp_phone_number_id: str
    whatsapp_display_number: str
    whatsapp_access_token: str | None
    greeting_text: str
    offers_text: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Brand":
        return cls(
            id=row["id"],
            slug=row["slug"],
            name=row["name"],
            whatsapp_phone_number_id=row["whatsapp_phone_number_id"],
            whatsapp_display_number=row["whatsapp_display_number"],
            whatsapp_access_token=row["whatsapp_access_token"],
            greeting_text=row["greeting_text"],
            offers_text=row["offers_text"],
        )


@dataclass(slots=True)
class Vehicle:
    """Brand-owned vehicle catalog item."""

    id: int
    brand_id: int
    code: str
    name: str
    category: str
    price_range: str
    highlights: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Vehicle":
        return cls(
            id=row["id"],
            brand_id=row["brand_id"],
            code=row["code"],
            name=row["name"],
            category=row["category"],
            price_range=row["price_range"],
            highlights=row["highlights"],
        )


@dataclass(slots=True)
class BrandDoc:
    """Brand-owned knowledge base document used for RAG Q&A."""

    id: int
    brand_id: int
    title: str
    content: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "BrandDoc":
        return cls(
            id=row["id"],
            brand_id=row["brand_id"],
            title=row["title"],
            content=row["content"],
        )


@dataclass(slots=True)
class ChatSession:
    """Conversation state scoped strictly to (brand_id, user_phone)."""

    id: int
    brand_id: int
    user_phone: str
    state: str
    pending_model_name: str | None
    pending_customer_name: str | None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "ChatSession":
        return cls(
            id=row["id"],
            brand_id=row["brand_id"],
            user_phone=row["user_phone"],
            state=row["state"],
            pending_model_name=row["pending_model_name"],
            pending_customer_name=row["pending_customer_name"],
        )


@dataclass(slots=True)
class Lead:
    """Test-drive or callback lead captured inside a specific brand bot."""

    id: int
    brand_id: int
    user_phone: str
    customer_name: str
    city: str
    interested_model: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Lead":
        return cls(
            id=row["id"],
            brand_id=row["brand_id"],
            user_phone=row["user_phone"],
            customer_name=row["customer_name"],
            city=row["city"],
            interested_model=row["interested_model"],
        )
