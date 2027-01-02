@echo off
rem De l'image de votre disque au jeu, d'un seul coup (Windows 10 et 11). Tout est dans Spartan-PC\outils\setup.ps1, que Windows refuse de lancer directement.
rem From your disc image to the game in one go: double-click this file, or run  setup.cmd "disc image.iso"
if not exist "%~dp0Spartan-PC\outils\setup.ps1" (
  echo Extract the whole ZIP file first, then run setup.cmd from the extracted folder.
  echo Extrayez d'abord tout le fichier ZIP, puis lancez setup.cmd depuis le dossier extrait.
  pause
  exit /b 1
)
if "%~1"=="--prepare" goto recomplauncher
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Spartan-PC\outils\setup.ps1" %*
set "CODE=%ERRORLEVEL%"
if not defined SPARTAN_SANS_PAUSE pause
exit /b %CODE%

:recomplauncher
rem setup.cmd --prepare "--game=image.iso" [--textures] : les memes mots que setup.sh. PowerShell couperait "--game=C:\..." aux deux-points : l'image passe par une variable
set "SPARTAN_JEU=%~2"
set "SPARTAN_JEU=%SPARTAN_JEU:~7%"
set "TEXTURES="
if "%~3"=="--textures" set "TEXTURES=-Textures"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Spartan-PC\outils\setup.ps1" -Prepare %TEXTURES%
exit /b %ERRORLEVEL%
