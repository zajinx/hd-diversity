@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\hdd.ps1" -Mode uninstall %*
if not "%HDD_NOPAUSE%"=="1" pause
