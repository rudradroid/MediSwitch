"""
MediSwitch Phase 4 - Automated Module A (Generic Medicine Substitute Finder) Test Suite
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mediswitch_api.settings")

import django

django.setup()

from rest_framework.test import APIClient
from core.models import AuditLog, Medicine


def get_med_id(client, brand_query):
    res = client.get(f"/api/medicines/?q={brand_query}")
    assert res.status_code == 200
    for item in res.data["results"]:
        if item["brand_name"].lower() == brand_query.lower():
            return item["medicine_id"]
    raise AssertionError(f"Medicine not found: {brand_query}")


def run_tests():
    client = APIClient()

    print("1. Testing brand, generic, and active-ingredient search ...")
    res_brand = client.get("/api/medicines/?q=Dolo")
    assert res_brand.status_code == 200 and res_brand.data["count"] >= 1
    res_ing = client.get("/api/medicines/?q=Clavulanic Acid")
    assert res_ing.status_code == 200 and res_ing.data["count"] == 4
    print("   [OK] Search verified.")

    print("2. Testing strict single-ingredient match + near-miss exclusions (Dolo 650) ...")
    dolo_id = get_med_id(client, "Dolo 650")
    res = client.get(f"/api/medicines/{dolo_id}/substitutes/")
    assert res.status_code == 200
    match_brands = [m["brand_name"] for m in res.data["potential_matches"]]
    excl_brands = {m["brand_name"]: m["mismatch_reasons"] for m in res.data["excluded_near_matches"]}
    assert set(match_brands) == {"Jan Aushadhi Paracetamol 650", "Calpol 650"}
    assert "Crocin Advance 500" in excl_brands and "Dolopar 650 SR" in excl_brands
    print("   [OK] Dolo 650 strict match verified.")

    print("3. Testing strict combination match (Augmentin 625 Duo) ...")
    aug_id = get_med_id(client, "Augmentin 625 Duo")
    res = client.get(f"/api/medicines/{aug_id}/substitutes/")
    match_brands = [m["brand_name"] for m in res.data["potential_matches"]]
    excl_brands = [m["brand_name"] for m in res.data["excluded_near_matches"]]
    assert set(match_brands) == {"Jan Aushadhi Amoxycillin + Clavulanate 625", "Moxikind-CV 625"}
    assert "Moxikind-CV 375" in excl_brands
    print("   [OK] Augmentin 625 Duo strict combination match verified.")

    print("4. Testing combination strength mismatch rejection (Combiflam) ...")
    combi_id = get_med_id(client, "Combiflam")
    res = client.get(f"/api/medicines/{combi_id}/substitutes/")
    assert [m["brand_name"] for m in res.data["potential_matches"]] == ["Ibugesic Plus"]
    assert "Flexon-Extra Sample 900" in [m["brand_name"] for m in res.data["excluded_near_matches"]]
    print("   [OK] Combiflam verified.")

    print("5. Testing release-type isolation (Glycomet 500 IR vs SR) ...")
    glyco_id = get_med_id(client, "Glycomet 500")
    res = client.get(f"/api/medicines/{glyco_id}/substitutes/")
    assert [m["brand_name"] for m in res.data["potential_matches"]] == ["Jan Aushadhi Metformin 500 IR"]
    assert "Glycomet 500 SR" in [m["brand_name"] for m in res.data["excluded_near_matches"]]
    print("   [OK] Release-type isolation verified.")

    print("6. Testing per-unit price omission when pack unit_count is NULL (Electral ORS) ...")
    ors_id = get_med_id(client, "Electral ORS Powder")
    res = client.get(f"/api/medicines/{ors_id}/")
    assert res.data["medicine"]["latest_price"]["per_unit_price"] is None
    print("   [OK] Non-unitized per-unit omission verified.")

    print("\nALL PHASE 4 MODULE A TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
