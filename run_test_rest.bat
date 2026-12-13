@echo off
call "%~dp0run_tests_rest.bat" %*
exit /b %ERRORLEVEL%
