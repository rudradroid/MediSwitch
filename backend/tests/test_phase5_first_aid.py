"""
MediSwitch Phase 5 - Automated Module B (Emergency First-Aid Library) Test Suite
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


def run_tests():
    sys.stdout.reconfigure(encoding="utf-8")
    client = APIClient()

    res = client.get("/api/first-aid/categories/")
    assert res.status_code == 200 and res.data["count"] == 8 and res.data["emergency_number"] == "112"

    res_en = client.get("/api/first-aid/guides/?language=en")
    res_hi = client.get("/api/first-aid/guides/?language=hi")
    assert res_en.status_code == 200 and res_en.data["count"] == 8
    assert res_hi.status_code == 200 and res_hi.data["count"] == 8

    alt_id = res_en.data["results"][0]["alternate_language_guide_id"]
    res_alt = client.get(f"/api/first-aid/guides/{alt_id}/")
    assert res_alt.status_code == 200 and res_alt.data["guide"]["language"] == "hi"

    print("ALL PHASE 5 MODULE B TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
