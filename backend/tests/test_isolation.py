"""Tests verifying strict multi-brand isolation, direct wa.me email links, and hybrid menu + AI flows."""

from fastapi.testclient import TestClient

from app.database import get_db, init_db, open_connection
from app.main import app
from app.seed import seed_initial_brands


def _create_test_client(tmp_path) -> TestClient:
    db_path = str(tmp_path / "test_chatbot.db")
    init_db(db_path)
    seed_conn = open_connection(db_path)
    try:
        seed_initial_brands(seed_conn)
    finally:
        seed_conn.close()

    def _override_get_db():
        conn = open_connection(db_path)
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def test_each_brand_has_unique_direct_email_link(tmp_path):
    client = _create_test_client(tmp_path)
    try:
        hyundai = client.get("/brands/hyundai/email-link").json()
        kia = client.get("/brands/kia/email-link").json()
        tata = client.get("/brands/tata/email-link").json()

        assert hyundai["wa_link"] == "https://wa.me/919800000001"
        assert kia["wa_link"] == "https://wa.me/919800000002"
        assert tata["wa_link"] == "https://wa.me/919800000003"
        assert "Chat with Kia on WhatsApp" in kia["email_html_snippet"]
    finally:
        app.dependency_overrides.clear()


def test_kia_and_hyundai_data_never_cross_leaks(tmp_path):
    client = _create_test_client(tmp_path)
    try:
        kia_models_resp = client.post(
            "/simulate/chat",
            json={
                "brand_slug": "kia",
                "user_phone": "919111111111",
                "message": "Browse Models",
                "interactive_id": "action:models",
            },
        ).json()
        kia_titles = [
            row["title"]
            for row in kia_models_resp["whatsapp_reply"]["interactive"]["action"]["sections"][0]["rows"]
        ]
        assert "Kia Seltos" in kia_titles
        assert all("Hyundai" not in title and "Tata" not in title for title in kia_titles)

        kia_cross_query = client.post(
            "/simulate/chat",
            json={
                "brand_slug": "kia",
                "user_phone": "919111111111",
                "message": "What is the price of Hyundai Creta?",
            },
        ).json()
        kia_reply_text = kia_cross_query["whatsapp_reply"]["interactive"]["body"]["text"]
        assert "11.00L" not in kia_reply_text
        assert "only answer questions about Kia" in kia_reply_text

        kia_valid_query = client.post(
            "/simulate/chat",
            json={
                "brand_slug": "kia",
                "user_phone": "919111111111",
                "message": "What is the ground clearance of Seltos?",
            },
        ).json()
        assert "190 mm" in kia_valid_query["whatsapp_reply"]["interactive"]["body"]["text"]
    finally:
        app.dependency_overrides.clear()


def test_same_user_has_isolated_sessions_and_leads_per_brand(tmp_path):
    client = _create_test_client(tmp_path)
    shared_user = "919222222222"
    try:
        client.post(
            "/simulate/chat",
            json={
                "brand_slug": "hyundai",
                "user_phone": shared_user,
                "message": "Book Test Drive",
                "interactive_id": "book:creta",
            },
        )
        client.post(
            "/simulate/chat",
            json={"brand_slug": "hyundai", "user_phone": shared_user, "message": "Aarav"},
        )
        client.post(
            "/simulate/chat",
            json={"brand_slug": "hyundai", "user_phone": shared_user, "message": "Pune"},
        )

        kia_menu = client.post(
            "/simulate/chat",
            json={"brand_slug": "kia", "user_phone": shared_user, "message": "hi"},
        ).json()
        assert "Welcome to Kia Official Assistant" in kia_menu["whatsapp_reply"]["interactive"]["body"]["text"]

        hyundai_leads = client.get("/brands/hyundai/leads").json()
        kia_leads = client.get("/brands/kia/leads").json()
        assert len(hyundai_leads) == 1
        assert hyundai_leads[0]["interested_model"] == "Hyundai Creta"
        assert kia_leads == []
    finally:
        app.dependency_overrides.clear()


def test_meta_webhook_routes_by_phone_number_id(tmp_path):
    client = _create_test_client(tmp_path)
    try:
        webhook_event = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": "100000000000003"},
                                "messages": [
                                    {
                                        "from": "919333333333",
                                        "type": "text",
                                        "text": {"body": "Tell me about Nexon safety"},
                                    }
                                ],
                            }
                        }
                    ]
                }
            ],
        }
        resp = client.post("/webhook", json=webhook_event)
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok", "processed": 1}
    finally:
        app.dependency_overrides.clear()


def test_root_dashboard_serves_html(tmp_path):
    client = _create_test_client(tmp_path)
    try:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "Multi-Brand WhatsApp Bot" in resp.text
    finally:
        app.dependency_overrides.clear()
