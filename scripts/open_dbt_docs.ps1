$projDir = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $projDir

Get-Content ".env" | ForEach-Object {
    if ($_ -match "^\s*([^#][^=]+)=(.*)$") {
        [System.Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim(), "Process")
    }
}

uv run dbt docs serve --project-dir dbt_olist --profiles-dir dbt_olist --port 8080
