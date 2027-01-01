@echo off
rem De l'image de votre disque au jeu, d'un seul coup (Windows 10 et 11). Tout est dans Spartan-PC\outils\setup.ps1, que Windows refuse de lancer directement.
rem From your disc image to the game in one go: double-click this file, or run  setup.cmd "disc image.iso"
if not exist "%~dp0Spartan-PC\outils\setup.ps1" (
  echo Extract the whole ZIP file first, then run setup.cmd from the extracted folder.
  echo Extrayez d'abord tout le fichier ZIP, puis lancez setup.cmd depuis le dossier extrait.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Spartan-PC\outils\setup.ps1" %*
set "CODE=%ERRORLEVEL%"
if not defined SPARTAN_SANS_PAUSE pause
exit /b %CODE%
