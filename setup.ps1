# MediSwitch — One-Click Windows Local Setup Script (For Teammates)
# Run once after `git clone`:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  MediSwitch Local Setup (Windows / VS Code)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Verify prerequisites
foreach ($tool in @("python", "node")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Error "Required tool '$tool' not found in PATH. Please install it first (see README.md)."
    }
}

# Locate mysql.exe
$mysqlBin = (Get-ChildItem -Path "C:\Program Files\MySQL\MySQL Server *\bin" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1 -ExpandProperty FullName)
if (-not $mysqlBin -and (Test-Path "C:\xampp\mysql\bin\mysql.exe")) {
    $mysqlBin = "C:\xampp\mysql\bin"
}
$mysqlExe = if ($mysqlBin) { Join-Path $mysqlBin "mysql.exe" } else { (Get-Command mysql -ErrorAction SilentlyContinue).Source }
if (-not $mysqlExe) {
    Write-Error "MySQL CLI (mysql.exe) not found. Install MySQL 8.4 via: winget install Oracle.MySQL"
}

# 2. Copy local .env templates if missing
$backendEnv = Join-Path $Backend ".env"
if (-not (Test-Path $backendEnv)) {
    Copy-Item (Join-Path $Backend ".env.example") $backendEnv
    Write-Host "[OK] Created backend/.env from .env.example" -ForegroundColor Green
}
$frontendEnv = Join-Path $Frontend ".env"
if (-not (Test-Path $frontendEnv)) {
    Copy-Item (Join-Path $Frontend ".env.example") $frontendEnv
    Write-Host "[OK] Created frontend/.env from .env.example" -ForegroundColor Green
}

# 3. Create Python virtual environment & install requirements
$venvPython = Join-Path $Backend "venv\Scripts\python.exe"
$venvPip = Join-Path $Backend "venv\Scripts\pip.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Creating Python virtual environment in backend/venv ..." -ForegroundColor Cyan
    python -m venv (Join-Path $Backend "venv")
}
Write-Host "Installing Python backend & OCR dependencies ..." -ForegroundColor Cyan
& $venvPip install -r (Join-Path $Backend "requirements.txt")

# 4. Start portable local MySQL, create user/schema & seed database
Write-Host "Starting portable local MySQL 8.x instance ..." -ForegroundColor Cyan
& powershell -ExecutionPolicy Bypass -File (Join-Path $Backend "database\start_mysql.ps1")

Write-Host "Applying MySQL user setup and 15-table schema ..." -ForegroundColor Cyan
Get-Content (Join-Path $Backend "database\init_db_user.sql") -Raw | & $mysqlExe -h 127.0.0.1 -P 3306 -u root
Get-Content (Join-Path $Backend "database\schema.sql") -Raw -Encoding UTF8 | & $mysqlExe -h 127.0.0.1 -P 3306 -u mediswitch_user -pmediswitch_pass_2026 --default-character-set=utf8mb4 mediswitch_db

Write-Host "Seeding MediSwitch sample data (medicines, EN/HI first-aid, Lucknow pharmacies) ..." -ForegroundColor Cyan
& $venvPython (Join-Path $Backend "database\seed_data.py")

Write-Host "Generating 5 sample test prescriptions (PNG + PDF) for Module C ..." -ForegroundColor Cyan
& $venvPython (Join-Path $Backend "sample_prescriptions\generate_sample_prescriptions.py")

# 5. Install React + Bootstrap frontend packages
Write-Host "Installing React + Bootstrap frontend packages ..." -ForegroundColor Cyan
npm.cmd --prefix $Frontend install

Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  SETUP COMPLETE! Open 3 VS Code terminals to run MediSwitch:" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  1. MySQL   : powershell -ExecutionPolicy Bypass -File .\backend\database\start_mysql.ps1"
Write-Host "  2. Django  : .\backend\venv\Scripts\python.exe .\backend\manage.py runserver 127.0.0.1:8000"
Write-Host "  3. React   : npm.cmd --prefix .\frontend run dev"
Write-Host "  4. Browser : http://127.0.0.1:5173"
Write-Host ""
Write-Host "  Optional health check: .\backend\venv\Scripts\python.exe .\backend\tests\run_all_tests.py" -ForegroundColor Yellow
