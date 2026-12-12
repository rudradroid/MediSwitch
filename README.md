# MediSwitch

**A Smart Medicine Comparison, Prescription Analysis, Medicine Delivery, and Emergency First-Aid Assistance Platform**

> **BCA Project Prototype (2026–2027)** — University of Lucknow, Faculty of Engineering & Technology  
> **Team:** Ayush Jaiswal (Group Leader), Rudra Pratap Srivastava, Pratyush Sharma, Viral Kumar, Pritam Mishra  
> **Authoritative Specification:** `docs/Projec.docx`

---

## Safety & Scope Disclaimer
MediSwitch is an educational **information and coordination prototype**. It does **not** diagnose diseases, prescribe medicines, authorize medicine substitution, independently approve unclear prescriptions, guarantee equivalence, or operate live unlicensed medicine dispensing. Always consult a qualified doctor or licensed pharmacist. In life-threatening emergencies in India, **dial 112 immediately**.

---

## Core Modules

1. **Module A — Generic Medicine Substitute Finder (`/medicines`)**
   - Search by brand name, generic name, or active ingredient with dosage form & release-type filters.
   - **Strict matching engine:** matches only medicines with identical active ingredients, exact strengths (all ingredients for combinations like *Augmentin 625 Duo* & *Combiflam*), dosage form, route, and release type (e.g., *Immediate Release* vs *Sustained Release*).
   - Transparent price & pack comparison with source attribution, last-updated date, reliable per-unit cost only, and an **Excluded Near-Matches** safety explainer panel.
2. **Module B — Emergency First-Aid Library (`/first-aid`)**
   - All **8 emergency categories** (`burns`, `bleeding`, `choking`, `cardiac_arrest`, `stroke`, `seizures`, `poisoning`, `injuries`) in **English & हिंदी (Hindi)**.
   - Warning signs, ordered steps, **"What to Avoid"** callouts, custom SVG illustrations, **Web Speech API** voice reading, **PWA offline caching**, and prominent **112** emergency access.
3. **Module C — Prescription Analyzer (`/prescriptions`)**
   - Upload PNG/JPG/WEBP images or PDFs, or capture via device camera.
   - **OpenCV preprocessing** (resize, Non-Local Means denoise, deskew/alignment check, Otsu thresholding) with side-by-side **Original vs. Preprocessed** preview.
   - **Tesseract OCR** extraction with word-level confidence, database medicine matching, explicit **uncertainty flags** (never silently infers missing dosage), and mandatory user review/edit confirmation.
   - Includes a generator (`backend/sample_prescriptions/generate_sample_prescriptions.py`) run automatically during `setup.ps1` to create 5 ready-to-upload test prescriptions (4 PNGs + 1 PDF).
4. **Module D — Medicine Delivery System (`/delivery` & `/pharmacy-dashboard`)**
   - Pharmacy-partner model with sample Lucknow pharmacies (Hazratganj, Gomti Nagar, Aliganj, Indira Nagar, plus a pending Jankipuram pharmacy for Admin verification).
   - Location-based discovery (Lucknow presets + browser GPS + Haversine distance sorting), live stock/price management, cart, **mandatory prescription attachment for Rx medicines**, COD / prototype online payment, and 6-stage fulfilment tracking (`requested` → `verification_pending` → `accepted` → `packed` → `dispatched` → `delivered`).
5. **Security & Admin Panel (`/admin`)**
   - PBKDF2-SHA256 password hashing, JWT Bearer authentication (login by email or mobile), Role-Based Access Control (`user`, `pharmacy`, `admin`), pharmacy licence approval, and `Audit_Logs`.

---

## Tech Stack
- **Frontend (`frontend/`):** React.js, Bootstrap 5, HTML, CSS, JavaScript (native `fetch`, Web Speech API, PWA Service Worker)
- **Backend (`backend/`):** Python, Django 5, Django REST Framework, PyJWT, OpenCV, Tesseract OCR, PyMuPDF
- **Database:** MySQL 8.x (**15 tables** matching `docs/Projec.docx` Section 6.1)

---

## Teammate Quickstart (Run Locally on Any Windows Laptop in 5 Minutes)

### 1. Prerequisites
Install these 4 tools on your laptop (or via `winget`):
- **Python 3.11+** (`winget install Python.Python.3.13`)
- **Node.js 20+ LTS** (`winget install OpenJS.NodeJS.LTS`)
- **MySQL 8.4 Server** (`winget install Oracle.MySQL`) *(or XAMPP MySQL)*
- **Tesseract OCR 5.x** (`winget install UB-Mannheim.TesseractOCR` → keep default path `C:\Program Files\Tesseract-OCR`)

### 2. Clone & Run One-Click Setup
```powershell
git clone https://github.com/rudradroid/MediSwitch.git
cd MediSwitch
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
*(This automatically creates `backend/venv`, copies `.env.example` files, installs Python & npm dependencies, starts a portable local MySQL instance in `%LOCALAPPDATA%\mediswitch-mysql-data`, applies the 15-table `schema.sql`, seeds all sample data, and generates the 5 test prescriptions!)*

### 3. Launch MediSwitch in VS Code (3 PowerShell Terminals)
- **Terminal 1 — Local MySQL (`127.0.0.1:3306`):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\backend\database\start_mysql.ps1
  ```
- **Terminal 2 — Django REST API (`http://127.0.0.1:8000`):**
  ```powershell
  .\backend\venv\Scripts\python.exe .\backend\manage.py runserver 127.0.0.1:8000
  ```
- **Terminal 3 — React + Bootstrap Frontend (`http://127.0.0.1:5173`):**
  ```powershell
  npm.cmd --prefix .\frontend run dev
  ```

Open **http://127.0.0.1:5173** in your browser!

---

## Demo Login Accounts (1-Click Fill Available on `/login`)

| Role | Email | Mobile | Password |
|---|---|---|---|
| **Admin** | `admin@mediswitch.local` | `9839000001` | `Admin@123` |
| **Pharmacy 1 (Hazratganj)** | `hazratganj.pharmacy@mediswitch.local` | `9839000002` | `Pharma@123` |
| **Pharmacy 2 (Gomti Nagar)** | `gomtinagar.pharmacy@mediswitch.local` | `9839000003` | `Pharma@123` |
| **Patient (User)** | `rudra@mediswitch.local` | `9839000004` | `User@123` |

---

## Automated End-to-End Verification
Run all 7 verification suites (15-table DB check, Django check, Auth/RBAC, Module A, Module B, live OpenCV/Tesseract OCR + PDF Module C, and Module D) with one command:
```powershell
.\backend\venv\Scripts\python.exe .\backend\tests\run_all_tests.py
```

Reset the local database to a clean demo state anytime:
```powershell
.\backend\venv\Scripts\python.exe .\backend\database\seed_data.py --reset
```

---

## Project Runbooks
Step-by-step plain-text runbooks for every phase and the professor viva script are stored in [`docs/runbooks/`](docs/runbooks/), including [`docs/runbooks/FINAL_DEMO_RUNBOOK.txt`](docs/runbooks/FINAL_DEMO_RUNBOOK.txt).
