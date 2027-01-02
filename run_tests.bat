@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "STAGE=new"
set "INSTALL_DEPS=0"
set "SHOW_REPORT=0"
set "REPORT_ARG="
set "RETRY_ARG="
set "IMPACT_ARG="
set "BASE_REF_ARG="
set "RESULT_CODE=0"
set "PYTHON_BIN=.venv\Scripts\python.exe"

:parse
if "%~1"=="" goto :main
if /I "%~1"=="--help" goto :help
if /I "%~1"=="-h" goto :help
if /I "%~1"=="--report" (
  set "SHOW_REPORT=1"
  set "REPORT_ARG=--report"
  shift
  goto :parse
)
if /I "%~1"=="--full" (
  set "IMPACT_ARG=--full"
  shift
  goto :parse
)
if /I "%~1"=="--base-ref" (
  if "%~2"=="" goto :failed
  set BASE_REF_ARG=--base-ref "%~2"
  shift
  shift
  goto :parse
)
if /I "%~1"=="--failed-only" (
  set "RETRY_ARG=--failed-only"
  shift
  goto :parse
)
if /I "%~1"=="--install" (
  set "INSTALL_DEPS=1"
  shift
  goto :parse
)
if /I "%~1"=="--no-install" (
  shift
  goto :parse
)
if /I "%~1"=="new" goto :set_stage
if /I "%~1"=="rest" goto :set_stage
if /I "%~1"=="all" goto :set_stage
if /I "%~1"=="plan" goto :set_stage
if /I "%~1"=="completion" (
  set "STAGE=all"
  shift
  goto :parse
)
echo Unbekanntes Argument: %~1
echo run_tests.bat --help zeigt die beiden manuellen Stufen.
goto :failed

:set_stage
set "STAGE=%~1"
shift
goto :parse

:main
if "%INSTALL_DEPS%"=="0" goto :run
if exist "%PYTHON_BIN%" goto :install
where py >nul 2>nul
if errorlevel 1 goto :create_with_python
py -3.10 -m venv .venv
if errorlevel 1 goto :failed
goto :install

:create_with_python
python -m venv .venv
if errorlevel 1 goto :failed

:install
echo ==^> Dev-Abhaengigkeiten installieren; kein automatisches pip-Upgrade
"%PYTHON_BIN%" -m pip install -r requirements-dev.txt
if errorlevel 1 goto :failed

:run
if not exist "%PYTHON_BIN%" (
  echo FEHLER: .venv fehlt. Einmalig run_tests.bat --install new aufrufen.
  goto :failed
)
echo.
echo ImageConverter: manuelle Teststufe %STAGE%
echo Keine erweiterten Plan-B-/Archivlaeufe. Je Test maximal fuenf Minuten.
"%PYTHON_BIN%" -m tools.manual_test_runner %STAGE% %REPORT_ARG% %RETRY_ARG% %IMPACT_ARG% %BASE_REF_ARG%
set "RESULT_CODE=%ERRORLEVEL%"
goto :finish

:failed
set "RESULT_CODE=2"

:finish
echo.
echo Teststarter beendet mit Exitcode %RESULT_CODE%.
if "%SHOW_REPORT%"=="1" pause
exit /b %RESULT_CODE%

:help
echo Verwendung: run_tests.bat [--install] [--report] [new^|rest^|all^|plan]
echo.
echo   new   Ausschliesslich neu hinzugefuegte Testfaelle ^(Standard^).
echo   rest  Nur direkt/indirekt betroffene Tests nach gruener Stufe new.
echo   all   new und nur bei Erfolg anschliessend rest.
echo   plan  Auswahl und Ausschluesse anzeigen; keine Tests starten.
echo.
echo   --install     Abhaengigkeiten bewusst installieren, nicht aktualisieren.
echo   --no-install  Kompatibilitaetsoption; Installation ist ohnehin opt-in.
echo   --report      Abschlussbericht mit Fehlern und Skips zeigen; Fenster offen halten.
echo                 Beispiel: run_tests.bat new --report
echo.
echo Protokolle: .tmp\manual-tests\ und latest-new.json / latest-rest.json
echo   --full        Vollstaendigen Restlauf ausdruecklich anfordern.
echo   --base-ref REF Mit einem bestimmten Git-Commit vergleichen.
exit /b 0
