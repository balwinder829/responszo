"""Parses Meta WhatsApp Cloud API webhook events and dispatches brand-isolated replies."""

import logging
import sqlite3

from app.services.brand_resolver import resolve_brand_by_phone_number_id
from app.services.menu_engine import process_brand_message
from app.services.whatsapp_client import send_whatsapp_message

logger = logging.getLogger(__name__)


def _extract_message_content(msg: dict) -> tuple[str, str | None]:
    """Extract plain text and optional interactive button/list reply ID."""
    msg_type = msg.get("type")
    if msg_type == "text":
        return msg.get("text", {}).get("body", ""), None

    if msg_type == "interactive":
        interactive = msg.get("interactive", {})
        if interactive.get("type") == "button_reply":
            reply = interactive.get("button_reply", {})
            return reply.get("title", ""), reply.get("id")
        if interactive.get("type") == "list_reply":
            reply = interactive.get("list_reply", {})
            return reply.get("title", ""), reply.get("id")

    return "", None


async def handle_meta_webhook(conn: sqlite3.Connection, payload: dict) -> list[dict]:
    """Process all incoming messages in a Meta webhook event and send replies."""
    dispatched_replies: list[dict] = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            metadata = value.get("metadata", {})
            phone_number_id = metadata.get("phone_number_id")
            if not phone_number_id:
                continue

            brand = resolve_brand_by_phone_number_id(conn, phone_number_id)
            if brand is None:
                logger.warning("Ignoring webhook for unregistered phone_number_id=%s", phone_number_id)
                continue

            for msg in value.get("messages", []):
                user_phone = msg.get("from")
                if not user_phone:
                    continue

                text, interactive_id = _extract_message_content(msg)
                if not text and not interactive_id:
                    continue

                reply_payload = await process_brand_message(
                    conn=conn,
                    brand=brand,
                    user_phone=user_phone,
                    text=text,
                    interactive_id=interactive_id,
                )
                await send_whatsapp_message(brand, reply_payload)
                dispatched_replies.append({"brand": brand.slug, "payload": reply_payload})

    return dispatched_replies
