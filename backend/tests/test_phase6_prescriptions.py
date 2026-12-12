"""
MediSwitch Phase 6 - Automated Module C (Prescription Analyzer) Test Suite
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mediswitch_api.settings")

import django

django.setup()

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from core.models import AuditLog

SAMPLES_DIR = BACKEND_DIR / "sample_prescriptions"


def upload_sample(client, filename: str, content_type: str):
    fpath = SAMPLES_DIR / filename
    assert fpath.exists(), f"Missing sample file: {fpath}. Run generate_sample_prescriptions.py first."
    upload = SimpleUploadedFile(filename, fpath.read_bytes(), content_type=content_type)
    return client.post("/api/prescriptions/analyze/", {"file": upload}, format="multipart")


def run_tests():
    client = APIClient()
    created_ids = []

    res_unauth = upload_sample(client, "sample_rx_fever_infection.png", "image/png")
    assert res_unauth.status_code in (401, 403)

    login_user = client.post("/api/auth/login/", {"identifier": "rudra@mediswitch.local", "password": "User@123"}, format="json")
    user_token = login_user.data["tokens"]["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_token}")

    res_png = upload_sample(client, "sample_rx_fever_infection.png", "image/png")
    assert res_png.status_code == 201
    rx1 = res_png.data["prescription"]
    created_ids.append(rx1["prescription_id"])

    res_pdf = upload_sample(client, "sample_rx_digital.pdf", "application/pdf")
    assert res_pdf.status_code == 201
    created_ids.append(res_pdf.data["prescription"]["prescription_id"])

    res_blur = upload_sample(client, "sample_rx_blurry_uncertain.png", "image/png")
    assert res_blur.status_code == 201
    created_ids.append(res_blur.data["prescription"]["prescription_id"])
    assert any(i["is_uncertain"] for i in res_blur.data["prescription"]["items"])

    for pid in created_ids:
        client.delete(f"/api/prescriptions/{pid}/")
        AuditLog.objects.filter(record_type="Prescriptions", record_id=str(pid)).delete()

    print("ALL PHASE 6 MODULE C TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
