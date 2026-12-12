# MediSwitch - Portable Local MySQL 8.x Server Starter (No Admin/UAC required)
# Works on ANY teammate's Windows laptop without editing personal paths.
$ErrorActionPreference = "Stop"

function Find-MySqlBinDir {
    $candidates = @(
        (Get-ChildItem -Path "C:\Program Files\MySQL\MySQL Server *\bin" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -ExpandProperty FullName),
        "C:\xampp\mysql\bin"
    ) | Where-Object { $_ -and (Test-Path (Join-Path $_ "mysqld.exe")) }

    if ($candidates -and $candidates.Count -gt 0) {
        return $candidates[0]
    }
    $cmd = Get-Command mysqld -ErrorAction SilentlyContinue
    if ($cmd) {
        return Split-Path $cmd.Source -Parent
    }
    return $null
}

$mysqlBin = Find-MySqlBinDir
if (-not $mysqlBin) {
    Write-Error "MySQL Server (mysqld.exe) not found. Install MySQL 8.4 via: winget install Oracle.MySQL"
}

$mysqld = Join-Path $mysqlBin "mysqld.exe"
$mysqlBaseDir = (Split-Path $mysqlBin -Parent) -replace "\\", "/"

# Preserve existing user-home data dir if present; otherwise use portable %LOCALAPPDATA%
$legacyDir = Join-Path $env:USERPROFILE "mediswitch-mysql-data"
$dataDir = if (Test-Path $legacyDir) { $legacyDir } else { Join-Path $env:LOCALAPPDATA "mediswitch-mysql-data" }
$dataDirIni = $dataDir -replace "\\", "/"

$configPath = Join-Path $PSScriptRoot "mysql.local.ini"
@"
[mysqld]
basedir=$mysqlBaseDir
datadir=$dataDirIni
port=3306
bind-address=127.0.0.1
character-set-server=utf8mb4
collation-server=utf8mb4_unicode_ci
default_time_zone=+05:30
max_allowed_packet=64M
console

[client]
port=3306
default-character-set=utf8mb4
"@ | Set-Content -Path $configPath -Encoding ASCII

if (-not (Test-Path $dataDir)) {
    Write-Host "Initializing portable local MySQL data directory at $dataDir ..." -ForegroundColor Cyan
    New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
    & $mysqld --defaults-file="$configPath" --initialize-insecure
    if ($LASTEXITCODE -ne 0) {
        Write-Error "MySQL initialization failed with exit code $LASTEXITCODE"
    }
    Write-Host "MySQL data directory initialized." -ForegroundColor Green
}

$tcp = Test-NetConnection -ComputerName 127.0.0.1 -Port 3306 -WarningAction SilentlyContinue
if ($tcp.TcpTestSucceeded) {
    Write-Host "MySQL is already running on 127.0.0.1:3306." -ForegroundColor Green
    exit 0
}

Write-Host "Starting local MySQL server on 127.0.0.1:3306 ..." -ForegroundColor Cyan
Start-Process -FilePath $mysqld -ArgumentList "--defaults-file=`"$configPath`"" -WindowStyle Hidden

$ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Seconds 1
    $check = Test-NetConnection -ComputerName 127.0.0.1 -Port 3306 -WarningAction SilentlyContinue
    if ($check.TcpTestSucceeded) {
        $ready = $true
        break
    }
}

if ($ready) {
    Write-Host "MySQL is RUNNING on 127.0.0.1:3306." -ForegroundColor Green
} else {
    Write-Error "MySQL did not start listening on port 3306 within 20 seconds. Check $dataDir for .err logs."
}
