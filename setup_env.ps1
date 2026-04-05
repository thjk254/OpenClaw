Param()
if (-not (Test-Path -Path .venv\Scripts\python.exe)) {
    python -m venv .venv
}
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
Write-Host "Virtual environment created in .venv and dependencies installed (if any)."
