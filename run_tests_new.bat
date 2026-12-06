@echo off
call "%~dp0run_tests.bat" new --report %*
exit /b %ERRORLEVEL%
