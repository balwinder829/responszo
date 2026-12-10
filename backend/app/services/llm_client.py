"""Provider-agnostic async LLM client (Gemini, OpenAI, or deterministic local fallback)."""

import logging
import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


async def generate_grounded_reply(
    brand_name: str,
    user_query: str,
    context_snippets: list[str],
) -> str:
    """Generate a concise WhatsApp answer strictly grounded in one brand's context."""
    if not context_snippets:
        return (
            f"I am the official {brand_name} assistant and can only answer questions about {brand_name}. "
            f"I couldn't find details on that topic in {brand_name}'s catalog—please type 'menu' to explore our models or book a test drive."
        )

    settings = get_settings()
    provider = settings.llm_provider.lower().strip()

    system_instruction = (
        f"You are the official WhatsApp assistant for {brand_name}. "
        f"Answer ONLY using the provided {brand_name} context below. "
        f"Never mention, recommend, or reveal data from any other automotive brand. "
        f"If the answer is not in the {brand_name} context, say you only have official {brand_name} details and invite the user to type 'menu'. "
        f"Keep the reply concise and WhatsApp-friendly (under 120 words)."
    )
    user_prompt = f"{brand_name} Context:\n" + "\n---\n".join(context_snippets) + f"\n\nCustomer Question: {user_query}"

    if provider == "gemini" and settings.gemini_api_key:
        reply = await _call_gemini(settings.gemini_api_key, settings.gemini_model, system_instruction, user_prompt)
        if reply:
            return reply

    if provider == "openai" and settings.openai_api_key:
        reply = await _call_openai(settings.openai_api_key, settings.openai_model, system_instruction, user_prompt)
        if reply:
            return reply

    # Deterministic local fallback when running without external API keys.
    return f"Here is what I found from {brand_name}:\n\n" + "\n\n".join(context_snippets[:2])


async def _call_gemini(api_key: str, model: str, system_instruction: str, user_prompt: str) -> str | None:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 250},
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as exc:
        logger.warning("Gemini call failed, falling back to grounded snippet: %s", exc)
        return None


async def _call_openai(api_key: str, model: str, system_instruction: str, user_prompt: str) -> str | None:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 250,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        logger.warning("OpenAI call failed, falling back to grounded snippet: %s", exc)
        return None
