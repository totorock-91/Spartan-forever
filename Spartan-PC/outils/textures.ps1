# Fait le pack de textures ×4 et les boutons Xbox sous Windows 10 ou 11, à partir de votre image du disque, sans Linux et sans rien installer.
#
#   outils\textures.cmd "<image du disque>.iso" <dossier de travail>
#
# Tout se calcule sur le PROCESSEUR, en priorité basse : la carte graphique n'est pas sollicitée. Comptez environ 30 minutes sur un Ryzen 7 5800X,
# davantage sur un portable. Un calcul interrompu reprend où il s'était arrêté. Il faut environ 3 Go libres, et Internet la première fois : le modèle
# de Real-ESRGAN (45 Mo), Python et ses bibliothèques, rangés dans le dossier de travail.
# Résultat, dans ce dossier : textures (le pack), png (les mêmes images, à retoucher) et boutons-xbox. Pour les mettre dans le dossier du jeu,
# lancez ensuite construire.cmd avec le même dossier de travail et -Installer. Sous Linux : textures.sh.
param([string]$Iso, [string]$Travail)
$env:PSModulePath = "$PSHOME\Modules;$env:PSModulePath"  # PowerShell 7 passe ses modules à ce qu'il lance : sans cette ligne, Get-FileHash y serait introuvable
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; $ici = $PSScriptRoot
# les messages en français sur un Windows en français, en anglais ailleurs ; « set LANGUE=fr » ou « set LANGUE=en » force le choix. Les outils en Python suivent
$langue = if ("$(if ($env:LANGUE) { $env:LANGUE } else { (Get-UICulture).Name })" -like 'fr*') { 'fr' } else { 'en' }; $env:LANGUE = $langue
function Dit([string]$francais, [string]$anglais) { if ($langue -eq 'fr') { $francais } else { $anglais } }
function Stop-Avec([string]$francais, [string]$anglais) { Write-Host (Dit $francais $anglais) -ForegroundColor Red; exit 1 }
if (-not $Iso -or -not $Travail) {
  Dit ((Get-Content -LiteralPath $PSCommandPath -Encoding UTF8 -TotalCount 9 | ForEach-Object { $_ -replace '^# ?', '' }) -join "`n") @'
Makes the ×4 texture pack and the Xbox buttons on Windows 10 or 11, from your disc image, without Linux and without installing anything.

  outils\textures.cmd "<disc image>.iso" <work folder>

All of it is computed on the PROCESSOR, at low priority: the graphics card has nothing to do. It takes about 30 minutes on a Ryzen 7 5800X, more on
a laptop. When it is interrupted, it goes on where it stopped. It takes about 3 GB of free space, and the Internet the first time: the model of
Real-ESRGAN (45 MB), Python and its libraries, kept in the work folder.
Result, in that folder: textures (the pack), png (the same pictures, to change them) and boutons-xbox. To put them into the game's folder, then run
construire.cmd with the same work folder and -Installer. On Linux: textures.sh.
'@
  exit 2
}
if (-not (Test-Path -LiteralPath $Iso -PathType Leaf)) { Stop-Avec "Image du disque introuvable : $Iso" "Disc image not found: $Iso" }
$Iso = (Resolve-Path -LiteralPath $Iso).ProviderPath
$Travail = $Travail.TrimEnd('"', '\') -replace '^[A-Za-z]:$', '$0\'  # "C:\spartan\" arrive ici avec son guillemet ; C:\ reste la racine du disque
$Travail = [IO.Directory]::CreateDirectory($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Travail)).FullName
if (Test-Path -LiteralPath "$Travail\textures") { Stop-Avec "$Travail\textures existe déjà : déplacez-le d'abord." "$Travail\textures is already there: move it away first." }
# les mêmes fichiers que textures.sh
$modele = "$Travail\real-esrgan.zip"; $lignes = [IO.File]::ReadAllText("$ici\textures.sh")
if ($lignes -notmatch '(?m)^table=(\S+)\r?$') { Stop-Avec 'textures.sh ne dit plus où prendre la table des noms.' 'textures.sh no longer says where the table of names is.' }; $table = $Matches[1]
if ($lignes -notmatch '(?m)^archive=(\S+); empreinte=([0-9a-f]{64})\r?$') { Stop-Avec 'textures.sh ne dit plus où prendre le modèle.' 'textures.sh no longer says where the model is.' }; $archive, $empreinte = $Matches[1], $Matches[2]

