"""
MediSwitch Phase 8 - Master End-to-End Verification Runner
"""
import subprocess
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

SUITES = [
    ("Phase 1 — MySQL 15 Tables & Seed Integrity", [PYTHON, str(BACKEND_DIR / "database" / "verify_db.py")]),
    ("Django System Check", [PYTHON, str(BACKEND_DIR / "manage.py"), "check"]),
    ("Phase 2 — Auth, JWT, RBAC & Audit Logs", [PYTHON, str(BACKEND_DIR / "tests" / "test_phase2_auth.py")]),
    ("Phase 4 — Module A (Strict Substitute Finder)", [PYTHON, str(BACKEND_DIR / "tests" / "test_phase4_medicines.py")]),
    ("Phase 5 — Module B (Bilingual First-Aid Library)", [PYTHON, str(BACKEND_DIR / "tests" / "test_phase5_first_aid.py")]),
    ("Phase 6 — Module C (OpenCV + Tesseract OCR + PDF)", [PYTHON, str(BACKEND_DIR / "tests" / "test_phase6_prescriptions.py")]),
    ("Phase 7 — Module D (Lucknow Delivery & Rx Flow)", [PYTHON, str(BACKEND_DIR / "tests" / "test_phase7_delivery.py")]),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("=" * 78)
    print("MEDISWITCH MASTER END-TO-END VERIFICATION SUITE")
    print("=" * 78)

    results = []
    overall_ok = True
    t0 = time.time()

    for name, cmd in SUITES:
        print(f"\n>>> Running: {name}")
        start = time.time()
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        elapsed = time.time() - start
        passed = proc.returncode == 0
        results.append((name, passed, elapsed))

        if passed:
            print(f"    [PASS] {name} ({elapsed:.2f}s)")
        else:
            overall_ok = False
            print(f"    [FAIL] {name} (exit code {proc.returncode}, {elapsed:.2f}s)")
            if proc.stdout:
                print(proc.stdout.strip())
            if proc.stderr:
                print(proc.stderr.strip())

    total_time = time.time() - t0
    print("\n" + "=" * 78)
    print(f"  Passed: {sum(1 for _, ok, _ in results if ok)}/{len(results)} suites in {total_time:.2f}s")
    print("=" * 78)

    if not overall_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
