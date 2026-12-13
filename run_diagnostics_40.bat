@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHON_BIN=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON_BIN%" set "PYTHON_BIN=python"
echo Diagnosekonvertierungen fuer die 40 ausgewaehlten Bilder.
echo Standard: GUI-Worker mit eingefrorener Vorlage. Optional: cli
echo Ergebnisse: .tmp\diagnostics-40\ - maximal 5 Minuten je Fall.
"%PYTHON_BIN%" -u tools\run_forty_image_diagnostics.py --execute %*
set "RESULT_CODE=%ERRORLEVEL%"
echo.
echo Abschlusscode: %RESULT_CODE%. Einzelheiten stehen im Ergebnisordner.
echo 0 = alle Qualitaetspruefungen bestanden; 1 = Lauf blockiert/fehlerhaft.
echo 2 = Messungen abgeschlossen, aber Konvertierungsqualitaet nicht durchgehend bestanden.
pause
exit /b %RESULT_CODE%
