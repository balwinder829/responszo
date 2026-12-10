"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.config import get_settings
from app.database import init_db, open_connection
from app.routers import brands, ui, webhook
# from app.seed import seed_initial_brands


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables and seed starter brands on startup."""
    db_path = get_settings().database_path
    init_db(db_path)
    # conn = open_connection(db_path)
    # try:
    #     seed_initial_brands(conn)
    # finally:
    #     conn.close()
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(ui.router)
app.include_router(webhook.router)
app.include_router(brands.router)


@app.get("/health")
def health() -> dict:
    """Simple healthcheck endpoint."""
    return {"status": "ok"}
