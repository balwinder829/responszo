"""Meta WhatsApp Cloud API payload builders and async HTTP sender."""

import logging
import httpx

from app.config import get_settings
from app.models import Brand

logger = logging.getLogger(__name__)


def build_text_payload(to_phone: str, body: str) -> dict:
    """Construct a standard WhatsApp text message payload."""
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "text",
        "text": {"preview_url": False, "body": body},
    }


def build_buttons_payload(to_phone: str, body: str, buttons: list[tuple[str, str]]) -> dict:
    """Construct a WhatsApp interactive reply-button payload (max 3 buttons)."""
    formatted_buttons = [
        {"type": "reply", "reply": {"id": btn_id, "title": title[:20]}}
        for btn_id, title in buttons[:3]
    ]
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body},
            "action": {"buttons": formatted_buttons},
        },
    }


def build_list_payload(
    to_phone: str,
    body: str,
    button_label: str,
    section_title: str,
    rows: list[tuple[str, str, str]],
) -> dict:
    """Construct a WhatsApp interactive list message payload (max 10 rows)."""
    formatted_rows = [
        {"id": row_id, "title": title[:24], "description": desc[:72]}
        for row_id, title, desc in rows[:10]
    ]
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": body},
            "action": {
                "button": button_label[:20],
                "sections": [{"title": section_title[:24], "rows": formatted_rows}],
            },
        },
    }


async def send_whatsapp_message(brand: Brand, payload: dict) -> bool:
    """Send a WhatsApp Cloud API message using the brand's own phone_number_id."""
    settings = get_settings()
    token = brand.whatsapp_access_token or settings.meta_access_token
    if not token:
        logger.info("META_ACCESS_TOKEN not configured; skipping live send for brand=%s", brand.slug)
        return False

    url = f"https://graph.facebook.com/{settings.meta_api_version}/{brand.whatsapp_phone_number_id}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, json=payload, headers=headers)
        if response.status_code >= 400:
            logger.error("Meta API error (%s) for brand=%s: %s", response.status_code, brand.slug, response.text)
            return False
    return True
