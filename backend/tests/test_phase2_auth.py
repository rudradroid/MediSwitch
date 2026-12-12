"""
MediSwitch Phase 2 - Automated Backend & Auth API Verification Suite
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
from core.models import AuditLog, User


def run_tests():
    client = APIClient()

    print("1. Testing GET /api/health/ ...")
    res = client.get("/api/health/")
    assert res.status_code == 200, res.data
    assert res.data["status"] == "ok"
    assert res.data["table_count"] == 15, f"Expected 15 tables, got {res.data['table_count']}"
    print(f"   [OK] Health check passed ({res.data['table_count']} MySQL tables confirmed).")

    print("2. Testing POST /api/auth/login/ with seeded Admin (email) ...")
    res = client.post(
        "/api/auth/login/",
        {"identifier": "admin@mediswitch.local", "password": "Admin@123"},
        format="json",
    )
    assert res.status_code == 200, res.data
    admin_access = res.data["tokens"]["access"]
    admin_refresh = res.data["tokens"]["refresh"]
    assert res.data["user"]["role"] == "admin"
    print("   [OK] Admin login with PBKDF2-SHA256 seed hash succeeded.")

    print("3. Testing POST /api/auth/login/ with seeded Patient (mobile) ...")
    res = client.post(
        "/api/auth/login/",
        {"identifier": "9839000004", "password": "User@123"},
        format="json",
    )
    assert res.status_code == 200, res.data
    user_access = res.data["tokens"]["access"]
    assert res.data["user"]["role"] == "user"
    print("   [OK] Patient mobile login succeeded.")

    print("4. Testing POST /api/auth/login/ with wrong password (must return 401) ...")
    res = client.post(
        "/api/auth/login/",
        {"identifier": "rudra@mediswitch.local", "password": "WrongPassword!"},
        format="json",
    )
    assert res.status_code == 401
    print("   [OK] Wrong password rejected with 401.")

    print("5. Testing GET /api/auth/me/ ...")
    client.credentials()
    res = client.get("/api/auth/me/")
    assert res.status_code in (401, 403)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_access}")
    res = client.get("/api/auth/me/")
    assert res.status_code == 200 and res.data["user"]["email"] == "rudra@mediswitch.local"
    print("   [OK] /api/auth/me/ auth check passed.")

    print("6. Testing RBAC on /api/audit-logs/ & /api/admin/users/ ...")
    res = client.get("/api/audit-logs/")
    assert res.status_code == 403
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_access}")
    res = client.get("/api/audit-logs/")
    assert res.status_code == 200 and res.data["count"] >= 4
    res_users = client.get("/api/admin/users/")
    assert res_users.status_code == 200 and "password_hash" not in res_users.data["results"][0]
    print("   [OK] RBAC enforced.")

    print("7. Testing POST /api/auth/refresh/ ...")
    client.credentials()
    res = client.post("/api/auth/refresh/", {"refresh": admin_refresh}, format="json")
    assert res.status_code == 200 and "access" in res.data
    print("   [OK] JWT refresh token flow passed.")

    print("8. Testing POST /api/auth/register/ (new user + cleanup) ...")
    test_email = "phase2_verify_temp@mediswitch.local"
    User.objects.filter(email=test_email).delete()
    res = client.post(
        "/api/auth/register/",
        {
            "name": "Phase2 Verify User",
            "email": test_email,
            "mobile": "9839999999",
            "password": "TestPassword@123",
            "role": "user",
        },
        format="json",
    )
    assert res.status_code == 201, res.data
    new_uid = res.data["user"]["user_id"]

    res_admin_try = client.post(
        "/api/auth/register/",
        {"name": "Sneaky Admin", "email": "sneaky@mediswitch.local", "password": "TestPassword@123", "role": "admin"},
        format="json",
    )
    assert res_admin_try.status_code == 400

    AuditLog.objects.filter(record_id=str(new_uid), action="USER_REGISTER").delete()
    User.objects.filter(user_id=new_uid).delete()
    AuditLog.objects.filter(action="USER_LOGIN_FAILED", details__icontains="rudra@mediswitch.local").delete()
    print("   [OK] Registration passed and self-admin escalation blocked (400).")
    print("\nALL PHASE 2 BACKEND & AUTH TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
