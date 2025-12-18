@echo off
echo.
echo ========================================
echo   VoiceCare Backend Server
echo ========================================
echo.
echo Starting FastAPI server...
echo API will be available at: http://localhost:8000
echo Swagger Docs at: http://localhost:8000/docs
echo.
echo Press CTRL+C to stop the server
echo.

.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
