"""Strictly brand-isolated retrieval and grounded Q&A engine."""

import re
import sqlite3

from app.models import Brand
from app.services.llm_client import generate_grounded_reply

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "have", "how", "in", "is", "it", "me", "of", "on", "or",
    "tell", "the", "this", "to", "what", "which", "with", "you", "your",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 1 and w not in _STOPWORDS}


def retrieve_brand_context(conn: sqlite3.Connection, brand: Brand, query: str, top_k: int = 3) -> list[str]:
    """Retrieve relevant snippets EXCLUSIVELY from rows where brand_id == brand.id."""
    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    candidates: list[tuple[int, str]] = []

    doc_rows = conn.execute(
        "SELECT title, content FROM brand_docs WHERE brand_id = ?",
        (brand.id,),
    ).fetchall()
    for doc in doc_rows:
        text = f"{doc['title']}: {doc['content']}"
        score = len(query_tokens & _tokenize(text))
        if score > 0:
            candidates.append((score, text))

    vehicle_rows = conn.execute(
        "SELECT name, category, price_range, highlights FROM vehicles WHERE brand_id = ?",
        (brand.id,),
    ).fetchall()
    for vehicle in vehicle_rows:
        text = (
            f"{vehicle['name']} ({vehicle['category']}) - Price: {vehicle['price_range']}. "
            f"Highlights: {vehicle['highlights']}"
        )
        score = len(query_tokens & _tokenize(text))
        if score > 0:
            candidates.append((score, text))

    candidates.sort(key=lambda item: item[0], reverse=True)
    return [text for _, text in candidates[:top_k]]


def _mentions_other_brand(conn: sqlite3.Connection, active_brand: Brand, query: str) -> str | None:
    """Return another registered brand's name if the query explicitly asks about it."""
    q_lower = query.lower()
    rows = conn.execute(
        "SELECT slug, name FROM brands WHERE id != ?",
        (active_brand.id,),
    ).fetchall()
    for row in rows:
        slug_pattern = rf"\b{re.escape(row['slug'].lower())}\b"
        name_pattern = rf"\b{re.escape(row['name'].lower())}\b"
        if re.search(slug_pattern, q_lower) or re.search(name_pattern, q_lower):
            return row["name"]
    return None


async def answer_brand_question(conn: sqlite3.Connection, brand: Brand, query: str) -> str:
    """Answer a free-text customer question using only that brand's knowledge base."""
    other_brand = _mentions_other_brand(conn, brand, query)
    if other_brand:
        return (
            f"I am the official {brand.name} assistant and can only answer questions about {brand.name} "
            f"(not {other_brand}). Please type 'menu' to explore {brand.name} models or offers."
        )
    snippets = retrieve_brand_context(conn, brand, query)
    return await generate_grounded_reply(brand.name, query, snippets)
