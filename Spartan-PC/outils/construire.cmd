@echo off
rem Refait le programme Windows du jeu, sans Linux ni podman. Tout est dans construire.ps1, que Windows refuse de lancer directement.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0construire.ps1" %*
set "CODE=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %CODE%
