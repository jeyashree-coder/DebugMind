@echo off
cd /d "%~dp0"
if not exist .venv python -m venv .venv || goto fail
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || goto fail
if not exist .env copy .env.example .env
python -m streamlit run app.py
:fail
pause
