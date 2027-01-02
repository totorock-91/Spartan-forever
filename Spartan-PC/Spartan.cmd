@echo off
rem Spartan-forever : Spartan: Total Warrior en programme PC (Windows 10 et 11, 64 bits)
setlocal
set "ICI=%~dp0"
rem RecompLauncher donne un dossier pour tout ce qui n'est pas dans l'archive : le programme construit, les textures, la partie. Ailleurs, c'est celui-ci
set "DONNEES=%ICI%"
if defined RECOMPLAUNCHER_DATA set "DONNEES=%RECOMPLAUNCHER_DATA%\"
if "%~1"=="--version" (
  for /f "usebackq delims=" %%V in ("%ICI%VERSION") do echo Spartan-forever %%V
  if exist "%DONNEES%version.txt" type "%DONNEES%version.txt"
  exit /b
)
if not exist "%DONNEES%windows\ps2run.exe" goto programme_absent
set "DISQUE="
set "IMAGE="
rem Spartan.cmd --disc "image.iso" : celle-la, ou qu'elle soit
if "%~1"=="--disc" if not exist "%~2" goto disque_absent
if "%~1"=="--disc" set "DISQUE=%~2"
rem L'image du disque : ici ou dans le dossier au-dessus. Sans chemin devant *.iso, que le cmd de Wine 11 (Proton) ne sait pas chercher.
rem Celle du jeu europeen, meme s'il y en a d'autres a cote : sa taille suffit a la reconnaitre
for %%D in ("%ICI%." "%ICI%..") do if not defined DISQUE (
  pushd "%%~D" 2> nul && (
    for %%F in (*.iso) do if not defined DISQUE if "%%~zF"=="2199420928" set "DISQUE=%%~D\%%F"
    popd
  )
)
rem Aucune n'a cette taille : chercher le nom du programme europeen au debut de chacune. Le PowerShell de Wine ne fait rien et dit oui a tout : la premiere est prise
if not defined DISQUE for %%D in ("%ICI%." "%ICI%..") do if not defined DISQUE (
  pushd "%%~D" 2> nul && (
    for %%F in (*.iso) do if not defined DISQUE (
      set "IMAGE=%%~D\%%F"
      powershell.exe -NoProfile -Command "$f = [IO.File]::OpenRead($env:IMAGE); $debut = New-Object byte[] 1MB; [void]$f.Read($debut, 0, 1MB); exit [int](-not [Text.Encoding]::ASCII.GetString($debut).Contains('SLES_533.93;1'))" && set "DISQUE=%%~D\%%F"
    )
    popd
  )
)
if not defined DISQUE if defined IMAGE goto autre_disque
if not defined DISQUE goto disque_absent
rem Reglages de depart, s'il n'y en a pas : sans eux, le programme prend son ancien moteur d'affichage, sans les corrections de l'image
if not exist "%DONNEES%partie\keys.ini" (
  if not exist "%DONNEES%partie\" mkdir "%DONNEES%partie"
  copy /y "%ICI%outils\keys-depart.ini" "%DONNEES%partie\keys.ini" > nul
)
rem Les boutons de la manette qui joue : le programme la reconnait, et prend dans boutons-xbox les images des lettres A, B, X et Y quand ce n'est pas une
rem manette PlayStation. "set BOUTONS=xbox" ou "set BOUTONS=playstation" avant le lancement force le choix
set "PS2_TEX_BUTTONS=%DONNEES%boutons-xbox"
set "PS2_BUTTONS=%BOUTONS%"
if not defined PS2_TEX_PACK set "PS2_TEX_PACK=%DONNEES%textures"
rem Direct3D 11 est la voie essayee ; "set PS2_GS_API=auto" avant le lancement laisse le programme choisir
if not defined PS2_GS_API set "PS2_GS_API=d3d11"
rem Sols et murs vus de loin : sans ce reglage, les joints des dalles deviennent des pointilles. "set PS2_GS_FIXES=mipmap=1" rend le reglage du jeu
if not defined PS2_GS_FIXES set "PS2_GS_FIXES=mipmap=0,trilinearFiltering=2,anisotropy=16"
set "PS2_WINDOW_TITLE=Spartan-forever"
rem Spartan.exe, l'autre facon de lancer le jeu, affiche les messages lui-meme et attend la fin du jeu, pour que Steam le voie ouvert
set "LANCE=start """
if defined SPARTAN_EXE set "LANCE=> nul 2>&1 start "" /wait"
rem RecompLauncher lance depuis un canape, a la manette : en plein ecran
set "ECRAN="
if "%RECOMPLAUNCHER_MODE%"=="bigpicture" set "ECRAN=--fullscreen"
%LANCE% "%DONNEES%windows\ps2run.exe" --disc "%DISQUE%" --window --game-dir "%DONNEES%partie" --memcard "%DONNEES%partie\spartan.ps2" --widescreen-patches "%ICI%outils\16-9.txt" %ECRAN% %*
rem le code d'erreur du jeu, que "exit /b" tout court perdrait
if defined SPARTAN_EXE exit /b %ERRORLEVEL%
exit /b

:programme_absent
set "CODE=20"
call :langue
if defined FR echo Le jeu n'est pas encore construit : il manque "%DONNEES%windows\ps2run.exe". Lancez setup.cmd, dans le dossier du projet.
if not defined FR echo The game is not built yet: "%DONNEES%windows\ps2run.exe" is missing. Run setup.cmd, in the project's folder.
goto erreur

:autre_disque
set "CODE=21"
call :langue
if defined FR echo "%IMAGE%" n'est pas l'image du jeu europeen, SLES-53393, la seule que ce programme connaisse. Placez la bonne dans "%ICI%" ou dans le dossier juste au-dessus.
if not defined FR echo "%IMAGE%" is not an image of the European game, SLES-53393, the only one this program knows. Put the right one in "%ICI%" or in the folder above it.
goto erreur

:disque_absent
set "CODE=21"
call :langue
if defined FR echo Image du disque introuvable : placez votre fichier .iso dans "%ICI%" ou dans le dossier juste au-dessus.
if not defined FR echo Disc image not found: put your .iso file in "%ICI%" or in the folder above it.

:erreur
rem RecompLauncher montre lui-meme ce que veut dire le code (exit_codes de recomplauncher.json) : pas de fenetre noire qui attend une touche
if defined RECOMPLAUNCHER exit /b %CODE%
if not defined SPARTAN_EXE pause
exit /b 1

rem les messages en francais sur un Windows en francais, en anglais ailleurs ; "set LANGUE=fr" ou "set LANGUE=en" force le choix
:langue
set "FR="
if not defined LANGUE for /f "tokens=3" %%L in ('reg query "HKCU\Control Panel\International" /v LocaleName 2^> nul') do set "LANGUE=%%L"
if /i "%LANGUE:~0,2%"=="fr" set "FR=1"
exit /b
