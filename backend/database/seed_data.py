"""
MediSwitch Phase 1 - Idempotent MySQL Seed Script
Single Source of Truth: docs/Projec.docx (Sections 5 & 6.1)

Populates:
  - Users (Admin, 2 Pharmacy Owners, 1 Patient/User) with Django PBKDF2-SHA256 hashes
  - Ingredients, Medicines, Medicine_Ingredients, Medicine_Prices (23 realistic Indian records,
    including exact matches, Jan Aushadhi alternatives, combination matches, and strict non-match cases)
  - First_Aid_Guides & First_Aid_Steps (all 8 synopsis categories in BOTH English & Hindi = 16 guides)
  - Pharmacies (4 verified + 1 pending Lucknow pharmacies) & Inventory
  - Audit_Logs (initial verification log entries)

Usage:
  python backend/database/seed_data.py            # Idempotent seed (safe to re-run)
  python backend/database/seed_data.py --reset    # Clears tables and re-seeds cleanly
"""

import argparse
import base64
import hashlib
import os
import secrets
import sys
from datetime import date

import pymysql


def make_django_pbkdf2_hash(password: str, iterations: int = 600000) -> str:
    """Generate a standard Django PBKDF2-SHA256 password hash."""
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    salt = "".join(secrets.choice(alphabet) for _ in range(22))
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    b64_hash = base64.b64encode(dk).decode("ascii").strip()
    return f"pbkdf2_sha256${iterations}${salt}${b64_hash}"


