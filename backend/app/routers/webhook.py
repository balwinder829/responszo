"""Meta WhatsApp Cloud API webhook verification and event receiver."""

import sqlite3
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.database import get_db
from app.services.webhook_handler import handle_meta_webhook

router = APIRouter(tags=["Meta Webhook"])


@router.get("/webhook")
def verify_webhook(
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
) -> PlainTextResponse:
    """Meta Cloud API webhook verification challenge."""
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_verify_token:
        return PlainTextResponse(content=hub_challenge)
    raise HTTPException(status_code=403, detail="Invalid verify token")


@router.post("/webhook")
async def receive_webhook(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """Receive incoming WhatsApp messages and route strictly by phone_number_id."""
    payload = await request.json()
    dispatched = await handle_meta_webhook(conn, payload)
    return {"status": "ok", "processed": len(dispatched)}
