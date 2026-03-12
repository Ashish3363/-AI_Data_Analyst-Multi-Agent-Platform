@echo off
echo ========================================
echo  AI Data Analyst - Starting Backend
echo ========================================
cd /d "%~dp0backend"
call venv\Scripts\activate
echo [Backend] Starting FastAPI on http://localhost:8000
echo [Backend] Swagger docs at http://localhost:8000/docs
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
