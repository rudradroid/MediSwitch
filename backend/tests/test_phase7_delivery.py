"""
MediSwitch Phase 7 - Automated Module D (Medicine Delivery System) Test Suite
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
from core.models import AuditLog, Inventory, Medicine, Order, Pharmacy

SAMPLES_DIR = BACKEND_DIR / "sample_prescriptions"


def login_token(client, identifier, password):
    res = client.post("/api/auth/login/", {"identifier": identifier, "password": password}, format="json")
    return res.data["tokens"]["access"]


def run_tests():
    client = APIClient()
    res = client.get("/api/delivery/pharmacies/?lat=26.8615&lng=81.0031")
    assert res.status_code == 200 and res.data["count"] == 4

    hazratganj = Pharmacy.objects.get(area_locality="Hazratganj")
    augmentin = Medicine.objects.get(brand_name="Augmentin 625 Duo")
    inv_before = Inventory.objects.get(pharmacy=hazratganj, medicine=augmentin)
    orig_stock = inv_before.stock_quantity

    user_token = login_token(client, "rudra@mediswitch.local", "User@123")
    pharma1_token = login_token(client, "hazratganj.pharmacy@mediswitch.local", "Pharma@123")

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_token}")
    res_block = client.post(
        "/api/delivery/orders/",
        {
            "pharmacy_id": hazratganj.pharmacy_id,
            "delivery_address": "University of Lucknow",
            "payment_method": "COD",
            "items": [{"medicine_id": augmentin.medicine_id, "quantity": 1}],
        },
        format="json",
    )
    assert res_block.status_code == 400

    sample_png = SAMPLES_DIR / "sample_rx_fever_infection.png"
    upload = SimpleUploadedFile("rx_order_test.png", sample_png.read_bytes(), content_type="image/png")
    rx_id = client.post("/api/prescriptions/analyze/", {"file": upload}, format="multipart").data["prescription"]["prescription_id"]

    order_id = client.post(
        "/api/delivery/orders/",
        {
            "pharmacy_id": hazratganj.pharmacy_id,
            "delivery_address": "University of Lucknow",
            "payment_method": "COD",
            "prescription_id": rx_id,
            "items": [{"medicine_id": augmentin.medicine_id, "quantity": 1}],
        },
        format="json",
    ).data["order"]["order_id"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {pharma1_token}")
    for st in ["accepted", "packed", "dispatched", "delivered"]:
        res_st = client.patch(f"/api/delivery/orders/{order_id}/status/", {"order_status": st}, format="json")
        assert res_st.status_code == 200

    inv_after = Inventory.objects.get(pharmacy=hazratganj, medicine=augmentin)
    inv_after.stock_quantity = orig_stock
    inv_after.save(update_fields=["stock_quantity"])
    Order.objects.filter(order_id=order_id).delete()
    AuditLog.objects.filter(record_type="Orders", record_id=str(order_id)).delete()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_token}")
    client.delete(f"/api/prescriptions/{rx_id}/")
    AuditLog.objects.filter(record_type="Prescriptions", record_id=str(rx_id)).delete()
    print("ALL PHASE 7 MODULE D TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
