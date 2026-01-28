@echo off
echo ========================================
echo BikeWorkshop Server + Dashboard starten
echo ========================================
echo.

REM In den Server-Ordner wechseln
cd /d C:\Users\Startklar\Desktop\BikeWorkshop\Server

REM Virtual Environment aktivieren
call venv\Scripts\activate

echo Starting Server...
echo.

REM Server im Hintergrund starten
start /B python server.py

REM 3 Sekunden warten bis Server hochgefahren ist
timeout /t 3 /nobreak >nul

REM Dashboard im Browser öffnen
echo Opening Dashboard...
start http://192.168.178.53:5000/dashboard

echo.
echo ========================================
echo Server läuft!
echo Dashboard sollte sich öffnen...
echo Zum Beenden dieses Fenster schließen
echo ========================================
echo.

REM Fenster offen halten
pause
