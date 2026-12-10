"""SQLite connection management and schema initialization."""

from collections.abc import Generator
import sqlite3

from app.config import get_settings

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS brands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    whatsapp_phone_number_id TEXT NOT NULL UNIQUE,
    whatsapp_display_number TEXT NOT NULL UNIQUE,
    whatsapp_access_token TEXT,
    greeting_text TEXT NOT NULL,
    offers_text TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price_range TEXT NOT NULL,
    highlights TEXT NOT NULL,
    UNIQUE(brand_id, code)
);
CREATE INDEX IF NOT EXISTS ix_vehicles_brand_id ON vehicles(brand_id);

CREATE TABLE IF NOT EXISTS brand_docs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_brand_docs_brand_id ON brand_docs(brand_id);

CREATE TABLE IF NOT EXISTS chat_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    user_phone TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'menu',
    pending_model_name TEXT,
    pending_customer_name TEXT,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(brand_id, user_phone)
);
CREATE INDEX IF NOT EXISTS ix_chat_sessions_brand_id ON chat_sessions(brand_id);

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    user_phone TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    city TEXT NOT NULL,
    interested_model TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_leads_brand_id ON leads(brand_id);
"""


def open_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection configured with Row factory and foreign keys."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    """Create database tables and indexes if they do not exist."""
    conn = open_connection(db_path)
    try:
        conn.executescript(_SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Yield a scoped SQLite connection per FastAPI request."""
    conn = open_connection(get_settings().database_path)
    try:
        yield conn
    finally:
        conn.close()
