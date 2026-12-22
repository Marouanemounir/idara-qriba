@echo off
rem Stops the dashboard and the engine started by Lancer_Idara_Qriba.bat.
taskkill /fi "WINDOWTITLE eq Idara Qriba - tableau de bord*" /t /f >nul 2>&1
taskkill /fi "WINDOWTITLE eq Idara Qriba - moteur*" /t /f >nul 2>&1
echo Idara Qriba est arrete.
timeout /t 3 >nul
