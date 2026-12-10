"""Idempotent seed data for Hyundai, Kia, and Tata Motors."""

import sqlite3

SEED_BRANDS = [
    {
        "slug": "hyundai",
        "name": "Hyundai",
        "whatsapp_phone_number_id": "100000000000001",
        "whatsapp_display_number": "919800000001",
        "greeting_text": "Welcome to Hyundai Official Assistant! How can we help you explore Hyundai cars today?",
        "offers_text": "Hyundai Monthly Offers: Benefits up to Rs 45,000 on Venue & i20, plus 3-year BlueLink connected car subscription on Creta.",
        "vehicles": [
            {
                "code": "creta",
                "name": "Hyundai Creta",
                "category": "SUV",
                "price_range": "Rs 11.00L - Rs 20.15L",
                "highlights": "Level 2 ADAS, panoramic sunroof, 1.5L Turbo GDi & Diesel options, dual 10.25-inch screens.",
            },
            {
                "code": "venue",
                "name": "Hyundai Venue",
                "category": "Compact SUV",
                "price_range": "Rs 7.94L - Rs 13.48L",
                "highlights": "BlueLink connected tech, 6 airbags standard, 1.0L Turbo DCT option, compact city footprint.",
            },
            {
                "code": "i20",
                "name": "Hyundai i20",
                "category": "Premium Hatchback",
                "price_range": "Rs 7.04L - Rs 11.21L",
                "highlights": "Bose 7-speaker sound system, wireless charger, 1.2L Kappa petrol with iVT automatic.",
            },
        ],
        "docs": [
            {
                "title": "Hyundai Creta ADAS & Safety",
                "content": "Hyundai Creta offers 6 airbags standard, Level 2 ADAS with 19 features, 360-degree camera, and electronic stability control.",
            },
            {
                "title": "Hyundai Warranty & Service",
                "content": "Hyundai provides a 3-year / unlimited km standard warranty extendable up to 7 years, with 10,000 km periodic service intervals.",
            },
        ],
    },
    {
        "slug": "kia",
        "name": "Kia",
        "whatsapp_phone_number_id": "100000000000002",
        "whatsapp_display_number": "919800000002",
        "greeting_text": "Welcome to Kia Official Assistant! Ask anything or choose an option below for Kia models.",
        "offers_text": "Kia Monthly Offers: Exchange bonus up to Rs 40,000 on Seltos & Sonet, plus complimentary 1st-year Kia Connect subscription.",
        "vehicles": [
            {
                "code": "seltos",
                "name": "Kia Seltos",
                "category": "SUV",
                "price_range": "Rs 10.90L - Rs 20.37L",
                "highlights": "Dual-zone climate control, 190 mm ground clearance, Level 2 ADAS, 1.5L Turbo Petrol 160 PS.",
            },
            {
                "code": "sonet",
                "name": "Kia Sonet",
                "category": "Compact SUV",
                "price_range": "Rs 7.99L - Rs 15.77L",
                "highlights": "Ventilated front seats, 10.25-inch HD touchscreen, 6 airbags standard, Diesel AT available.",
            },
            {
                "code": "ev6",
                "name": "Kia EV6",
                "category": "Electric Crossover",
                "price_range": "Rs 60.97L - Rs 65.97L",
                "highlights": "77.4 kWh battery, up to 708 km ARAI range, 800V ultra-fast charging (10-80% in 18 mins).",
            },
        ],
        "docs": [
            {
                "title": "Kia Seltos Ground Clearance & Engine",
                "content": "Kia Seltos has a ground clearance of 190 mm and comes with 1.5L NA Petrol, 1.5L Turbo GDi Petrol (160 PS), and 1.5L CRDi Diesel engines.",
            },
            {
                "title": "Kia EV6 Charging & Range",
                "content": "Kia EV6 supports 350 kW ultra-fast DC charging from 10% to 80% in 18 minutes and delivers up to 708 km ARAI-certified range.",
            },
        ],
    },
    {
        "slug": "tata",
        "name": "Tata Motors",
        "whatsapp_phone_number_id": "100000000000003",
        "whatsapp_display_number": "919800000003",
        "greeting_text": "Welcome to Tata Motors Official Assistant! Explore Tata SUVs, EVs, and book your test drive.",
        "offers_text": "Tata Motors Offers: Special corporate & green bonus up to Rs 50,000 on Nexon.ev and Harrier.",
        "vehicles": [
            {
                "code": "nexon",
                "name": "Tata Nexon",
                "category": "Compact SUV",
                "price_range": "Rs 8.00L - Rs 15.60L",
                "highlights": "5-star Global NCAP & Bharat NCAP safety rating, 208 mm ground clearance, Petrol/Diesel/CNG/EV.",
            },
            {
                "code": "harrier",
                "name": "Tata Harrier",
                "category": "SUV",
                "price_range": "Rs 14.99L - Rs 25.89L",
                "highlights": "2.0L Kryotec Diesel, 5-star Bharat NCAP rating, JBL 10-speaker audio, gesture-controlled tailgate.",
            },
            {
                "code": "punch",
                "name": "Tata Punch",
                "category": "Micro SUV",
                "price_range": "Rs 6.13L - Rs 10.20L",
                "highlights": "5-star GNCAP adult safety, twin-cylinder iCNG option, 187 mm ground clearance.",
            },
        ],
        "docs": [
            {
                "title": "Tata Nexon Safety & Ground Clearance",
                "content": "Tata Nexon holds a 5-star Bharat NCAP safety rating with 6 airbags standard and 208 mm ground clearance.",
            },
            {
                "title": "Tata Motors EV Battery Warranty",
                "content": "Tata passenger EVs such as Nexon.ev come with an 8-year / 1,60,000 km battery and motor warranty.",
            },
        ],
    },
]


def seed_initial_brands(conn: sqlite3.Connection) -> None:
    """Insert demo brands if they do not exist yet."""
    for brand_data in SEED_BRANDS:
        existing = conn.execute(
            "SELECT id FROM brands WHERE slug = ?",
            (brand_data["slug"],),
        ).fetchone()
        if existing is not None:
            continue

        cur = conn.execute(
            """
            INSERT INTO brands (
                slug, name, whatsapp_phone_number_id, whatsapp_display_number,
                greeting_text, offers_text
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                brand_data["slug"],
                brand_data["name"],
                brand_data["whatsapp_phone_number_id"],
                brand_data["whatsapp_display_number"],
                brand_data["greeting_text"],
                brand_data["offers_text"],
            ),
        )
        brand_id = cur.lastrowid

        for v in brand_data["vehicles"]:
            conn.execute(
                """
                INSERT INTO vehicles (brand_id, code, name, category, price_range, highlights)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (brand_id, v["code"], v["name"], v["category"], v["price_range"], v["highlights"]),
            )

        for d in brand_data["docs"]:
            conn.execute(
                """
                INSERT INTO brand_docs (brand_id, title, content)
                VALUES (?, ?, ?)
                """,
                (brand_id, d["title"], d["content"]),
            )

    conn.commit()
