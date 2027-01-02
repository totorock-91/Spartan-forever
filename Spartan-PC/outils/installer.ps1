# Met dans le dossier du jeu les programmes Windows que construire.ps1 a faits, et les textures de textures.ps1. Appelé par « construire.cmd ... -Installer », ou à la main :
#
#   powershell -ExecutionPolicy Bypass -File outils\installer.ps1 <dossier de travail>
#
# Le jeu remplacé reste dans ancienne-version\ : pour y revenir, remettez-le à sa place. Le programme Linux et le dossier partie\
# (sauvegardes, réglages) ne sont jamais touchés. Les textures et les boutons Xbox ne sont mis en place que s'il n'y en a pas encore.
param([string]$Travail)
$env:PSModulePath = "$PSHOME\Modules;$env:PSModulePath"  # PowerShell 7 passe ses modules à ce qu'il lance : sans cette ligne, Get-FileHash y serait introuvable
$ErrorActionPreference = 'Stop'; $ici = $PSScriptRoot; $jeu = Split-Path $ici
$lanceur = "$jeu\Spartan.cmd"; if ($env:RECOMPLAUNCHER_DATA) { $jeu = $env:RECOMPLAUNCHER_DATA }  # RecompLauncher a son dossier, voir Spartan.cmd
# les messages en français sur un Windows en français, en anglais ailleurs ; « set LANGUE=fr » ou « set LANGUE=en » force le choix. Les outils en Python suivent
$langue = if ("$(if ($env:LANGUE) { $env:LANGUE } else { (Get-UICulture).Name })" -like 'fr*') { 'fr' } else { 'en' }; $env:LANGUE = $langue
function Dit([string]$francais, [string]$anglais) { if ($langue -eq 'fr') { $francais } else { $anglais } }
function Stop-Avec([string]$francais, [string]$anglais) { Write-Host (Dit $francais $anglais) -ForegroundColor Red; exit 1 }
function Get-Empreinte([string]$fichier) { (Get-FileHash -LiteralPath $fichier -Algorithm SHA256).Hash.ToLower() }
if (-not $Travail -or -not (Test-Path -LiteralPath $Travail -PathType Container)) {
  Dit ((Get-Content -LiteralPath $PSCommandPath -Encoding UTF8 -TotalCount 6 | ForEach-Object { $_ -replace '^# ?', '' }) -join "`n") @'
Puts the Windows programs that construire.ps1 made, and the textures of textures.ps1, into the game's folder. Called by "construire.cmd ... -Installer", or by hand:

  powershell -ExecutionPolicy Bypass -File outils\installer.ps1 <work folder>

The game that is replaced stays in ancienne-version\: to go back to it, put it back in place. The Linux program and the folder partie\
(saves, settings) are never touched. The textures and the Xbox buttons are only put in place when there are none yet.
'@
  exit 2
}
$Travail = (Resolve-Path -LiteralPath $Travail).ProviderPath; $neuf = "$Travail\resultat"
if (-not (Test-Path -LiteralPath "$neuf\version.txt")) {
  Stop-Avec "Rien à installer : $neuf\version.txt manque. Lancez d'abord construire.cmd jusqu'au bout." "Nothing to install: $neuf\version.txt is missing. First run construire.cmd to its end."
}
$lignes = @(Get-Content -LiteralPath "$neuf\version.txt" -Encoding UTF8)
$programmes = @{}; foreach ($l in $lignes) { if ($l -match '^([0-9a-f]{64})  (windows/ps2run\.exe|Spartan\.exe)$') { $programmes[$Matches[2]] = $Matches[1] } }
$attendue = $programmes['windows/ps2run.exe']
if (-not $attendue -or ($programmes.Keys | Where-Object { -not (Test-Path -LiteralPath "$neuf\$_") -or (Get-Empreinte "$neuf\$_") -ne $programmes[$_] })) {
  Stop-Avec "Les programmes de $neuf ne sont pas ceux que version.txt décrit : relancez construire.cmd." "The programs in $neuf are not those that version.txt describes: run construire.cmd again."
}
if ($env:RECOMPLAUNCHER_DATA) { $programmes.Remove('Spartan.exe') }  # il ne marche qu'à côté de Spartan.cmd, que RecompLauncher lance lui-même
$cible = "$jeu\windows\ps2run.exe"; $garde = "$jeu\ancienne-version"
if (Get-Process -Name ps2run, Spartan -ErrorAction SilentlyContinue | Where-Object { $_.Path -in $cible, "$jeu\Spartan.exe" }) { Stop-Avec 'Le jeu est ouvert : fermez-le, puis relancez.' 'The game is open: close it, then start again.' }
$avant = @(if (Test-Path -LiteralPath "$jeu\version.txt") { Get-Content -LiteralPath "$jeu\version.txt" -Encoding UTF8 })
# l'ancien programme de côté, sauf si c'est le même : la sauvegarde d'une version vraiment plus ancienne serait perdue
if ((Test-Path -LiteralPath $cible) -and (Get-Empreinte $cible) -ne $attendue) {
  [void][IO.Directory]::CreateDirectory("$garde\windows"); Copy-Item -LiteralPath $cible -Destination "$garde\windows\ps2run.exe" -Force
  if ($avant) { Copy-Item -LiteralPath "$jeu\version.txt" -Destination "$garde\version.txt" -Force }
  elseif (Test-Path -LiteralPath "$garde\version.txt") { Remove-Item -LiteralPath "$garde\version.txt" }  # il décrirait un autre programme, comme dans installer.sh
}
# chacun est remplacé d'un seul coup : une copie interrompue ne laisse pas un programme à moitié écrit
[void][IO.Directory]::CreateDirectory("$jeu\windows")
foreach ($p in $programmes.Keys) { Copy-Item -LiteralPath "$neuf\$p" -Destination "$jeu\$p.nouveau" -Force; Move-Item -LiteralPath "$jeu\$p.nouveau" -Destination "$jeu\$p" -Force }
# version.txt décrit aussi le programme Linux, s'il y en a un : son empreinte reste, et une ligne dit de quelle version il vient (sans accents : cmd les affiche mal)
$linux = $avant | Where-Object { $_ -match '^[0-9a-f]{64}  linux/ps2run$' }
if ($linux -and (Test-Path -LiteralPath "$jeu\linux\ps2run")) {
  $note = $avant | Where-Object { $_ -like 'Windows seulement : *' }; $v, $c = ($avant -match '^version '), ($avant -match '^commit ')
  if (-not $note -and "$c" -ne "$($lignes -match '^commit ')") { $note = "Windows seulement : linux/ps2run est encore celui de la $v, $c" }
  $lignes = @($lignes -notmatch '^[0-9a-f]{64}  ') + @($note | Where-Object { $_ }) + $linux + @($lignes -match '^[0-9a-f]{64}  ')
}
[IO.File]::WriteAllText("$jeu\version.txt", ($lignes -join "`n") + "`n")
# ce que textures.ps1 a fait, seulement s'il n'y en a pas encore, pour garder vos retouches. Déplacé si possible : les noms qui partagent une image restent un seul fichier
foreach ($d in @(@('textures', 'textures'), @('png', 'textures-png'))) {
  if ((Test-Path -LiteralPath "$Travail\$($d[0])") -and -not (Test-Path -LiteralPath "$jeu\$($d[1])")) {
    try { Move-Item -LiteralPath "$Travail\$($d[0])" -Destination "$jeu\$($d[1])" } catch { Copy-Item -LiteralPath "$Travail\$($d[0])" -Destination "$jeu\$($d[1])" -Recurse }
    Write-Host (Dit "$($d[1]) : mis en place" "$($d[1]): in place")
  }
}
$boutons = @(if (Test-Path -LiteralPath "$Travail\boutons-xbox") { Get-ChildItem -LiteralPath "$Travail\boutons-xbox" -Filter *.dds })
[void][IO.Directory]::CreateDirectory("$jeu\boutons-xbox")
if ($boutons -and -not (Get-ChildItem -LiteralPath "$jeu\boutons-xbox" -Filter *.dds)) { $boutons | Copy-Item -Destination "$jeu\boutons-xbox"; Write-Host (Dit 'boutons-xbox : copié' 'boutons-xbox: copied') }
# jusqu'à la version 2.0.0, le lanceur posait les boutons Xbox dans textures\, et leurs noms demandaient une copie du disque. Le programme fait les deux lui-même
foreach ($b in Get-ChildItem -LiteralPath "$jeu\boutons-xbox" -Filter *.dds) {
  $pose = "$jeu\textures\$($b.Name)"; if ((Test-Path -LiteralPath $pose) -and (Get-Empreinte $pose) -eq (Get-Empreinte $b.FullName)) { Remove-Item -LiteralPath $pose }
}
foreach ($b in Get-ChildItem -LiteralPath "$jeu\boutons-xbox" -Filter '* (touches Xbox).iso') {
  $original = $b.Name -replace ' \(touches Xbox\)\.iso$', '.iso'
  if ((Test-Path -LiteralPath "$jeu\$original") -or (Test-Path -LiteralPath "$jeu\..\$original")) {
    Remove-Item -LiteralPath $b.FullName; Write-Host (Dit 'Copie du disque aux touches Xbox : effacée, elle ne sert plus' 'Copy of the disc with the Xbox button names: deleted, it has no use any more')
  }
}
if (-not (Test-Path -LiteralPath "$jeu\textures")) {
  Write-Host (Dit "Pas encore de textures ×4 : outils\textures.cmd les fait, puis relancez construire.cmd avec -Installer. Ou copiez le dossier textures d'un autre PC." `
    'No ×4 textures yet: outils\textures.cmd makes them, then run construire.cmd with -Installer again. Or copy the folder textures from another PC.')
}
Write-Host (Dit 'Installé :' 'Installed:'); & $lanceur --version
exit 0
