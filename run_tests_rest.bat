@echo off
call "%~dp0run_tests.bat" rest --report %*
exit /b %ERRORLEVEL%
