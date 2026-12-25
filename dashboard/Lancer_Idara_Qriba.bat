@echo off
setlocal
rem Starts the cost engine API and the dashboard, then opens the browser.
rem The engine folder can be set with IDARA_ENGINE_DIR; by default it sits next to this folder.
title Idara Qriba
cd /d "%~dp0"
if not defined IDARA_ENGINE_DIR set "IDARA_ENGINE_DIR=%~dp0..\idara-qriba"
set "API_BASE_URL=http://127.0.0.1:8000"

if not exist ".venv\Scripts\python.exe" (
  echo Environnement Python du tableau de bord introuvable : lancez d'abord
  echo   python -m venv .venv  puis  .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)

echo [1/3] Moteur de calcul...
curl.exe -s -m 2 http://127.0.0.1:8000/sante >nul 2>&1
if errorlevel 1 (
  if exist "%IDARA_ENGINE_DIR%\.venv\Scripts\python.exe" (
    start "Idara Qriba - moteur" /min /d "%IDARA_ENGINE_DIR%" "%IDARA_ENGINE_DIR%\.venv\Scripts\python.exe" -X utf8 -m uvicorn idara.api:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
    for /l %%i in (1,1,40) do (
      curl.exe -s -m 1 http://127.0.0.1:8000/sante >nul 2>&1 && goto engine_ok
      timeout /t 1 /nobreak >nul
    )
    echo       Le moteur ne repond pas : le tableau de bord affichera les derniers resultats sauvegardes.
  ) else (
    echo       Moteur introuvable dans "%IDARA_ENGINE_DIR%" : le tableau de bord affichera les derniers resultats sauvegardes.
  )
) else (
  echo       deja lance.
)
:engine_ok

echo [2/3] Tableau de bord...
curl.exe -s -m 2 http://localhost:8501/ >nul 2>&1
if errorlevel 1 (
  start "Idara Qriba - tableau de bord" /min ".venv\Scripts\python.exe" -X utf8 -m streamlit run app.py --server.port 8501 --server.headless true
  for /l %%i in (1,1,60) do (
    curl.exe -s -m 1 http://localhost:8501/_stcore/health >nul 2>&1 && goto app_ok
    timeout /t 1 /nobreak >nul
  )
  echo       Le tableau de bord ne demarre pas. Secours hors ligne : docs\maquette\maquette.html
  start "" "%~dp0docs\maquette\maquette.html"
  pause
  exit /b 1
)
:app_ok

echo [3/3] Ouverture du navigateur...
start "" http://localhost:8501/
echo.
echo Idara Qriba est lance. Pour l'arreter : Arreter_Idara_Qriba.bat
timeout /t 5 >nul
