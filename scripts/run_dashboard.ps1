$projDir = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $projDir

uv run streamlit run app.py
