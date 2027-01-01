@echo off
rem Fait le pack de textures x4 sous Windows. Tout est dans textures.ps1, que Windows refuse de lancer directement.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0textures.ps1" %*
set "CODE=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %CODE%
