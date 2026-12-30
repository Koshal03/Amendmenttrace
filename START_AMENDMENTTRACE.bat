@echo off
setlocal
if not exist .venv (
  py -3.11 -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -e ".[dev]"
start "AmendmentTrace API" cmd /k "call .venv\Scripts\activate.bat && uvicorn amendmenttrace.api.main:app --reload"
timeout /t 3 >nul
start "AmendmentTrace Dashboard" cmd /k "call .venv\Scripts\activate.bat && streamlit run src/amendmenttrace/ui/app.py"
echo API: http://127.0.0.1:8000/docs
echo Dashboard: http://localhost:8501
pause
