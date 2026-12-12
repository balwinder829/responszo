"""Hybrid WhatsApp interactive menu + brand-isolated AI Q&A state machine."""

import sqlite3

from app.models import Brand, ChatSession, Vehicle
from app.services.rag_engine import answer_brand_question
from app.services.whatsapp_client import (
    build_buttons_payload,
    build_list_payload,
    build_text_payload,
)

_GREETING_KEYWORDS = {"hi", "hello", "hey", "menu", "start", "help", "cancel"}


def _get_or_create_session(conn: sqlite3.Connection, brand: Brand, user_phone: str) -> ChatSession:
    row = conn.execute(
        "SELECT * FROM chat_sessions WHERE brand_id = ? AND user_phone = ?",
        (brand.id, user_phone),
    ).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO chat_sessions (brand_id, user_phone, state) VALUES (?, ?, 'menu')",
            (brand.id, user_phone),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM chat_sessions WHERE brand_id = ? AND user_phone = ?",
            (brand.id, user_phone),
        ).fetchone()
    return ChatSession.from_row(row)


def _save_session(conn: sqlite3.Connection, session: ChatSession) -> None:
    conn.execute(
        """
        UPDATE chat_sessions
        SET state = ?, pending_model_name = ?, pending_customer_name = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (session.state, session.pending_model_name, session.pending_customer_name, session.id),
    )
    conn.commit()


def _main_menu_payload(brand: Brand, user_phone: str) -> dict:
    return build_buttons_payload(
        to_phone=user_phone,
        body=f"{brand.greeting_text}\n\nYou can also type any question about {brand.name}.",
        buttons=[
            ("action:models", "Browse Properties"),
            ("action:offers", "Offers & Pricing"),
            ("action:test_drive", "Book Site Visit"),
        ],
    )


def _models_list_payload(
    conn: sqlite3.Connection,
    brand: Brand,
    user_phone: str,
    category: str | None = None,
) -> dict:
    if category is None:
        cat_rows = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM vehicles WHERE brand_id = ? GROUP BY category ORDER BY MIN(id)",
            (brand.id,),
        ).fetchall()
        if not cat_rows:
            return build_text_payload(user_phone, f"No properties are currently listed for {brand.name}.")
        if len(cat_rows) > 1:
            rows = [
                (f"category:{r['category']}", r["category"], f"{r['cnt']} listings available")
                for r in cat_rows
            ]
            return build_list_payload(
                to_phone=user_phone,
                body=f"Choose a {brand.name} property category:",
                button_label="View Categories",
                section_title="Property Types",
                rows=rows,
            )
        category = cat_rows[0]["category"]

    rows_db = conn.execute(
        "SELECT * FROM vehicles WHERE brand_id = ? AND category = ? ORDER BY id LIMIT 10",
        (brand.id, category),
    ).fetchall()
    vehicles = [Vehicle.from_row(r) for r in rows_db]
    if not vehicles:
        return build_text_payload(user_phone, f"No {category} properties are currently listed for {brand.name}.")

    rows = [
        (f"vehicle:{v.code}", v.name, f"{v.category} | {v.price_range}")
        for v in vehicles
    ]
    return build_list_payload(
        to_phone=user_phone,
        body=f"Top {category} properties in {brand.name}:",
        button_label="View Properties",
        section_title=f"{category} Listings",
        rows=rows,
    )


def _find_vehicle(conn: sqlite3.Connection, brand_id: int, code: str) -> Vehicle | None:
    row = conn.execute(
        "SELECT * FROM vehicles WHERE brand_id = ? AND code = ?",
        (brand_id, code),
    ).fetchone()
    return Vehicle.from_row(row) if row else None


def _handle_lead_capture(
    conn: sqlite3.Connection,
    brand: Brand,
    session: ChatSession,
    user_phone: str,
    text: str,
) -> dict:
    cleaned = text.strip()
    if session.state == "awaiting_name":
        session.pending_customer_name = cleaned
        session.state = "awaiting_city" if session.pending_model_name else "awaiting_model"
        _save_session(conn, session)
        if session.state == "awaiting_city":
            return build_text_payload(
                user_phone,
                f"Thanks {cleaned}! Which city are you looking to book the {session.pending_model_name} test drive in?",
            )
        return build_text_payload(
            user_phone,
            f"Thanks {cleaned}! Which {brand.name} model would you like to test drive?",
        )

    if session.state == "awaiting_model":
        session.pending_model_name = cleaned
        session.state = "awaiting_city"
        _save_session(conn, session)
        return build_text_payload(user_phone, f"Got it ({cleaned}). Which city are you located in?")

    interested_model = session.pending_model_name or f"{brand.name} Model"
    customer_name = session.pending_customer_name or "Customer"
    conn.execute(
        """
        INSERT INTO leads (brand_id, user_phone, customer_name, city, interested_model)
        VALUES (?, ?, ?, ?, ?)
        """,
        (brand.id, user_phone, customer_name, cleaned, interested_model),
    )
    session.state = "menu"
    session.pending_customer_name = None
    session.pending_model_name = None
    _save_session(conn, session)

    return build_buttons_payload(
        to_phone=user_phone,
        body=(
            f"Your {brand.name} test drive request is confirmed!\n"
            f"Model: {interested_model}\n"
            f"City: {cleaned}\n"
            f"Our {brand.name} team will reach out shortly."
        ),
        buttons=[
            ("action:models", "Browse Models"),
            ("action:menu", "Main Menu"),
        ],
    )


async def process_brand_message(
    conn: sqlite3.Connection,
    brand: Brand,
    user_phone: str,
    text: str,
    interactive_id: str | None = None,
) -> dict:
    """Handle an incoming message strictly inside the resolved brand's scope."""
    session = _get_or_create_session(conn, brand, user_phone)
    normalized = text.strip().lower()

    if interactive_id == "action:menu" or normalized in _GREETING_KEYWORDS:
        session.state = "menu"
        session.pending_customer_name = None
        session.pending_model_name = None
        _save_session(conn, session)
        return _main_menu_payload(brand, user_phone)

    if interactive_id == "action:models":
        session.state = "menu"
        _save_session(conn, session)
        return _models_list_payload(conn, brand, user_phone)

    if interactive_id and interactive_id.startswith("category:"):
        category = interactive_id.split(":", 1)[1]
        session.state = "menu"
        _save_session(conn, session)
        return _models_list_payload(conn, brand, user_phone, category=category)

    if interactive_id == "action:offers":
        session.state = "menu"
        _save_session(conn, session)
        return build_buttons_payload(
            to_phone=user_phone,
            body=brand.offers_text,
            buttons=[
                ("action:models", "Browse Properties"),
                ("action:test_drive", "Book Site Visit"),
                ("action:menu", "Main Menu"),
            ],
        )

    if interactive_id and interactive_id.startswith("vehicle:"):
        code = interactive_id.split(":", 1)[1]
        vehicle = _find_vehicle(conn, brand.id, code)
        if vehicle is None:
            return build_text_payload(user_phone, f"That model was not found in {brand.name}'s catalog.")
        detail_lines = []
        for part in vehicle.highlights.split("|"):
            item = part.strip()
            if not item:
                continue
            if ":" in item:
                label, val = item.split(":", 1)
                detail_lines.append(f"*{label.strip()}:* {val.strip()}")
            else:
                detail_lines.append(item)
        formatted_highlights = "\n".join(detail_lines)
        return build_buttons_payload(
            to_phone=user_phone,
            body=(
                f"*{vehicle.name}* ({vehicle.category})\n"
                f"*Price:* {vehicle.price_range}\n\n"
                f"{formatted_highlights}"
            ),
            buttons=[
                (f"book:{vehicle.code}", "Book Site Visit"),
                ("action:models", "All Categories"),
                ("action:menu", "Main Menu"),
            ],
        )

    if interactive_id == "action:test_drive" or (interactive_id and interactive_id.startswith("book:")):
        selected_model = None
        if interactive_id and interactive_id.startswith("book:"):
            code = interactive_id.split(":", 1)[1]
            vehicle = _find_vehicle(conn, brand.id, code)
            if vehicle:
                selected_model = vehicle.name
        session.state = "awaiting_name"
        session.pending_model_name = selected_model
        session.pending_customer_name = None
        _save_session(conn, session)
        return build_text_payload(
            user_phone,
            f"Great! Let's book your {brand.name} site visit. Please reply with your full name (or type 'cancel').",
        )

    if session.state in {"awaiting_name", "awaiting_model", "awaiting_city"}:
        return _handle_lead_capture(conn, brand, session, user_phone, text)

    ai_answer = await answer_brand_question(conn, brand, text)
    return build_buttons_payload(
        to_phone=user_phone,
        body=ai_answer,
        buttons=[
            ("action:models", "Browse Models"),
            ("action:test_drive", "Book Test Drive"),
            ("action:menu", "Main Menu"),
        ],
    )
