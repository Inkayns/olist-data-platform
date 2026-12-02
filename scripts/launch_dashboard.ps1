$projDir = Resolve-Path (Join-Path $PSScriptRoot "..")
$pg18Bin = "C:\Program Files\PostgreSQL\18\bin"
$pgData  = Join-Path $projDir "pgdata"
$pgLog   = Join-Path $pgData "postgres.log"

Set-Location $projDir

# 1. Start PostgreSQL 18 on port 5433 if not listening
$pgListening = Get-NetTCPConnection -LocalPort 5433 -State Listen -ErrorAction SilentlyContinue
if (-not $pgListening) {
    Write-Host "Menyalakan PostgreSQL 18 (port 5433)..."
    & "$pg18Bin\pg_ctl.exe" -D $pgData -l $pgLog -w start
}

# 2. If Streamlit is already running on 8501, just open the browser
$stListening = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue
if ($stListening) {
    Write-Host "Dashboard sudah aktif di http://localhost:8501"
    Start-Process "http://localhost:8501"
    exit 0
}

# 3. Start Streamlit and open browser automatically
Write-Host "Menjalankan Olist Data Platform Dashboard di http://localhost:8501 ..."
Start-Process "http://localhost:8501"
uv run streamlit run app.py --server.port 8501
