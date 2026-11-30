@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_editor.ps1" -Page app %*
set "CAMPUSWAY_EXIT=%ERRORLEVEL%"
if not "%CAMPUSWAY_EXIT%"=="0" pause
exit /b %CAMPUSWAY_EXIT%