function Get-Fichier([string]$adresse, [string]$fichier, [string]$attendue) {  # mis en place d'un seul coup, une fois entier et vérifié
  if (Test-Path -LiteralPath $fichier) { return }
  & curl.exe -fsSL --retry 5 --retry-delay 5 --connect-timeout 30 -o "$fichier.partiel" $adresse
  if ($LASTEXITCODE) { Stop-Avec "Téléchargement impossible : $adresse. Vérifiez la connexion, puis relancez." "Cannot download $($adresse): check the connection, then start again." }
  if ($attendue -and (Get-FileHash -LiteralPath "$fichier.partiel" -Algorithm SHA256).Hash -ne $attendue) {
    Remove-Item -LiteralPath "$fichier.partiel"; $nom = Split-Path -Leaf $fichier
    Stop-Avec "$nom n'est pas le fichier attendu : il est supprimé, relancez." "$nom is not the expected file: it is deleted, start again."
  }
  Move-Item -LiteralPath "$fichier.partiel" -Destination $fichier -Force
}

Write-Host (Dit '== préparation : Python, ses bibliothèques et le modèle' '== preparation: Python, its libraries and the model')
$uv = Get-Command uv.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source
if (-not $uv) {  # uv va chercher Python et les bibliothèques ; rien ne sort du dossier de travail
  $uv = "$Travail\uv\uv.exe"; $env:UV_PYTHON_INSTALL_DIR = "$Travail\uv\python"; $env:UV_CACHE_DIR = "$Travail\uv\cache"
  if (-not (Test-Path -LiteralPath $uv)) {
    [void][IO.Directory]::CreateDirectory("$Travail\uv")
    Get-Fichier 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip' "$Travail\uv\uv.zip" '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'
    & "$env:SystemRoot\System32\tar.exe" -xf "$Travail\uv\uv.zip" -C "$Travail\uv"; if ($LASTEXITCODE) { Stop-Avec 'uv.zip ne se déballe pas.' 'uv.zip cannot be unpacked.' }
  }
}
$python = "$Travail\python\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { & $uv venv -q -p 3.13 "$Travail\python"; if ($LASTEXITCODE) { Stop-Avec 'uv ne trouve pas Python 3.13.' 'uv cannot find Python 3.13.' } }
& $uv pip install -q -p $python --require-hashes -r "$ici\textures\requirements.txt"; if ($LASTEXITCODE) { Stop-Avec 'Les bibliothèques Python ne sont pas toutes là : relancez.' 'Some Python libraries are missing: start again.' }
& { $ErrorActionPreference = 'Continue'; & $python -c 'import onnxruntime' 2> $null }; if ($LASTEXITCODE) {
  Stop-Avec 'Il manque les composants Visual C++ de Microsoft : installez https://aka.ms/vs/17/release/vc_redist.x64.exe, puis relancez.' `
    'The Visual C++ components of Microsoft are missing: install https://aka.ms/vs/17/release/vc_redist.x64.exe, then start again.'
}
Get-Fichier $table "$Travail\GSTables.cpp"
if ($env:MODELE) { $modele = $env:MODELE } else { Get-Fichier $archive $modele $empreinte }  # MODELE : un autre modèle d'Upscayl de même forme, sans .param

[Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'  # Python en hérite : le PC reste utilisable
& $python -X utf8 "$ici\textures\faire.py" $Iso "$Travail\GSTables.cpp" $modele $Travail; if ($LASTEXITCODE) { exit 1 }
Write-Host (Dit "Textures prêtes dans $Travail. Pour les mettre dans le jeu : outils\construire.cmd avec le même dossier de travail et -Installer." `
  "Textures ready in $Travail. To put them into the game: outils\construire.cmd with the same work folder and -Installer.")
exit 0
