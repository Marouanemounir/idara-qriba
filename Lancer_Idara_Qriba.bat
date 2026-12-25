@echo off
setlocal
rem Starts the engine with the site (port 8000) and the dashboard (port 8501), then opens both.
title Idara Qriba
cd /d "%~dp0"
set "API_BASE_URL=http://127.0.0.1:8000"
set "DASHBOARD_URL=http://127.0.0.1:8501"

if not exist ".venv\Scripts\python.exe" (
  echo Environnement Python du site introuvable : lancez d'abord
  echo   py -3.12 -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)

echo [1/3] Site et moteur de calcul...
curl.exe -s -m 2 http://127.0.0.1:8000/sante >nul 2>&1
if errorlevel 1 (
  start "Idara Qriba - moteur" /min ".venv\Scripts\python.exe" -X utf8 -m uvicorn idara.api:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
  for /l %%i in (1,1,40) do (
    curl.exe -s -m 1 http://127.0.0.1:8000/sante >nul 2>&1 && goto engine_ok
    timeout /t 1 /nobreak >nul
  )
  echo       Le moteur ne repond pas : le tableau de bord affichera les derniers resultats sauvegardes.
) else (
  echo       deja lance.
)
:engine_ok

echo [2/3] Tableau de bord...
if not exist "dashboard\.venv\Scripts\python.exe" (
  echo       Environnement Python du tableau de bord introuvable. Le site marche sans lui. Pour l'installer :
  echo         py -3.12 -m venv dashboard\.venv
  echo         dashboard\.venv\Scripts\python.exe -m pip install -r dashboard\requirements.txt
  start "" http://127.0.0.1:8000/
  pause
  exit /b 1
)
curl.exe -s -m 2 http://127.0.0.1:8501/_stcore/health >nul 2>&1
if errorlevel 1 (
  start "Idara Qriba - tableau de bord" /min /d "%~dp0dashboard" "%~dp0dashboard\.venv\Scripts\python.exe" -X utf8 -m streamlit run app.py --server.port 8501 --server.headless true --server.address 127.0.0.1
  for /l %%i in (1,1,60) do (
    curl.exe -s -m 1 http://127.0.0.1:8501/_stcore/health >nul 2>&1 && goto app_ok
    timeout /t 1 /nobreak >nul
  )
  echo       Le tableau de bord ne demarre pas. Secours hors ligne : dashboard\docs\maquette\maquette.html
  start "" "%~dp0dashboard\docs\maquette\maquette.html"
  pause
  exit /b 1
)
:app_ok

echo [3/3] Ouverture du navigateur...
start "" http://127.0.0.1:8000/
start "" http://127.0.0.1:8501/
echo.
echo Idara Qriba est lance. Pour l'arreter : Arreter_Idara_Qriba.bat
timeout /t 5 >nul