def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "mediswitch_user"),
        password=os.getenv("DB_PASSWORD", "mediswitch_pass_2026"),
        database=os.getenv("DB_NAME", "mediswitch_db"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def reset_tables(cursor):
    tables = [
        "Audit_Logs",
        "Deliveries",
        "Order_Items",
        "Orders",
        "Inventory",
        "Pharmacies",
        "Prescription_Items",
        "Prescriptions",
        "First_Aid_Steps",
        "First_Aid_Guides",
        "Medicine_Prices",
        "Medicine_Ingredients",
        "Ingredients",
        "Medicines",
        "Users",
    ]
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    for tbl in tables:
        cursor.execute(f"TRUNCATE TABLE `{tbl}`")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")


def seed_users(cursor) -> dict:
    users = [
        ("Ayush Admin", "admin@mediswitch.local", "9839000001", "Admin@123", "admin"),
        ("Rajesh Verma (Hazratganj Pharmacy)", "hazratganj.pharmacy@mediswitch.local", "9839000002", "Pharma@123", "pharmacy"),
        ("Sunita Tiwari (Gomti Nagar Pharmacy)", "gomtinagar.pharmacy@mediswitch.local", "9839000003", "Pharma@123", "pharmacy"),
        ("Rudra Pratap Srivastava", "rudra@mediswitch.local", "9839000004", "User@123", "user"),
    ]
    user_ids = {}
    for name, email, mobile, raw_pw, role in users:
        cursor.execute("SELECT user_id FROM Users WHERE email = %s", (email,))
        row = cursor.fetchone()
        if row:
            user_ids[email] = row["user_id"]
        else:
            pw_hash = make_django_pbkdf2_hash(raw_pw)
            cursor.execute(
                """
                INSERT INTO Users (name, email, mobile, password_hash, role, is_active)
                VALUES (%s, %s, %s, %s, %s, 1)
                """,
                (name, email, mobile, pw_hash, role),
            )
            user_ids[email] = cursor.lastrowid
    return user_ids


def seed_medicines_and_prices(cursor) -> dict:
    """
    Seed 23 curated Indian medicine records covering:
      - Exact single-ingredient branded vs. generic / Jan Aushadhi matches
      - Strict non-match test cases (different strength, release type, dosage form)
      - Exact combination matches (every ingredient + strength must match)
      - Combination non-match test cases (partial ingredient/strength mismatch)
      - Reliable vs. non-reliable pack unit counts for per-unit cost rules
    """
    ingredients_list = [
        "Paracetamol",
        "Amoxycillin",
        "Clavulanic Acid",
        "Ibuprofen",
        "Pantoprazole",
        "Cetirizine",
        "Metformin Hydrochloride",
        "Azithromycin",
        "Oral Rehydration Salts",
    ]
    ingredient_ids = {}
    for ing_name in ingredients_list:
        cursor.execute(
            "INSERT IGNORE INTO Ingredients (ingredient_name) VALUES (%s)",
            (ing_name,),
        )
        cursor.execute(
            "SELECT ingredient_id FROM Ingredients WHERE ingredient_name = %s",
            (ing_name,),
        )
        ingredient_ids[ing_name] = cursor.fetchone()["ingredient_id"]

    medicines_data = [
        # --- Group 1: Paracetamol 650 mg Tablet (Exact Matches) ---
        (
            "Dolo 650",
            "Paracetamol 650 mg",
            "Micro Labs Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Commonly used for temporary relief of mild-to-moderate fever and body pain (informational only).",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Paracetamol", 650.000, "mg")],
            ("Strip of 15 tablets", 15.00, "tablet", 33.76, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Calpol 650",
            "Paracetamol 650 mg",
            "GlaxoSmithKline Pharmaceuticals",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Commonly used for temporary relief of mild-to-moderate fever and headache (informational only).",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Paracetamol", 650.000, "mg")],
            ("Strip of 15 tablets", 15.00, "tablet", 30.90, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Jan Aushadhi Paracetamol 650",
            "Paracetamol 650 mg",
            "PMBI (Pradhan Mantri Bhartiya Janaushadhi Pariyojana)",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Generic Paracetamol 650 mg tablet commonly listed for fever and mild pain relief (informational only).",
            "PMBI Jan Aushadhi Product Reference (Sample)",
            [("Paracetamol", 650.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 11.00, "Jan Aushadhi Kendra Reference (Sample)", date(2026, 11, 20)),
        ),
        # --- Group 1B: Paracetamol Non-Match Safety Test Cases ---
        (
            "Crocin Advance 500",
            "Paracetamol 500 mg",
            "Haleon / GSK Consumer",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Lower-strength (500 mg) Paracetamol tablet; must NOT match 650 mg substitutes.",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Paracetamol", 500.000, "mg")],
            ("Strip of 20 tablets", 20.00, "tablet", 20.50, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Dolopar 650 SR",
            "Paracetamol 650 mg Sustained Release",
            "Micro Labs Ltd (Sample SR Variant)",
            "Tablet",
            "Oral",
            "Sustained Release",
            0,
            "Sustained-release Paracetamol 650 mg; release type differs from immediate release.",
            "Local Curated Reference (Release-Type Safety Demo)",
            [("Paracetamol", 650.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 38.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Calpol Paediatric Suspension 250",
            "Paracetamol 250 mg/5ml",
            "GlaxoSmithKline Pharmaceuticals",
            "Oral Suspension",
            "Oral",
            "Immediate Release",
            0,
            "Paediatric oral liquid suspension; dosage form and strength differ from adult tablets.",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Paracetamol", 250.000, "mg/5ml")],
            ("Bottle of 60 ml", 60.00, "ml", 46.50, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        # --- Group 2: Combination Exact Matches (Amoxycillin 500 + Clavulanic Acid 125) ---
        (
            "Augmentin 625 Duo",
            "Amoxycillin 500 mg + Clavulanic Acid 125 mg",
            "GlaxoSmithKline Pharmaceuticals",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Prescription antibiotic combination commonly prescribed for bacterial infections (requires doctor prescription).",
            "Local Curated Reference (Schedule H Antibiotic)",
            [("Amoxycillin", 500.000, "mg"), ("Clavulanic Acid", 125.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 223.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Moxikind-CV 625",
            "Amoxycillin 500 mg + Clavulanic Acid 125 mg",
            "Mankind Pharma Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Prescription antibiotic combination with Amoxycillin 500 mg and Clavulanic Acid 125 mg.",
            "Local Curated Reference (Schedule H Antibiotic)",
            [("Amoxycillin", 500.000, "mg"), ("Clavulanic Acid", 125.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 168.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Jan Aushadhi Amoxycillin + Clavulanate 625",
            "Amoxycillin 500 mg + Clavulanic Acid 125 mg",
            "PMBI (Pradhan Mantri Bhartiya Janaushadhi Pariyojana)",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Generic prescription antibiotic combination matching Amoxycillin 500 mg + Clavulanic Acid 125 mg.",
            "PMBI Jan Aushadhi Product Reference (Sample)",
            [("Amoxycillin", 500.000, "mg"), ("Clavulanic Acid", 125.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 68.00, "Jan Aushadhi Kendra Reference (Sample)", date(2026, 11, 20)),
        ),
        # --- Group 2B: Combination Non-Match Safety Test Case ---
        (
            "Moxikind-CV 375",
            "Amoxycillin 250 mg + Clavulanic Acid 125 mg",
            "Mankind Pharma Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Lower-strength Amoxycillin (250 mg + 125 mg); must NOT match 625 mg combination.",
            "Local Curated Reference (Combination Strict-Match Demo)",
            [("Amoxycillin", 250.000, "mg"), ("Clavulanic Acid", 125.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 128.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        # --- Group 3: Combination Painkiller (Exact Match + Non-Match) ---
        (
            "Combiflam",
            "Ibuprofen 400 mg + Paracetamol 325 mg",
            "Sanofi India Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Combination analgesic and antipyretic commonly listed for pain and inflammation relief.",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Ibuprofen", 400.000, "mg"), ("Paracetamol", 325.000, "mg")],
            ("Strip of 20 tablets", 20.00, "tablet", 44.50, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Ibugesic Plus",
            "Ibuprofen 400 mg + Paracetamol 325 mg",
            "Cipla Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Combination analgesic with Ibuprofen 400 mg and Paracetamol 325 mg.",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Ibuprofen", 400.000, "mg"), ("Paracetamol", 325.000, "mg")],
            ("Strip of 20 tablets", 20.00, "tablet", 32.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Flexon-Extra Sample 900",
            "Ibuprofen 400 mg + Paracetamol 500 mg",
            "Sample Pharma India",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Different Paracetamol strength (500 mg vs 325 mg); must NOT match Combiflam.",
            "Local Curated Reference (Combination Strict-Match Demo)",
            [("Ibuprofen", 400.000, "mg"), ("Paracetamol", 500.000, "mg")],
            ("Strip of 15 tablets", 15.00, "tablet", 39.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        # --- Group 4: Pantoprazole 40 mg (Enteric Coated) ---
        (
            "Pan 40",
            "Pantoprazole 40 mg",
            "Alkem Laboratories Ltd",
            "Tablet",
            "Oral",
            "Enteric Coated",
            0,
            "Proton-pump inhibitor commonly listed for acidity, GERD, and gastric acid reduction.",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Pantoprazole", 40.000, "mg")],
            ("Strip of 15 tablets", 15.00, "tablet", 155.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Jan Aushadhi Pantoprazole 40",
            "Pantoprazole 40 mg",
            "PMBI (Pradhan Mantri Bhartiya Janaushadhi Pariyojana)",
            "Tablet",
            "Oral",
            "Enteric Coated",
            0,
            "Generic enteric-coated Pantoprazole 40 mg tablet commonly listed for acidity relief.",
            "PMBI Jan Aushadhi Product Reference (Sample)",
            [("Pantoprazole", 40.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 16.00, "Jan Aushadhi Kendra Reference (Sample)", date(2026, 11, 20)),
        ),
        # --- Group 5: Cetirizine 10 mg ---
        (
            "Cetzine 10",
            "Cetirizine 10 mg",
            "Dr. Reddy's Laboratories",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Antihistamine commonly listed for seasonal allergies, sneezing, and itching.",
            "Local Curated Reference (IPC / Standard Monographs)",
            [("Cetirizine", 10.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 21.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Jan Aushadhi Cetirizine 10",
            "Cetirizine 10 mg",
            "PMBI (Pradhan Mantri Bhartiya Janaushadhi Pariyojana)",
            "Tablet",
            "Oral",
            "Immediate Release",
            0,
            "Generic Cetirizine 10 mg antihistamine tablet for allergy symptom relief.",
            "PMBI Jan Aushadhi Product Reference (Sample)",
            [("Cetirizine", 10.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 4.50, "Jan Aushadhi Kendra Reference (Sample)", date(2026, 11, 20)),
        ),
        # --- Group 6: Metformin 500 mg (IR vs SR Release-Type Non-Match Demo) ---
        (
            "Glycomet 500",
            "Metformin Hydrochloride 500 mg",
            "USV Private Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Prescription anti-diabetic medicine (immediate release) for Type 2 diabetes management.",
            "Local Curated Reference (Schedule H)",
            [("Metformin Hydrochloride", 500.000, "mg")],
            ("Strip of 20 tablets", 20.00, "tablet", 32.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Jan Aushadhi Metformin 500 IR",
            "Metformin Hydrochloride 500 mg",
            "PMBI (Pradhan Mantri Bhartiya Janaushadhi Pariyojana)",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Generic immediate-release Metformin 500 mg tablet (prescription required).",
            "PMBI Jan Aushadhi Product Reference (Sample)",
            [("Metformin Hydrochloride", 500.000, "mg")],
            ("Strip of 10 tablets", 10.00, "tablet", 9.00, "Jan Aushadhi Kendra Reference (Sample)", date(2026, 11, 20)),
        ),
        (
            "Glycomet 500 SR",
            "Metformin Hydrochloride 500 mg Sustained Release",
            "USV Private Ltd",
            "Tablet",
            "Oral",
            "Sustained Release",
            1,
            "Sustained-release Metformin 500 mg; must NOT substitute immediate-release tablets without doctor approval.",
            "Local Curated Reference (Release-Type Safety Demo)",
            [("Metformin Hydrochloride", 500.000, "mg")],
            ("Strip of 20 tablets", 20.00, "tablet", 44.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        # --- Group 7: Azithromycin 500 mg (Rx) ---
        (
            "Azithral 500",
            "Azithromycin 500 mg",
            "Alembic Pharmaceuticals Ltd",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Prescription macrolide antibiotic commonly prescribed for respiratory and bacterial infections.",
            "Local Curated Reference (Schedule H Antibiotic)",
            [("Azithromycin", 500.000, "mg")],
            ("Strip of 5 tablets", 5.00, "tablet", 119.50, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
        (
            "Jan Aushadhi Azithromycin 500",
            "Azithromycin 500 mg",
            "PMBI (Pradhan Mantri Bhartiya Janaushadhi Pariyojana)",
            "Tablet",
            "Oral",
            "Immediate Release",
            1,
            "Generic Azithromycin 500 mg tablet (prescription required).",
            "PMBI Jan Aushadhi Product Reference (Sample)",
            [("Azithromycin", 500.000, "mg")],
            ("Strip of 5 tablets", 5.00, "tablet", 42.00, "Jan Aushadhi Kendra Reference (Sample)", date(2026, 11, 20)),
        ),
        # --- Group 8: Non-unitized pack example (unit_count = NULL to verify Sec. 5.1 per-unit rule) ---
        (
            "Electral ORS Powder",
            "Oral Rehydration Salts (WHO Formula)",
            "FDC Ltd",
            "Oral Powder",
            "Oral",
            "Immediate Release",
            0,
            "WHO-formula electrolyte powder commonly used to prevent and treat dehydration.",
            "Local Curated Reference (WHO ORS Formula)",
            [("Oral Rehydration Salts", 21.800, "g")],
            ("1 Sachet (21.8 g for 1 litre water)", None, None, 22.00, "Local Sample Retail MRP (Reference)", date(2026, 11, 20)),
        ),
    ]

    medicine_ids = {}
    for (
        brand,
        generic,
        mfr,
        dosage_form,
        route,
        release_type,
        req_rx,
        common_uses,
        info_source,
        ing_tuples,
        price_tuple,
    ) in medicines_data:
        cursor.execute(
            "SELECT medicine_id FROM Medicines WHERE brand_name = %s AND manufacturer = %s",
            (brand, mfr),
        )
        row = cursor.fetchone()
        if row:
            med_id = row["medicine_id"]
        else:
            cursor.execute(
                """
                INSERT INTO Medicines
                    (brand_name, generic_name, manufacturer, dosage_form, route, release_type,
                     requires_prescription, common_uses, info_source)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (brand, generic, mfr, dosage_form, route, release_type, req_rx, common_uses, info_source),
            )
            med_id = cursor.lastrowid

        medicine_ids[brand] = med_id

        for ing_name, strength, unit in ing_tuples:
            cursor.execute(
                """
                INSERT IGNORE INTO Medicine_Ingredients (medicine_id, ingredient_id, strength, unit)
                VALUES (%s, %s, %s, %s)
                """,
                (med_id, ingredient_ids[ing_name], strength, unit),
            )

        pack_size, unit_count, pack_unit, price_val, price_src, updated_dt = price_tuple
        cursor.execute(
            "SELECT price_id FROM Medicine_Prices WHERE medicine_id = %s AND source = %s",
            (med_id, price_src),
        )
        if not cursor.fetchone():
            cursor.execute(
                """
                INSERT INTO Medicine_Prices
                    (medicine_id, pack_size, unit_count, pack_unit, price, source, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (med_id, pack_size, unit_count, pack_unit, price_val, price_src, updated_dt),
            )

    return medicine_ids


def seed_first_aid(cursor):
    review_dt = date(2026, 11, 15)
    guides = [
        {
            "category": "burns",
            "language": "en",
            "title": "Burns and Scalds — Immediate First Aid",
            "warning": "Severe pain, charred/white skin, burns larger than the person's palm, or burns on the face, hands, feet, genitals, or airways are medical emergencies.",
            "emergency_help_note": "Call 112 immediately for chemical, electrical, airway, deep, or large burns, or if the injured person is a young child or elderly.",
            "illustration_key": "burns",
            "steps": [
                ("Ensure scene safety and move the person away from the heat, flame, or hot liquid source.", "Do NOT touch electrical sources before power is switched off."),
                ("Cool the burn under cool (not ice-cold) running tap water for at least 20 minutes.", "Do NOT apply ice, butter, toothpaste, oil, turmeric, or home ointments."),
                ("Gently remove rings, watches, belts, or loose clothing near the burn before swelling starts.", "Do NOT peel off clothing or material stuck to the burned skin."),
                ("Cover the cooled burn loosely with a clean non-stick dressing or sterile cling film.", "Do NOT burst blisters or wrap tightly."),
            ],
        },
        {
            "category": "burns",
            "language": "hi",
            "title": "जलना और झुलसना — प्राथमिक उपचार",
            "warning": "गहरा जलना, सफेद या काली त्वचा, हथेली से बड़ा घाव, या चेहरे, हाथ, पैर, जोड़ों या सांस की नली में जलन गंभीर आपातकाल है।",
            "emergency_help_note": "बिजली, रसायन, गहरे या बड़े जले के मामले में तुरंत 112 पर कॉल करें और अस्पताल ले जाएं।",
            "illustration_key": "burns",
            "steps": [
                ("सबसे पहले सुरक्षित स्थान पर ले जाएं और आग, भाप या गर्म वस्तु से दूर करें।", "बिजली की सप्लाई बंद किए बिना बिजली के स्रोत को न छुएं।"),
                ("जले हुए हिस्से को कम से कम 20 मिनट तक साफ, सामान्य ठंडे बहते पानी के नीचे रखें।", "बर्फ, टूथपेस्ट, घी, तेल, मक्खन या हल्दी बिल्कुल न लगाएं।"),
                ("सूजन आने से पहले अंगूठी, घड़ी, चूड़ी या ढीले कपड़े सावधानी से हटा दें।", "त्वचा से चिपके कपड़े को खींचकर न उतारें।"),
                ("ठंडा करने के बाद घाव को साफ, चिपकने न वाली पट्टी या साफ प्लास्टिक रैप से ढीला ढक दें।", "छालों (फफोलों) को न फोड़ें और पट्टी कसकर न बांधें।"),
            ],
        },
        {
            "category": "bleeding",
            "language": "en",
            "title": "Severe Bleeding — Control and First Aid",
            "warning": "Spurting bright red blood, blood soaking through bandages rapidly, dizziness, pale clammy skin, or confusion indicate life-threatening blood loss.",
            "emergency_help_note": "Call 112 immediately for heavy, uncontrolled bleeding, deep wounds, or signs of shock.",
            "illustration_key": "bleeding",
            "steps": [
                ("Protect yourself with disposable gloves or a clean barrier if available, and calm the injured person.", "Do NOT delay pressure while searching for supplies."),
                ("Apply firm, direct, continuous pressure directly onto the wound using sterile gauze or a clean cloth.", "Do NOT remove an embedded object; press around the object instead."),
                ("If blood soaks through the cloth, place another clean pad on top and maintain firm pressure.", "Do NOT lift or remove the first blood-soaked dressing, as this restarts bleeding."),
                ("Help the person lie flat, keep them warm with a blanket, and monitor breathing until help arrives.", "Do NOT give food, water, or alcohol to a person with severe bleeding or shock."),
            ],
        },
        {
            "category": "bleeding",
            "language": "hi",
            "title": "अधिक रक्तस्राव (खून बहना) — प्राथमिक उपचार",
            "warning": "तेजी से खून बहना, पट्टी का बार-बार भीगना, चक्कर आना, ठंडा पसीना या बेहोशी गंभीर खतरे के संकेत हैं।",
            "emergency_help_note": "अधिक खून बहने या शॉक (सदमे) के लक्षण दिखने पर तुरंत 112 पर कॉल करें।",
            "illustration_key": "bleeding",
            "steps": [
                ("यदि उपलब्ध हो तो साफ दस्ताने पहनें और घायल व्यक्ति को शांत रहकर लिटा दें।", "प्राथमिक दबाव देने में देरी न करें।"),
                ("साफ कपड़े या स्टराइल गॉज से घाव पर सीधा और मजबूत दबाव बनाए रखें।", "घाव में फंसी किसी वस्तु (कांच/धातु) को बाहर न निकालें, उसके चारों ओर दबाव दें।"),
                ("यदि पहला कपड़ा खून से भीग जाए तो उसके ऊपर दूसरा साफ कपड़ा रखकर दबाव जारी रखें।", "पहली भीगी पट्टी को न हटाएं, इससे खून का थक्का टूट सकता है।"),
                ("व्यक्ति को कंबल से गर्म रखें और एंबुलेंस आने तक सांस व होश पर नजर रखें।", "गंभीर रूप से घायल व्यक्ति को पानी, खाना या कोई पेय न दें।"),
            ],
        },
        {
            "category": "choking",
            "language": "en",
            "title": "Choking (Adult & Child) — Airway Emergency",
            "warning": "Inability to speak, cough forcefully, or breathe; clutching the throat; bluish lips or face indicate severe airway blockage.",
            "emergency_help_note": "Call 112 immediately if the obstruction does not clear quickly or if the person becomes unresponsive.",
            "illustration_key": "choking",
            "steps": [
                ("Ask 'Are you choking?' If they can cough forcefully, encourage them to keep coughing.", "Do NOT slap the back of someone who is coughing strongly and breathing."),
                ("If they cannot breathe or cough, lean them forward and give up to 5 firm back blows between the shoulder blades with the heel of your hand.", "Do NOT perform blind finger sweeps in the mouth."),
                ("If back blows fail, stand behind them and give up to 5 abdominal thrusts (inward and upward above the navel).", "Do NOT perform abdominal thrusts on infants under 1 year or visibly pregnant women (use chest thrusts instead)."),
                ("Alternate 5 back blows and 5 abdominal thrusts until the object clears or the person collapses. If unresponsive, call 112 and begin CPR.", "Do NOT leave a choking person alone."),
            ],
        },
        {
            "category": "choking",
            "language": "hi",
            "title": "गला घुटना (चोकिंग) — प्राथमिक उपचार",
            "warning": "बोल न पाना, तेज खांस न पाना, गला पकड़ना, सांस रुकना या होंठ नीले पड़ना गंभीर वायुमार्ग अवरोध के संकेत हैं।",
            "emergency_help_note": "यदि गले में फंसी वस्तु तुरंत न निकले या व्यक्ति बेहोश हो जाए, तो तुरंत 112 पर कॉल करें।",
            "illustration_key": "choking",
            "steps": [
                ("पूछें 'क्या आपका गला फंसा है?' यदि व्यक्ति जोर से खांस सकता है तो उसे खांसते रहने को कहें।", "तेज खांस रहे व्यक्ति की पीठ पर अनावश्यक थप्पड़ न मारें।"),
                ("यदि सांस या खांसी रुक गई है, तो व्यक्ति को आगे झुकाएं और दोनों कंधों के बीच हथेली से 5 मजबूत थपथपाहट (बैक ब्लो) दें।", "मुंह में बिना देखे उंगली डालकर वस्तु निकालने की कोशिश न करें।"),
                ("यदि राहत न मिले तो पीछे खड़े होकर नाभि से ठीक ऊपर अंदर और ऊपर की ओर 5 पेट के झटके (एब्डोमिनल थ्रस्ट) दें।", "1 साल से छोटे शिशु या गर्भवती महिला पर एब्डोमिनल थ्रस्ट न करें।"),
                ("वस्तु निकलने तक 5 बैक ब्लो और 5 थ्रस्ट दोहराएं। व्यक्ति बेहोश हो जाए तो तुरंत 112 बुलाएं और CPR शुरू करें।", "चोकिंग के शिकार व्यक्ति को अकेला न छोड़ें।"),
            ],
        },
        {
            "category": "cardiac_arrest",
            "language": "en",
            "title": "Cardiac Arrest — Hands-Only CPR Steps",
            "warning": "Sudden collapse, unresponsiveness, and absent or abnormal gasping breathing indicate cardiac arrest. Every minute matters.",
            "emergency_help_note": "Call 112 immediately, put the phone on speaker, and ask someone nearby to fetch an AED (Automated External Defibrillator) if available.",
            "illustration_key": "cardiac_arrest",
            "steps": [
                ("Check scene safety, tap the shoulders firmly, and shout to check responsiveness. Look for normal breathing for no more than 10 seconds.", "Do NOT mistake occasional gasping for normal breathing."),
                ("Immediately call 112 (or direct a bystander to call) and request an AED.", "Do NOT delay calling emergency services."),
                ("Place the heel of one hand in the center of the chest, interlock the other hand on top, and push hard and fast (5–6 cm deep at 100–120 compressions per minute).", "Do NOT lean on the chest between compressions; let the chest recoil fully."),
                ("If an AED arrives, switch it on and follow its voice prompts immediately. Continue CPR without long pauses until emergency responders take over.", "Do NOT stop CPR unless the person clearly wakes up and breathes normally or medical help takes over."),
            ],
        },
        {
            "category": "cardiac_arrest",
            "language": "hi",
            "title": "कार्डियक अरेस्ट — सीपीआर (CPR) प्राथमिक उपचार",
            "warning": "अचानक गिर पड़ना, कोई प्रतिक्रिया न देना और सामान्य सांस न चलना (या केवल हांफना) कार्डियक अरेस्ट के संकेत हैं।",
            "emergency_help_note": "तुरंत 112 पर कॉल करें, फोन स्पीकर पर रखें और आसपास AED मशीन उपलब्ध हो तो मंगवाएं।",
            "illustration_key": "cardiac_arrest",
            "steps": [
                ("सुरक्षा जांचें, कंधे थपथपाकर जोर से पुकारें और 10 सेकंड से अधिक न लेते हुए सामान्य सांस की जांच करें।", "रुक-रुक कर हांफने को सामान्य सांस न समझें।"),
                ("तुरंत 112 पर कॉल करें और किसी अन्य व्यक्ति को AED लाने के लिए कहें।", "आपातकालीन सहायता बुलाने में एक पल भी देर न करें।"),
                ("व्यक्ति को सख्त सतह पर सीधा लिटाएं, छाती के ठीक बीच में दोनों हाथ रखकर प्रति मिनट 100–120 की गति से 5–6 सेमी गहरा दबाव दें।", "दबाव के बीच छाती पर भार न टिकाएं; छाती को पूरा ऊपर आने दें।"),
                ("AED आने पर उसे चालू करें और उसके निर्देशों का पालन करें। मेडिकल टीम के आने तक CPR जारी रखें।", "जब तक व्यक्ति सामान्य सांस न ले या डॉक्टर न आएं, CPR बंद न करें।"),
            ],
        },
        {
            "category": "stroke",
            "language": "en",
            "title": "Suspected Stroke — Recognize FAST & Act",
            "warning": "Sudden facial drooping (F), arm weakness/numbness (A), slurred or confused speech (S), sudden vision loss, or severe headache mean Time to call 112 (T).",
            "emergency_help_note": "Call 112 immediately and note the exact time symptoms started—rapid hospital treatment saves brain function.",
            "illustration_key": "stroke",
            "steps": [
                ("Perform the FAST check: ask them to Smile (Face), raise both Arms, and repeat a simple sentence (Speech).", "Do NOT wait to see if symptoms improve on their own."),
                ("Call 112 immediately and tell the dispatcher you suspect a stroke along with the exact symptom onset time.", "Do NOT let the person drive themselves to the hospital."),
                ("Keep the person seated or lying comfortably on one side with head and shoulders slightly supported if drowsy or vomiting.", "Do NOT give food, water, aspirin, or any unprescribed medicine (swallowing may be unsafe or stroke may be haemorrhagic)."),
                ("Reassure the person calmly, loosen tight neck clothing, and monitor breathing until emergency responders arrive.", "Do NOT leave the person unattended."),
            ],
        },
        {
            "category": "stroke",
            "language": "hi",
            "title": "ब्रेन स्ट्रोक (लकवा) — FAST पहचान और प्राथमिक उपचार",
            "warning": "चेहरे का एक तरफ टेढ़ा होना (F), एक हाथ में कमजोरी (A), बोलने में लड़खड़ाहट (S), अचानक धुंधला दिखना या तेज सिरदर्द होने पर तुरंत 112 कॉल करें (T)।",
            "emergency_help_note": "तुरंत 112 पर कॉल करें और लक्षण शुरू होने का सही समय नोट करें।",
            "illustration_key": "stroke",
            "steps": [
                ("FAST जांच करें: मुस्कुराने को कहें (चेहरा), दोनों हाथ उठाने को कहें (बाजू), और एक आसान वाक्य बोलने को कहें (बोली)।", "लक्षण अपने आप ठीक होने का इंतजार न करें।"),
                ("तुरंत 112 पर कॉल करें और बताएं कि स्ट्रोक की आशंका है तथा लक्षण कब शुरू हुए।", "मरीज को खुद वाहन चलाकर अस्पताल न जाने दें।"),
                ("व्यक्ति को आराम से लिटाएं; यदि उल्टी या बेहोशी लगे तो सिर व कंधे को सहारा देकर करवट लिटा दें।", "मरीज को पानी, भोजन, एस्पिरिन या कोई भी दवा न दें (निगलने में खतरा हो सकता है)।"),
                ("गले के तंग कपड़े ढीले करें, शांत बनाए रखें और एंबुलेंस आने तक सांस पर नजर रखें।", "मरीज को अकेला न छोड़ें।"),
            ],
        },
        {
            "category": "seizures",
            "language": "en",
            "title": "Seizures (Fits) — Safe First Aid",
            "warning": "Sudden stiffening, jerking movements, loss of awareness, or staring spells. A seizure lasting more than 5 minutes or repeated seizures is an emergency.",
            "emergency_help_note": "Call 112 if the seizure lasts over 5 minutes, repeats without recovery, causes injury, occurs in water, or is the person's first-ever seizure.",
            "illustration_key": "seizures",
            "steps": [
                ("Stay calm, time the seizure, and clear hard or sharp objects away from the person.", "Do NOT restrain or hold down the person's movements."),
                ("Place something soft (folded jacket or cushion) under their head and loosen tight clothing around the neck.", "Do NOT put spoons, fingers, cloth, shoes, or keys into the person's mouth, and do NOT force them to smell shoes/onions."),
                ("Once the jerking stops, gently turn the person onto their side (recovery position) to keep the airway clear.", "Do NOT offer water or medicine until they are fully awake and alert."),
                ("Stay with them calmly until full consciousness returns and explain what happened.", "Do NOT crowd around the person."),
            ],
        },
        {
            "category": "seizures",
            "language": "hi",
            "title": "मिर्गी या दौरे (सीज़र) — सुरक्षित प्राथमिक उपचार",
            "warning": "अचानक शरीर अकड़ना, झटके आना या बेहोश होना। 5 मिनट से अधिक चलने वाला दौरा या बार-बार दौरा आना गंभीर आपातकाल है।",
            "emergency_help_note": "यदि दौरा 5 मिनट से ज्यादा चले, बार-बार आए, चोट लगे, या पहली बार दौरा पड़ा हो तो तुरंत 112 पर कॉल करें।",
            "illustration_key": "seizures",
            "steps": [
                ("शांत रहें, दौरे का समय नोट करें और आसपास से सख्त या नुकीली वस्तुएं हटा दें।", "व्यक्ति के हाथ-पैर को जबरदस्ती दबाकर या पकड़कर न रोकें।"),
                ("सिर के नीचे कोई नरम कपड़ा या तकिया रखें और गले के तंग कपड़े ढीले कर दें।", "मुंह में चम्मच, उंगली, कपड़ा न डालें और जूता या प्याज सुंघाने जैसे मिथक न अपनाएं।"),
                ("झटके रुकने के बाद व्यक्ति को धीरे से एक करवट (रिकवरी पोजिशन) में लिटा दें ताकि सांस की नली साफ रहे।", "पूरी तरह होश में आने से पहले पानी या कोई दवा न दें।"),
                ("पूरी तरह सामान्य होने तक पास रहें और उन्हें शांत रखकर सहारा दें।", "व्यक्ति के चारों ओर भीड़ न लगाएं।"),
            ],
        },
        {
            "category": "poisoning",
            "language": "en",
            "title": "Suspected Poisoning — Emergency Response",
            "warning": "Nausea, vomiting, burns around the mouth, chemical smell, drowsiness, breathing difficulty, or seizures after swallowing, inhaling, or touching a toxic substance.",
            "emergency_help_note": "Call 112 immediately. Keep the container, label, or substance sample safely to show hospital doctors.",
            "illustration_key": "poisoning",
            "steps": [
                ("Check scene safety first (e.g., move to fresh air for gas/fume exposure without endangering yourself).", "Do NOT enter an enclosed toxic fume area without safety protection."),
                ("Call 112 immediately and share the person's age, symptoms, suspected substance, and approximate time/amount.", "Do NOT induce vomiting or give salt water, milk, or home antidotes unless explicitly told by a doctor."),
                ("If poison splashed on skin or eyes, remove contaminated clothing carefully and flush continuously with clean running water for 15–20 minutes.", "Do NOT neutralize acids/alkalis on skin with other chemicals."),
                ("If unconscious but breathing normally, place in the recovery position; if breathing stops, begin CPR.", "Do NOT throw away the poison bottle or medicine strip—doctors need it for treatment."),
            ],
        },
        {
            "category": "poisoning",
            "language": "hi",
            "title": "विषाक्तता (जहर या रसायन निगलना) — प्राथमिक उपचार",
            "warning": "उल्टी, मुंह के पास जलन, रसायन की गंध, अत्यधिक नींद, सांस लेने में दिक्कत या बेहोशी विषाक्तता के गंभीर संकेत हैं।",
            "emergency_help_note": "तुरंत 112 पर कॉल करें और संदिग्ध बोतल, पैकेट या दवा का पत्ता डॉक्टर को दिखाने के लिए साथ रखें।",
            "illustration_key": "poisoning",
            "steps": [
                ("पहले अपनी और मरीज की सुरक्षा सुनिश्चित करें; गैस या धुएं के मामले में तुरंत ताजी हवा में ले जाएं।", "बिना सुरक्षा के जहरीली गैस वाले बंद कमरे में न जाएं।"),
                ("तुरंत 112 पर कॉल करें और मरीज की उम्र, संदिग्ध पदार्थ, मात्रा और समय की जानकारी दें।", "डॉक्टर की सलाह के बिना उल्टी न करवाएं और न ही नमक का पानी, दूध या घरेलू नुस्खे दें।"),
                ("यदि रसायन त्वचा या आंखों पर गिरा हो तो दूषित कपड़े हटाकर 15–20 मिनट तक साफ बहते पानी से धोएं।", "त्वचा पर किसी अन्य रसायन से बेअसर करने की कोशिश न करें।"),
                ("यदि व्यक्ति बेहोश है लेकिन सांस चल रही है तो करवट लिटाएं; सांस रुकने पर CPR शुरू करें।", "जहर की शीशी या रैपर न फेंकें, यह सही इलाज के लिए जरूरी है।"),
            ],
        },
        {
            "category": "injuries",
            "language": "en",
            "title": "Fractures, Sprains & Head Injuries — First Aid",
            "warning": "Visible limb deformity, inability to move/bear weight, open bone wound, or after a head impact: confusion, repeated vomiting, severe headache, or drowsiness.",
            "emergency_help_note": "Call 112 immediately for suspected head, neck, spine, or open/severe fractures.",
            "illustration_key": "injuries",
            "steps": [
                ("Keep the injured person still and support the injured limb in the position found using padding or a gentle sling.", "Do NOT try to straighten, push back, or massage a suspected broken bone."),
                ("For minor sprains/strains, rest the joint and apply a cold pack wrapped in a cloth for 15–20 minutes.", "Do NOT place bare ice directly on skin or apply heat in the first 48 hours."),
                ("If there is an open fracture, cover the wound gently with sterile gauze and apply pressure around—not directly onto—protruding bone.", "Do NOT wash deep open fractures aggressively or move a person with suspected spine/neck injury unless in immediate danger."),
                ("Monitor alertness and breathing closely until medical evaluation is completed.", "Do NOT ignore worsening headache or drowsiness after a head bump."),
            ],
        },
        {
            "category": "injuries",
            "language": "hi",
            "title": "हड्डी टूटना, मोच और सिर की चोट — प्राथमिक उपचार",
            "warning": "अंग का टेढ़ा दिखना, हिलाने में तेज दर्द, खुली हड्डी का घाव, या सिर की चोट के बाद चक्कर, बार-बार उल्टी या सुस्ती गंभीर संकेत हैं।",
            "emergency_help_note": "सिर, गर्दन, रीढ़ की चोट या गंभीर फ्रैक्चर की आशंका में तुरंत 112 पर कॉल करें।",
            "illustration_key": "injuries",
            "steps": [
                ("घायल व्यक्ति को स्थिर रखें और चोटिल अंग को उसी स्थिति में नरम कपड़े या स्लिंग से सहारा दें।", "टूटी हुई हड्डी को सीधा करने, बैठाने या मालिश करने की कोशिश न करें।"),
                ("सामान्य मोच में अंग को आराम दें और कपड़े में लिपटी बर्फ की सिकाई 15–20 मिनट तक करें।", "बर्फ सीधे त्वचा पर न रखें और शुरुआती 48 घंटों में गर्म सिकाई न करें।"),
                ("खुले फ्रैक्चर में घाव को साफ गॉज से ढकें और हड्डी के चारों ओर हल्का दबाव दें।", "रीढ़ या गर्दन की चोट की आशंका होने पर मरीज को अनावश्यक न हिलाएं।"),
                ("चिकित्सा जांच होने तक व्यक्ति के होश और सांस पर लगातार नजर रखें।", "सिर पर चोट के बाद बढ़ती सुस्ती या उल्टी को नजरअंदाज न करें।"),
            ],
        },
    ]

    for g in guides:
        cursor.execute(
            """
            SELECT guide_id FROM First_Aid_Guides
            WHERE category = %s AND language = %s AND version = '1.0'
            """,
            (g["category"], g["language"]),
        )
        row = cursor.fetchone()
        if row:
            guide_id = row["guide_id"]
        else:
            cursor.execute(
                """
                INSERT INTO First_Aid_Guides
                    (title, category, language, warning, emergency_help_note,
                     illustration_key, review_date, version, review_status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, '1.0', 'approved')
                """,
                (
                    g["title"],
                    g["category"],
                    g["language"],
                    g["warning"],
                    g["emergency_help_note"],
                    g["illustration_key"],
                    review_dt,
                ),
            )
            guide_id = cursor.lastrowid

        for idx, (instruction, avoid_note) in enumerate(g["steps"], start=1):
            cursor.execute(
                """
                INSERT IGNORE INTO First_Aid_Steps (guide_id, sequence_no, instruction, avoid_note)
                VALUES (%s, %s, %s, %s)
                """,
                (guide_id, idx, instruction, avoid_note),
            )


def seed_pharmacies_and_inventory(cursor, user_ids: dict, medicine_ids: dict) -> dict:
    pharma1 = user_ids["hazratganj.pharmacy@mediswitch.local"]
    pharma2 = user_ids["gomtinagar.pharmacy@mediswitch.local"]

    pharmacies = [
        (
            pharma1,
            "Hazratganj Medico & Wellness",
            "Shop 14, Mahatma Gandhi Marg, Hazratganj, Lucknow, UP 226001",
            "Hazratganj",
            "Lucknow",
            26.846700,
            80.946200,
            "+91-522-4011201",
            "UP-LKO-20B-2026-0101",
            "verified",
            "30-45 mins (Hazratganj & nearby)",
        ),
        (
            pharma2,
            "Gomti Nagar Care Pharmacy",
            "B-12, Vibhuti Khand, Gomti Nagar, Lucknow, UP 226010",
            "Gomti Nagar",
            "Lucknow",
            26.861500,
            81.003100,
            "+91-522-4011202",
            "UP-LKO-20B-2026-0102",
            "verified",
            "35-50 mins (Gomti Nagar & Patrakarpuram)",
        ),
        (
            pharma1,
            "Aliganj Jan Seva Medical Store",
            "Sector H Main Market, Aliganj, Lucknow, UP 226024",
            "Aliganj",
            "Lucknow",
            26.892000,
            80.944500,
            "+91-522-4011203",
            "UP-LKO-20B-2026-0103",
            "verified",
            "40-55 mins (Aliganj & Jankipuram)",
        ),
        (
            pharma2,
            "Indira Nagar HealthPlus Pharmacy",
            "Near Munshi Pulia Metro, Sector 14, Indira Nagar, Lucknow, UP 226016",
            "Indira Nagar",
            "Lucknow",
            26.885100,
            80.996500,
            "+91-522-4011204",
            "UP-LKO-20B-2026-0104",
            "verified",
            "30-45 mins (Indira Nagar & Polytechnic)",
        ),
        (
            pharma1,
            "Jankipuram Lifeline Chemist",
            "Plot 7, Sector F, Jankipuram Extension, Lucknow, UP 226021",
            "Jankipuram",
            "Lucknow",
            26.924500,
            80.954000,
            "+91-522-4011205",
            "UP-LKO-20B-2026-0105",
            "pending",
            "Pending admin verification",
        ),
    ]

    pharmacy_ids = {}
    for p in pharmacies:
        cursor.execute("SELECT pharmacy_id FROM Pharmacies WHERE licence_reference = %s", (p[8],))
        row = cursor.fetchone()
        if row:
            pharmacy_ids[p[1]] = row["pharmacy_id"]
        else:
            cursor.execute(
                """
                INSERT INTO Pharmacies
                    (owner_user_id, name, address, area_locality, city, latitude, longitude,
                     contact, licence_reference, verification_status, estimated_fulfilment)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                p,
            )
            pharmacy_ids[p[1]] = cursor.lastrowid

    inventory_rows = [
        ("Hazratganj Medico & Wellness", "Dolo 650", 85, 33.50),
        ("Hazratganj Medico & Wellness", "Calpol 650", 40, 30.90),
        ("Hazratganj Medico & Wellness", "Jan Aushadhi Paracetamol 650", 60, 11.00),
        ("Hazratganj Medico & Wellness", "Augmentin 625 Duo", 25, 220.00),
        ("Hazratganj Medico & Wellness", "Moxikind-CV 625", 35, 165.00),
        ("Hazratganj Medico & Wellness", "Combiflam", 50, 44.00),
        ("Hazratganj Medico & Wellness", "Pan 40", 45, 152.00),
        ("Hazratganj Medico & Wellness", "Cetzine 10", 70, 21.00),
        ("Hazratganj Medico & Wellness", "Glycomet 500", 55, 32.00),
        ("Hazratganj Medico & Wellness", "Azithral 500", 30, 118.00),
        ("Hazratganj Medico & Wellness", "Electral ORS Powder", 120, 22.00),
        ("Gomti Nagar Care Pharmacy", "Dolo 650", 100, 33.76),
        ("Gomti Nagar Care Pharmacy", "Jan Aushadhi Paracetamol 650", 90, 11.00),
        ("Gomti Nagar Care Pharmacy", "Crocin Advance 500", 60, 20.50),
        ("Gomti Nagar Care Pharmacy", "Augmentin 625 Duo", 30, 223.00),
        ("Gomti Nagar Care Pharmacy", "Jan Aushadhi Amoxycillin + Clavulanate 625", 45, 68.00),
        ("Gomti Nagar Care Pharmacy", "Ibugesic Plus", 40, 32.00),
        ("Gomti Nagar Care Pharmacy", "Pan 40", 60, 155.00),
        ("Gomti Nagar Care Pharmacy", "Jan Aushadhi Pantoprazole 40", 80, 16.00),
        ("Gomti Nagar Care Pharmacy", "Glycomet 500 SR", 45, 44.00),
        ("Gomti Nagar Care Pharmacy", "Jan Aushadhi Azithromycin 500", 50, 42.00),
        ("Aliganj Jan Seva Medical Store", "Jan Aushadhi Paracetamol 650", 150, 11.00),
        ("Aliganj Jan Seva Medical Store", "Dolo 650", 40, 33.76),
        ("Aliganj Jan Seva Medical Store", "Jan Aushadhi Amoxycillin + Clavulanate 625", 70, 68.00),
        ("Aliganj Jan Seva Medical Store", "Jan Aushadhi Pantoprazole 40", 110, 16.00),
        ("Aliganj Jan Seva Medical Store", "Jan Aushadhi Cetirizine 10", 140, 4.50),
        ("Aliganj Jan Seva Medical Store", "Jan Aushadhi Metformin 500 IR", 95, 9.00),
        ("Aliganj Jan Seva Medical Store", "Jan Aushadhi Azithromycin 500", 60, 42.00),
        ("Aliganj Jan Seva Medical Store", "Electral ORS Powder", 80, 21.50),
        ("Indira Nagar HealthPlus Pharmacy", "Calpol 650", 65, 30.50),
        ("Indira Nagar HealthPlus Pharmacy", "Calpol Paediatric Suspension 250", 35, 46.50),
        ("Indira Nagar HealthPlus Pharmacy", "Moxikind-CV 625", 40, 168.00),
        ("Indira Nagar HealthPlus Pharmacy", "Combiflam", 75, 44.50),
        ("Indira Nagar HealthPlus Pharmacy", "Cetzine 10", 90, 20.50),
        ("Indira Nagar HealthPlus Pharmacy", "Glycomet 500", 60, 31.50),
        ("Indira Nagar HealthPlus Pharmacy", "Azithral 500", 25, 119.50),
    ]

    for pharm_name, med_brand, qty, price in inventory_rows:
        cursor.execute(
            """
            INSERT IGNORE INTO Inventory (pharmacy_id, medicine_id, stock_quantity, listed_price)
            VALUES (%s, %s, %s, %s)
            """,
            (pharmacy_ids[pharm_name], medicine_ids[med_brand], qty, price),
        )

    return pharmacy_ids


def seed_audit_logs(cursor, user_ids: dict):
    admin_id = user_ids["admin@mediswitch.local"]
    cursor.execute("SELECT COUNT(*) AS cnt FROM Audit_Logs")
    if cursor.fetchone()["cnt"] == 0:
        logs = [
            (admin_id, "SEED_MEDICINES", "Medicines", "ALL", "Loaded 23 curated Indian sample medicine records with prices and sources."),
            (admin_id, "SEED_FIRST_AID", "First_Aid_Guides", "ALL", "Loaded 16 reviewed bilingual (EN/HI) first-aid guides across 8 categories."),
            (admin_id, "VERIFY_PHARMACIES", "Pharmacies", "1-4", "Marked 4 sample Lucknow pharmacies as verified; 1 kept pending for demo."),
        ]
        cursor.executemany(
            """
            INSERT INTO Audit_Logs (user_id, action, record_type, record_id, details)
            VALUES (%s, %s, %s, %s, %s)
            """,
            logs,
        )


def main():
    parser = argparse.ArgumentParser(description="Seed MediSwitch MySQL database.")
    parser.add_argument("--reset", action="store_true", help="Truncate all tables before seeding.")
    args = parser.parse_args()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            if args.reset:
                print("Resetting all MediSwitch tables...")
                reset_tables(cursor)
            user_ids = seed_users(cursor)
            medicine_ids = seed_medicines_and_prices(cursor)
            seed_first_aid(cursor)
            pharmacy_ids = seed_pharmacies_and_inventory(cursor, user_ids, medicine_ids)
            seed_audit_logs(cursor, user_ids)
        conn.commit()
        print(
            f"Seed complete: {len(user_ids)} users, {len(medicine_ids)} medicines, "
            f"16 bilingual first-aid guides, {len(pharmacy_ids)} Lucknow pharmacies."
        )
    except Exception as exc:
        conn.rollback()
        print(f"Seed FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
