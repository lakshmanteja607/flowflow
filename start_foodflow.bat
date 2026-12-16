@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHONPATH=%ROOT%;%ROOT%backend"
set "USE_MOCK_DB=True"

start "FoodFlow Backend" cmd /k "cd /d "%ROOT%" && set PYTHONPATH=%PYTHONPATH% && set USE_MOCK_DB=True && "%ROOT%venv\Scripts\python.exe" "%ROOT%backend\app.py""

start "FoodFlow Frontend" cmd /k "cd /d "%ROOT%frontend" && npm run dev -- --port 3000"

timeout /t 3 /nobreak >nul
start "" "http://localhost:3000"

endlocal
