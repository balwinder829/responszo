# Multi-Brand WhatsApp Chatbot (FastAPI + Meta Cloud API)

A multi-tenant WhatsApp chatbot backend where **each brand has its own WhatsApp Business number, direct `https://wa.me/<number>` email link, isolated SQLite catalog, and isolated AI knowledge base**.

A user clicking the Kia bot link in an email only ever sees **Kia** models, offers, and AI answers—never Hyundai or Tata data.

## Project Structure

- `app/main.py` — FastAPI app & automatic DB seeding for **Hyundai**, **Kia**, and **Tata Motors**
- `app/database.py` — SQLite schema & connection management
- `app/models.py` — Typed domain models (`Brand`, `Vehicle`, `BrandDoc`, `ChatSession`, `Lead`)
- `app/services/brand_resolver.py` — Strict routing via Meta's `metadata.phone_number_id`
- `app/services/menu_engine.py` — Hybrid WhatsApp interactive buttons/lists + lead capture + AI fallback
- `app/services/rag_engine.py` — Strictly `brand_id`-filtered retrieval before LLM generation
- `app/services/llm_client.py` — Configurable AI provider (`local`, `gemini`, or `openai`)
- `app/routers/webhook.py` — `GET /webhook` & `POST /webhook` for Meta WhatsApp Cloud API
- `app/routers/brands.py` — Manage brands, get direct `wa.me` email links, upload vehicles/docs, and run `/simulate/chat`

## Quick Start

1. Create and activate a virtual environment (Python 3.11+):
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Configure environment variables:
   ```powershell
   Copy-Item .env.example .env
   ```
   - Set `META_VERIFY_TOKEN` and `META_ACCESS_TOKEN` when connecting Meta Cloud API.
   - Set `LLM_PROVIDER=gemini` (with `GEMINI_API_KEY`) or `LLM_PROVIDER=openai` (with `OPENAI_API_KEY`), or leave `LLM_PROVIDER=local` to test with grounded retrieval and zero API keys.

3. Run the test suite:
   ```powershell
   python -m pytest -v
   ```

4. Run the server:
   ```powershell
   python -m uvicorn app.main:app --reload --port 8000
   ```

## Getting Direct Bot Links for Your Emails

Call `GET http://localhost:8000/brands` or `GET http://localhost:8000/brands/kia/email-link` to retrieve each brand's direct WhatsApp link and ready-to-paste HTML email button:

- **Hyundai:** `https://wa.me/919800000001`
- **Kia:** `https://wa.me/919800000002`
- **Tata Motors:** `https://wa.me/919800000003`

Replace those demo numbers with your real Meta WhatsApp Business numbers via `POST /brands` (or by editing `app/seed.py`), and point your Meta App Webhook to `https://<your-server>/webhook`.
