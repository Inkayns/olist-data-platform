$pg18Bin = "C:\Program Files\PostgreSQL\18\bin"
$pgData  = Join-Path $PSScriptRoot "..\pgdata"

& "$pg18Bin\pg_ctl.exe" -D $pgData -m fast stop
