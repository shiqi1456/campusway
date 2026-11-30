@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_editor.ps1" -Page editor
if errorlevel 1 pause
