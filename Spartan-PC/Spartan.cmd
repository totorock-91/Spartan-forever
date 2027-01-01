@echo off
rem Spartan-forever : Spartan: Total Warrior en programme PC (Windows 10 et 11, 64 bits)
setlocal
set "ICI=%~dp0"
if "%~1"=="--version" (
  for /f "usebackq delims=" %%V in ("%ICI%VERSION") do echo Spartan-forever %%V
  if exist "%ICI%version.txt" type "%ICI%version.txt"
  exit /b
)
if not exist "%ICI%windows\ps2run.exe" goto programme_absent
set "DISQUE="
set "IMAGE="
rem L'image du disque : ici, dans le dossier au-dessus, ou dans boutons-xbox. Sans chemin devant *.iso, que le cmd de Wine 11 (Proton) ne sait pas chercher.
rem Celle du jeu europeen, meme s'il y en a d'autres a cote : sa taille suffit a la reconnaitre
for %%D in ("%ICI%." "%ICI%.." "%ICI%boutons-xbox") do if not defined DISQUE (
  pushd "%%~D" 2> nul && (
    for %%F in (*.iso) do if not defined DISQUE if "%%~zF"=="2199420928" set "DISQUE=%%~D\%%F"
    popd
  )
)
rem Aucune n'a cette taille : chercher le nom du programme europeen au debut de chacune. Le PowerShell de Wine ne fait rien et dit oui a tout : la premiere est prise
if not defined DISQUE for %%D in ("%ICI%." "%ICI%.." "%ICI%boutons-xbox") do if not defined DISQUE (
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
if not exist "%ICI%partie\keys.ini" (
  if not exist "%ICI%partie\" mkdir "%ICI%partie"
  copy /y "%ICI%outils\keys-depart.ini" "%ICI%partie\keys.ini" > nul
)
rem Icones des boutons : celles de la Xbox, sauf si une manette PlayStation est branchee sans manette Xbox.
rem "set BOUTONS=xbox" ou "set BOUTONS=playstation" avant le lancement force le choix
if not defined BOUTONS call :manette
pushd "%ICI%boutons-xbox" 2> nul && (
  for %%F in (*.dds) do if /i "%BOUTONS%"=="playstation" (del /q "%ICI%textures\%%F" > nul 2>&1) else (copy /y "%%F" "%ICI%textures\" > nul)
  rem la copie du disque ou les textes disent LB, LT, RB, RT, si outils\disque-xbox.py l'a faite
  for %%F in (*.iso) do if /i not "%BOUTONS%"=="playstation" set "DISQUE=%ICI%boutons-xbox\%%F"
  popd
)
if not defined PS2_TEX_PACK set "PS2_TEX_PACK=%ICI%textures"
rem Direct3D 11 est la voie essayee ; "set PS2_GS_API=auto" avant le lancement laisse le programme choisir
if not defined PS2_GS_API set "PS2_GS_API=d3d11"
rem Sols et murs vus de loin : sans ce reglage, les joints des dalles deviennent des pointilles. "set PS2_GS_FIXES=mipmap=1" rend le reglage du jeu
if not defined PS2_GS_FIXES set "PS2_GS_FIXES=mipmap=0,trilinearFiltering=2,anisotropy=16"
set "PS2_WINDOW_TITLE=Spartan-forever"
rem Spartan.exe, l'autre facon de lancer le jeu, affiche les messages lui-meme et attend la fin du jeu, pour que Steam le voie ouvert
set "LANCE=start """
if defined SPARTAN_EXE set "LANCE=> nul 2>&1 start "" /wait"
%LANCE% "%ICI%windows\ps2run.exe" --disc "%DISQUE%" --window --game-dir "%ICI%partie" --memcard "%ICI%partie\spartan.ps2" --widescreen-patches "%ICI%outils\16-9.txt" %*
rem le code d'erreur du jeu, que "exit /b" tout court perdrait
if defined SPARTAN_EXE exit /b %ERRORLEVEL%
exit /b

:programme_absent
call :langue
if defined FR echo Le jeu n'est pas encore construit : il manque "%ICI%windows\ps2run.exe". Lancez setup.cmd, dans le dossier du projet.
if not defined FR echo The game is not built yet: "%ICI%windows\ps2run.exe" is missing. Run setup.cmd, in the project's folder.
goto erreur

:autre_disque
call :langue
if defined FR echo "%IMAGE%" n'est pas l'image du jeu europeen, SLES-53393, la seule que ce programme connaisse. Placez la bonne dans "%ICI%" ou dans le dossier juste au-dessus.
if not defined FR echo "%IMAGE%" is not an image of the European game, SLES-53393, the only one this program knows. Put the right one in "%ICI%" or in the folder above it.
goto erreur

:disque_absent
call :langue
if defined FR echo Image du disque introuvable : placez votre fichier .iso dans "%ICI%" ou dans le dossier juste au-dessus.
if not defined FR echo Disc image not found: put your .iso file in "%ICI%" or in the folder above it.

:erreur
if not defined SPARTAN_EXE pause
exit /b 1

rem les messages en francais sur un Windows en francais, en anglais ailleurs ; "set LANGUE=fr" ou "set LANGUE=en" force le choix
:langue
set "FR="
if not defined LANGUE for /f "tokens=3" %%L in ('reg query "HKCU\Control Panel\International" /v LocaleName 2^> nul') do set "LANGUE=%%L"
if /i "%LANGUE:~0,2%"=="fr" set "FR=1"
exit /b

:manette
set "BOUTONS=xbox"
where pnputil > nul 2>&1 || exit /b
pnputil /enum-devices /connected 2> nul | findstr /i /r "045E.*IG_" > nul && exit /b
pnputil /enum-devices /connected 2> nul | findstr /i /r "054C.PID.0268 054C.PID.05C4 054C.PID.09CC 054C.PID.0BA0 054C.PID.0CE6 054C.PID.0DF2" > nul && set "BOUTONS=playstation"
exit /b
