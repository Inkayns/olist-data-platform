$pg18Bin = "C:\Program Files\PostgreSQL\18\bin"
$pgData  = Join-Path $PSScriptRoot "..\pgdata"
$pgLog   = Join-Path $pgData "postgres.log"

& "$pg18Bin\pg_ctl.exe" -D $pgData -l $pgLog -w start
