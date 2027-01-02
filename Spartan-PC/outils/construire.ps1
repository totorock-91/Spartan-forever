# Refait le programme Windows du jeu sous Windows 10 ou 11, sans Linux, sans podman et sans rien installer.
#
#   outils\construire.cmd "<image du disque>.iso" <dossier de travail> [-Installer]
#
# Il faut environ 3 Go libres, et Internet la première fois : 343 Mo d'outils, pris sur leurs pages officielles, vérifiés par leur empreinte et
# rangés dans le dossier de travail. Choisissez un chemin court, comme C:\spartan : Windows s'arrête à 260 caractères. « set COEURS=4 » avant
# limite le nombre de cœurs employés. Avec -Installer, le programme va ensuite dans le dossier du jeu (installer.ps1).
# Résultat, dans <dossier de travail>\resultat : windows\ps2run.exe, Spartan.exe et version.txt. Le programme Linux se refait sous Linux (construire.sh).
param([string]$Iso, [string]$Travail, [switch]$Installer)
$env:PSModulePath = "$PSHOME\Modules;$env:PSModulePath"  # PowerShell 7 passe ses modules à ce qu'il lance : sans cette ligne, Get-FileHash y serait introuvable
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; $ici = $PSScriptRoot
# les messages en français sur un Windows en français, en anglais ailleurs ; « set LANGUE=fr » ou « set LANGUE=en » force le choix. Les outils en Python suivent
$langue = if ("$(if ($env:LANGUE) { $env:LANGUE } else { (Get-UICulture).Name })" -like 'fr*') { 'fr' } else { 'en' }; $env:LANGUE = $langue
function Dit([string]$francais, [string]$anglais) { if ($langue -eq 'fr') { $francais } else { $anglais } }
function Stop-Avec([string]$francais, [string]$anglais) { Write-Host (Dit $francais $anglais) -ForegroundColor Red; exit 1 }
if (-not $Iso -or -not $Travail) {
  Dit ((Get-Content -LiteralPath $PSCommandPath -Encoding UTF8 -TotalCount 8 | ForEach-Object { $_ -replace '^# ?', '' }) -join "`n") @'
Builds the game's Windows program on Windows 10 or 11, without Linux, without podman and without installing anything.

  outils\construire.cmd "<disc image>.iso" <work folder> [-Installer]

It takes about 3 GB of free space, and the Internet the first time: 343 MB of tools, taken from their official pages, checked by their hash and kept
in the work folder. Choose a short path, such as C:\spartan: Windows stops at 260 characters. "set COEURS=4" before limits the number of processor
cores. With -Installer, the program then goes into the game's folder (installer.ps1).
Result, in <work folder>\resultat: windows\ps2run.exe, Spartan.exe and version.txt. The Linux program is built on Linux (construire.sh).
'@
  exit 2
}
if (-not (Test-Path -LiteralPath $Iso -PathType Leaf)) { Stop-Avec "Image du disque introuvable : $Iso" "Disc image not found: $Iso" }
$Iso = (Resolve-Path -LiteralPath $Iso).ProviderPath
# le disque d'abord : chez un joueur qui a une autre édition, inutile de tout télécharger avant de le dire. Le nom du programme du jeu est au début de l'image
$f = [IO.File]::OpenRead($Iso); $debut = New-Object byte[] 1MB; [void]$f.Read($debut, 0, 1MB); $f.Close(); $nom = Split-Path -Leaf $Iso
if (-not [Text.Encoding]::ASCII.GetString($debut).Contains('SLES_533.93;1')) {
  Stop-Avec "$nom n'est pas l'image du jeu européen (SLES-53393), la seule que ces outils connaissent." "$nom is not an image of the European game (SLES-53393), the only one these tools know."
}
if ((Get-FileHash -LiteralPath $Iso -Algorithm MD5).Hash -ne '491931ef831f87bb22cceef3aca14871') {  # abîmée, elle donnerait un jeu qui s'arrête on ne sait pourquoi
  Write-Host (Dit "Attention : $nom n'est pas la copie connue de ce disque (MD5 491931ef831f87bb22cceef3aca14871). Elle est peut-être abîmée, incomplète ou modifiée." `
    "Warning: $nom is not the known copy of this disc (MD5 491931ef831f87bb22cceef3aca14871). It may be damaged, incomplete or changed.") -ForegroundColor Yellow
}
$Travail = $Travail.TrimEnd('"', '\') -replace '^[A-Za-z]:$', '$0\'  # "C:\spartan\" arrive ici avec son guillemet ; C:\ reste la racine du disque
$Travail = [IO.Directory]::CreateDirectory($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Travail)).FullName.TrimEnd('\')
$kit = "$Travail\kit"; $outils = "$kit\tools\portable"; $neuf = "$Travail\resultat"; $journal = "$Travail\construction.log"
$coeurs = if ($env:COEURS) { $env:COEURS } else { [math]::Floor(([Environment]::ProcessorCount * 3 + 3) / 4) }
# le même kit que construire.sh, à la même version
if ([IO.File]::ReadAllText("$ici\construire.sh") -notmatch '(?m)^depot=(\S+); version=([0-9a-f]{40})\r?$') { Stop-Avec 'construire.sh ne dit plus quelle version du kit prendre.' 'construire.sh no longer says which version of the kit to take.' }
$depot, $version = $Matches[1], $Matches[2]

function Invoke-Git { & $git @args; if ($LASTEXITCODE) { Stop-Avec "git $args : échec." "git $($args): failed." } }
function Get-GitMuet { $ErrorActionPreference = 'Continue'; & $git -c core.filemode=false @args 2> $null }  # pour une question dont la réponse peut être « non »
function Get-Empreinte([string]$fichier) { (Get-FileHash -LiteralPath $fichier -Algorithm SHA256).Hash.ToLower() }
function New-Icone([string]$png, [string]$ico) {  # une image par taille, gardées en PNG : Windows les accepte ainsi dans un .ico depuis Vista
  Add-Type -AssemblyName System.Drawing
  $tailles = 16, 24, 32, 48, 64, 256; $source = [Drawing.Image]::FromFile($png)
  $images = @(foreach ($t in $tailles) {
    $petite = New-Object Drawing.Bitmap $t, $t; $dessin = [Drawing.Graphics]::FromImage($petite)
    $dessin.InterpolationMode = 'HighQualityBicubic'; $dessin.PixelOffsetMode = 'HighQuality'; $dessin.DrawImage($source, 0, 0, $t, $t)
    $m = New-Object IO.MemoryStream; $petite.Save($m, [Drawing.Imaging.ImageFormat]::Png); $dessin.Dispose(); $petite.Dispose(); , $m.ToArray()
  })
  $source.Dispose(); $position = 6 + 16 * $tailles.Count
  $f = New-Object IO.BinaryWriter ([IO.File]::Create($ico)); $f.Write([uint16]0); $f.Write([uint16]1); $f.Write([uint16]$tailles.Count)
  for ($i = 0; $i -lt $tailles.Count; $i++) {  # largeur et hauteur (0 veut dire 256), un plan, 32 bits par pixel, puis la longueur et la place de l'image
    $cote = $tailles[$i] % 256; $f.Write([byte[]]($cote, $cote, 0, 0, 1, 0, 32, 0)); $f.Write([uint32]$images[$i].Length); $f.Write([uint32]$position); $position += $images[$i].Length
  }
  foreach ($image in $images) { $f.Write([byte[]]$image) }
  $f.Close()
}

if ($Travail.Length -gt 100) {
  Write-Host (Dit "Chemin long ($($Travail.Length) caractères) : si la compilation échoue, prenez un dossier comme C:\spartan." `
    "Long path ($($Travail.Length) characters): if the build fails, take a folder such as C:\spartan.") -ForegroundColor Yellow
}
Write-Host (Dit '== 1/3 sources du kit et outils' '== 1/3 sources of the kit, and tools')
$git = "$outils\mingit\cmd\git.exe"; $provisoire = "$kit\mingit-provisoire"
if (-not (Test-Path -LiteralPath $git)) {  # git d'abord : c'est lui qui va chercher le kit, qui sait trouver les autres outils
  $nom = 'MinGit-2.56.0.2-64-bit.zip'; $empreinte = 'da35e72aa21c005a5a0d298cfbae110bc1609a815730ea0dde84b01a1b3cd3be'
  $zip = "$kit\downloads\$nom"; [void][IO.Directory]::CreateDirectory("$kit\downloads"); [void][IO.Directory]::CreateDirectory($provisoire)
  if (-not (Test-Path -LiteralPath $zip)) {
    & curl.exe -fsSL --retry 5 --retry-delay 5 --connect-timeout 30 -o "$zip.partiel" "https://github.com/git-for-windows/git/releases/download/v2.56.0.windows.2/$nom"
    if ($LASTEXITCODE) { Stop-Avec "Téléchargement de $nom impossible : vérifiez la connexion, puis relancez." "$nom cannot be downloaded: check the connection, then start again." }
    Move-Item -LiteralPath "$zip.partiel" -Destination $zip -Force
  }
  if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $empreinte) {
    Remove-Item -LiteralPath $zip; Stop-Avec "$nom n'est pas le fichier attendu : il est supprimé, relancez." "$nom is not the expected file: it is deleted, start again."
  }
  & "$env:SystemRoot\System32\tar.exe" -xmf $zip -C $provisoire; if ($LASTEXITCODE) { Stop-Avec "$nom ne se déballe pas." "$nom cannot be unpacked." }
  $git = "$provisoire\cmd\git.exe"
}
# les sources du kit : la version demandée, avec les corrections de ce projet et rien d'autre, comme sources-kit.sh
$corrections = @(Get-ChildItem -LiteralPath "$ici\corrections" -Filter *.patch | Sort-Object Name)
$voulu = "$version " + (($corrections | ForEach-Object { (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash }) -join ' '); $etat = "$kit\.git\corrections-spartan"
if (-not (Test-Path -LiteralPath $etat) -or [IO.File]::ReadAllText($etat) -ne $voulu) {
  if (Test-Path -LiteralPath $etat) { Remove-Item -LiteralPath $etat }  # écrit de nouveau à la fin : une préparation interrompue recommence
  if (-not (Test-Path -LiteralPath "$kit\.git")) { Invoke-Git init -q $kit }
  Invoke-Git -C $kit config core.autocrlf false; Invoke-Git -C $kit config core.longpaths true
  if (-not (Get-GitMuet -C $kit rev-parse -q --verify "$version^{commit}")) { Invoke-Git -C $kit fetch -q --depth 1 $depot $version }
  Invoke-Git -C $kit -c advice.detachedHead=false checkout -q -f $version
  foreach ($c in $corrections) { Invoke-Git -C $kit apply $c.FullName }
  [IO.File]::WriteAllText($etat, $voulu)
}
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$kit\scripts\portable.ps1" -Check | Out-Null
if ($LASTEXITCODE) {
  Write-Host (Dit '  outils à télécharger, la première fois seulement ; plusieurs minutes si la connexion est lente :' `
    '  tools to download, the first time only; several minutes on a slow connection:')
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$kit\scripts\portable.ps1" | Tee-Object -Variable dit | Where-Object { $_ -match '^\[\d+/\d+\]' } | ForEach-Object { Write-Host (Dit "  $($_ -replace ' MB$', ' Mo' -replace 'already there', 'déjà là')" "  $_") }
  if ($LASTEXITCODE) { $dit | Select-Object -Last 8 | ForEach-Object { Write-Host $_ }; Stop-Avec 'Les outils ne sont pas tous là : relancez, ce qui est déjà pris reste.' 'Some tools are missing: start again, what is there stays.' }
}
$git = "$outils\mingit\cmd\git.exe"; if (Test-Path -LiteralPath $provisoire) { Remove-Item -LiteralPath $provisoire -Recurse -Force }
# l'icône du jeu et de Spartan.exe à la place de celle du kit : la vôtre, si vous en avez mis une dans le dossier du jeu, sinon celle du projet
$png = Join-Path (Split-Path $ici) 'icone.png'; if (-not (Test-Path -LiteralPath $png)) { $png = "$ici\icone.png" }
if (Test-Path -LiteralPath $png) {
  New-Icone $png "$Travail\icone.ico"
  if ((Get-Empreinte "$Travail\icone.ico") -ne (Get-Empreinte "$kit\assets\icon.ico")) {  # la même : ne rien toucher, sinon le jeu serait refait et installer.ps1 le croirait nouveau
    Copy-Item -LiteralPath "$Travail\icone.ico" -Destination "$kit\assets\icon.ico" -Force; [IO.File]::SetLastWriteTime("$kit\host\ps2run.rc", [DateTime]::Now)  # ninja ne regarde que ce fichier
  }
}

Write-Host (Dit '== 2/3 petits programmes graphiques du jeu, relus sur le disque' "== 2/3 the game's small graphics programs, read from the disc")
$donnees = "$kit\games\spartan"; [void][IO.Directory]::CreateDirectory($donnees)
if (Test-Path -LiteralPath "$donnees\disc.iso") { Remove-Item -LiteralPath "$donnees\disc.iso" }  # un simple lien vers l'image d'une construction précédente
Copy-Item -LiteralPath "$ici\entries.txt", "$ici\pas-de-temps.pnach" -Destination $donnees
& "$outils\python\python.exe" -I -X utf8 "$ici\programmes-vu.py" $Iso $donnees; if ($LASTEXITCODE) { exit 1 }

Write-Host (Dit "== 3/3 traduction du jeu et compilation (5 minutes sur un Ryzen 5 5500U), détails dans $journal" `
  "== 3/3 translation of the game and compilation (5 minutes on a Ryzen 5 5500U), details in $journal")
# un seul fichier, sans SDL2.dll à côté : le réglage que construire.sh prend dans cmake/win-x86_64-mingw.cmake
[IO.File]::WriteAllText("$Travail\un-seul-fichier.cmake", "set(PS2_WIN_STATIC ON CACHE BOOL `"Link ps2run.exe fully static`" FORCE)`n")
# le PATH et les variables : ces outils et Windows, rien d'autre de ce PC, sauf ce qu'il faut à installer.ps1 : l'autorisation de lancer des scripts, que donne construire.cmd, et le dossier de RecompLauncher
& { . "$outils\env.ps1" -Keep PSExecutionPolicyPreference, RECOMPLAUNCHER_DATA -Quiet }
$env:LANGUE = $langue  # env.ps1 l'a enlevée aussi
$env:PS2_JOBS = $coeurs; $env:PS2_AVX2 = '1'; $env:CMAKE_TOOLCHAIN_FILE = "$Travail\un-seul-fichier.cmake".Replace('\', '/'); $env:DISQUE = $Iso.Replace('\', '/')
[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'  # les compilateurs en héritent : le PC reste utilisable
$p = Start-Process -FilePath "$outils\mingit\usr\bin\bash.exe" -ArgumentList '-c "exec bash scripts/port.sh spartan \"$DISQUE\" --native-only --no-explore --pnach games/spartan/pas-de-temps.pnach 2>&1"' `
  -WorkingDirectory $kit -NoNewWindow -Wait -PassThru -RedirectStandardOutput $journal
if ($p.ExitCode) { Get-Content -LiteralPath $journal -Encoding UTF8 -Tail 20; Stop-Avec "La construction a échoué. Tout est dans $journal" "The build failed. All of it is in $journal" }
# quand le moteur d'affichage de PCSX2 ne se compile pas, le kit se contente de l'ancien : le jeu marcherait, avec une moins bonne image et sans les corrections
if (Select-String -LiteralPath $journal -SimpleMatch 'new graphics could not be built' -Quiet) {
  Stop-Avec "La construction a échoué : le moteur d'affichage ne se compile pas. Tout est dans $journal" "The build failed: the renderer does not compile. All of it is in $journal"
}
$exe = "$kit\build\native-spartan\ps2run.exe"
if (& "$outils\llvm-mingw\bin\llvm-objdump.exe" -p $exe | Select-String -SimpleMatch 'DLL Name: SDL2.dll') {
  Stop-Avec 'Le programme demande SDL2.dll : le réglage « un seul fichier » ne sert plus.' 'The program asks for SDL2.dll: the setting for a single file no longer works.'
}

[void][IO.Directory]::CreateDirectory("$neuf\windows"); Copy-Item -LiteralPath $exe -Destination "$neuf\windows"
# Spartan.exe, à double-cliquer (voir lanceur.cpp), avec la même icône que le jeu
& "$outils\llvm-mingw\bin\windres.exe" -O coff "$kit\host\ps2run.rc" "$Travail\icone.o"
if (-not $LASTEXITCODE) { & "$outils\llvm-mingw\bin\clang++.exe" -std=c++20 -O2 -municode -mwindows -static -s "$ici\lanceur.cpp" "$Travail\icone.o" -o "$neuf\Spartan.exe" }
if ($LASTEXITCODE) { Stop-Avec 'Spartan.exe ne se compile pas.' 'Spartan.exe does not compile.' }
$commit = Get-GitMuet -C $ici rev-parse HEAD; if (-not $commit) { $commit = 'inconnu' }
elseif (Get-GitMuet -C "$ici\.." status --porcelain -- .) { $commit += ' (avec des changements)' }
$lignes = "version $([IO.File]::ReadAllText("$ici\..\VERSION").Trim())", "commit $commit", "kit $version", "construit le $(Get-Date -Format yyyy-MM-dd)",
  "$(Get-Empreinte "$neuf\windows\ps2run.exe")  windows/ps2run.exe", "$(Get-Empreinte "$neuf\Spartan.exe")  Spartan.exe"
[IO.File]::WriteAllText("$neuf\version.txt", ($lignes -join "`n") + "`n")
if (Select-String -LiteralPath $journal -SimpleMatch 'using interpreter' -Quiet) {  # le jeu marche quand même : sans ce message, rien ne dirait pourquoi il est lent
  Write-Host (Dit "Attention : le traducteur a refusé des programmes graphiques du jeu, qui sera plus lent. Cherchez « using interpreter » dans $journal" `
    "Warning: the translator refused some of the game's graphics programs; the game will be slower. Look for 'using interpreter' in $journal") -ForegroundColor Yellow
}
Write-Host (Dit "Programmes prêts dans $neuf" "Programs ready in $neuf")
if ($Installer) { & "$ici\installer.ps1" $Travail; exit $LASTEXITCODE }
Write-Host (Dit "Pour l'installer : relancez la même commande avec -Installer" 'To install it: run the same command with -Installer')
exit 0
