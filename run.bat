@echo off
rem Rhetora - start MongoDB, the API (port 8005) and the web app (port 5176).
setlocal
cd /d "%~dp0"

set "API_PORT=8005"
set "WEB_PORT=5176"

if not exist "backend\.venv\Scripts\uvicorn.exe" (
  echo [rhetora] backend\.venv is missing.
  echo           cd backend ^&^& python -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)

if not exist "backend\.env" (
  echo [rhetora] backend\.env is missing. Copy backend\.env.example and fill it in.
  pause
  exit /b 1
)

if not exist "backend\models\piper\en_US-lessac-medium.onnx" (
  echo [rhetora] the listening voice is not downloaded, so listening questions cannot play.
  echo           powershell -ExecutionPolicy Bypass -File scripts\get_tts_voice.ps1
)

if not exist "frontend\node_modules" (
  echo [rhetora] frontend dependencies are missing.
  echo           cd frontend ^&^& npm install
  pause
  exit /b 1
)

sc query MongoDB | find "RUNNING" >nul
if errorlevel 1 (
  echo [rhetora] starting the MongoDB service...
  net start MongoDB >nul 2>&1
  if errorlevel 1 (
    echo [rhetora] could not start MongoDB - run this file as administrator,
    echo           or start mongod yourself, then try again.
    pause
    exit /b 1
  )
)

rem A server left running from an earlier start (or a uvicorn worker that
rem outlived its closed window) keeps its port: stop those, refuse anything else.
for %%P in (%API_PORT% %WEB_PORT%) do (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\free-port.ps1" -Port %%P -Root "%~dp0."
  if errorlevel 1 (
    pause
    exit /b 1
  )
)

rem The web app sends /api to this port, whatever frontend\.env.local says.
set "VITE_API_PROXY=http://127.0.0.1:%API_PORT%"

echo [rhetora] API  -^> http://127.0.0.1:%API_PORT%  (docs at /docs)
echo [rhetora] Web  -^> http://localhost:%WEB_PORT%
echo [rhetora] Close the two new windows to stop the servers.

rem --reload-dir app: watch only the code, not .venv or caches.
start "Rhetora API" cmd /k cd /d "%~dp0backend" ^&^& .venv\Scripts\uvicorn app.main:app --reload --reload-dir app --port %API_PORT%
start "Rhetora Web" cmd /k cd /d "%~dp0frontend" ^&^& npm run dev

endlocal
