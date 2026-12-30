@echo off
cd /d "%~dp0"
if not exist .venv py -3 -m venv .venv || goto :err
call .venv\Scripts\activate.bat
python -m pip install -e ".[dev]" || goto :err
streamlit run src/amendmenttrace/ui/dashboard.py
:err
pause
