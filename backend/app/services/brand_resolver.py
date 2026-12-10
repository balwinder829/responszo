"""Strict brand resolution from Meta Cloud API phone_number_id."""

import sqlite3

from app.models import Brand


def resolve_brand_by_phone_number_id(conn: sqlite3.Connection, phone_number_id: str) -> Brand | None:
    """Resolve the tenant Brand exclusively via Meta's metadata.phone_number_id."""
    row = conn.execute(
        "SELECT * FROM brands WHERE whatsapp_phone_number_id = ?",
        (phone_number_id,),
    ).fetchone()
    return Brand.from_row(row) if row else None


def resolve_brand_by_slug(conn: sqlite3.Connection, slug: str) -> Brand | None:
    """Resolve a Brand by its URL slug (used for admin endpoints & local simulation)."""
    row = conn.execute(
        "SELECT * FROM brands WHERE slug = ?",
        (slug.lower().strip(),),
    ).fetchone()
    return Brand.from_row(row) if row else None
