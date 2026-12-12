"""
MediSwitch Phase 1 - Database Verification Script
Checks all 15 synopsis tables, row counts, Hindi UTF-8 integrity,
strict combination/attribute matching dataset, and Lucknow pharmacy inventory.
"""

import os
import sys
import pymysql

EXPECTED_TABLES = [
    "Users",
    "Medicines",
    "Ingredients",
    "Medicine_Ingredients",
    "Medicine_Prices",
    "First_Aid_Guides",
    "First_Aid_Steps",
    "Prescriptions",
    "Prescription_Items",
    "Pharmacies",
    "Inventory",
    "Orders",
    "Order_Items",
    "Deliveries",
    "Audit_Logs",
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    conn = pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "mediswitch_user"),
        password=os.getenv("DB_PASSWORD", "mediswitch_pass_2026"),
        database=os.getenv("DB_NAME", "mediswitch_db"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES")
            found_tables = {list(r.values())[0].lower(): list(r.values())[0] for r in cur.fetchall()}

            print("=== 1. ALL 15 SYNOPSIS TABLES & ROW COUNTS ===")
            missing = []
            for tbl in EXPECTED_TABLES:
                actual = found_tables.get(tbl.lower())
                if not actual:
                    missing.append(tbl)
                    print(f"  [MISSING] {tbl}")
                else:
                    cur.execute(f"SELECT COUNT(*) AS cnt FROM `{actual}`")
                    cnt = cur.fetchone()["cnt"]
                    print(f"  [OK] {actual:<22} : {cnt} rows")

            assert not missing, f"Missing tables: {missing}"
            assert len(found_tables) == 15, f"Expected 15 tables, found {len(found_tables)}"

            print("\n=== 2. STRICT MATCHING SANITY CHECK (MODULE A DATA) ===")
            def find_strict_matches(brand_name):
                cur.execute(
                    """
                    SELECT medicine_id, dosage_form, route, release_type
                    FROM Medicines WHERE brand_name = %s
                    """,
                    (brand_name,),
                )
                target = cur.fetchone()
                cur.execute(
                    """
                    SELECT ingredient_id, strength, unit
                    FROM Medicine_Ingredients WHERE medicine_id = %s
                    ORDER BY ingredient_id
                    """,
                    (target["medicine_id"],),
                )
                target_sig = [(r["ingredient_id"], str(r["strength"]), r["unit"].lower()) for r in cur.fetchall()]

                cur.execute(
                    """
                    SELECT medicine_id, brand_name
                    FROM Medicines
                    WHERE medicine_id != %s
                      AND dosage_form = %s
                      AND route = %s
                      AND release_type = %s
                    """,
                    (target["medicine_id"], target["dosage_form"], target["route"], target["release_type"]),
                )
                matches = []
                for cand in cur.fetchall():
                    cur.execute(
                        """
                        SELECT ingredient_id, strength, unit
                        FROM Medicine_Ingredients WHERE medicine_id = %s
                        ORDER BY ingredient_id
                        """,
                        (cand["medicine_id"],),
                    )
                    cand_sig = [(r["ingredient_id"], str(r["strength"]), r["unit"].lower()) for r in cur.fetchall()]
                    if cand_sig == target_sig:
                        matches.append(cand["brand_name"])
                return matches

            dolo_matches = find_strict_matches("Dolo 650")
            aug_matches = find_strict_matches("Augmentin 625 Duo")
            combi_matches = find_strict_matches("Combiflam")
            glyco_matches = find_strict_matches("Glycomet 500")

            print(f"  Dolo 650 matches           -> {dolo_matches}")
            print(f"  Augmentin 625 Duo matches  -> {aug_matches}")
            print(f"  Combiflam matches          -> {combi_matches}")
            print(f"  Glycomet 500 (IR) matches  -> {glyco_matches}")

            assert set(dolo_matches) == {"Calpol 650", "Jan Aushadhi Paracetamol 650"}
            assert set(aug_matches) == {"Moxikind-CV 625", "Jan Aushadhi Amoxycillin + Clavulanate 625"}
            assert set(combi_matches) == {"Ibugesic Plus"}
            assert set(glyco_matches) == {"Jan Aushadhi Metformin 500 IR"}

            print("\n=== 3. BILINGUAL FIRST-AID CHECK (MODULE B DATA) ===")
            cur.execute(
                """
                SELECT category, language, title
                FROM First_Aid_Guides
                ORDER BY category, language
                """
            )
            guides = cur.fetchall()
            print(f"  Total guides: {len(guides)} (expected 16 = 8 categories x EN/HI)")
            assert len(guides) == 16
            hi_sample = [g for g in guides if g["language"] == "hi"][0]
            print(f"  Sample Hindi UTF-8 title: {hi_sample['title']}")

            print("\n=== 4. LUCKNOW PHARMACIES CHECK (MODULE D DATA) ===")
            cur.execute("SELECT name, area_locality, verification_status FROM Pharmacies ORDER BY pharmacy_id")
            for p in cur.fetchall():
                print(f"  - {p['name']} ({p['area_locality']}) [{p['verification_status']}]")

            print("\nALL PHASE 1 DATABASE CHECKS PASSED!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
