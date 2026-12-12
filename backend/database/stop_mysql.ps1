# MediSwitch - Portable Local MySQL Server Stopper
$mysqlBin = (Get-ChildItem -Path "C:\Program Files\MySQL\MySQL Server *\bin" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1 -ExpandProperty FullName)
if (-not $mysqlBin -and (Test-Path "C:\xampp\mysql\bin\mysqladmin.exe")) {
    $mysqlBin = "C:\xampp\mysql\bin"
}
$mysqladmin = if ($mysqlBin) { Join-Path $mysqlBin "mysqladmin.exe" } else { (Get-Command mysqladmin -ErrorAction SilentlyContinue).Source }

Write-Host "Stopping local MySQL server on 127.0.0.1:3306 ..." -ForegroundColor Cyan
if ($mysqladmin -and (Test-Path $mysqladmin)) {
    & $mysqladmin -h 127.0.0.1 -P 3306 -u root shutdown 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "MySQL stopped cleanly." -ForegroundColor Green
        exit 0
    }
}

$proc = Get-Process -Name "mysqld" -ErrorAction SilentlyContinue
if ($proc) {
    Stop-Process -Name "mysqld" -Force
    Write-Host "MySQL process stopped." -ForegroundColor Green
} else {
    Write-Host "MySQL is not currently running." -ForegroundColor Gray
}
