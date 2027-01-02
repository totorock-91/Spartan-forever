# L'étape que RecompLauncher lance sans fenêtre : setup.cmd --prepare "--game=<image>.iso" [--textures]. Chargé par setup.ps1 ; sous Linux : preparer.sh.
#
# Elle revient après chaque nouvelle version : ce qui est à jour n'est pas refait. RecompLauncher suit les lignes « progress », montre les dernières lignes si elle
# échoue, et tue tout d'un coup quand le joueur annule : rien ne doit rester bloqué. Tout va dans le dossier qu'il donne, RECOMPLAUNCHER_DATA, le seul qu'il sache
# déplacer, garder et effacer. $ici, $jeu, $donnees, $Work, $Iso et $Textures viennent de setup.ps1.
$env:PYTHONDONTWRITEBYTECODE = '1'  # pas de __pycache__ parmi les fichiers de l'archive
$atelier = "$Work\textures-x4"; $liste = "$donnees\textures.sha256"  # la liste : les textures faites ici, pour ne pas confondre avec celles du joueur

function Write-Avance([int]$part, [string]$texte) { Write-Host ('progress {0} {1}' -f ($part / 100).ToString('0.00', [Globalization.CultureInfo]::InvariantCulture), $texte) }
function Invoke-Suivi([int]$de, [int]$a, [string]$script, [object[]]$mots) {  # ses étapes « == 2/4 texte » et ses « 35% » deviennent des lignes « progress » ; rend son code
  $part = $de
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$ici\$script" @mots | ForEach-Object {
    Write-Host $_
    if ($_ -match '^== (\d+)/(\d+) (.+)') { $n = $de + [math]::Floor(($a - $de) * ([int]$Matches[1] - 1) / [int]$Matches[2]); $texte = $Matches[3] -replace ' \(.*$', '' }  # sans la parenthèse, qui donne le chemin des journaux
    elseif ($_ -match '^ +((\d+)%.*)') { $texte = $Matches[1]; $n = $de + [math]::Floor(($a - $de) * [int]$Matches[2] * 9 / 1000) }  # 100% : il reste le pack à écrire
    else { return }
    if ($n -gt $part) { $part = $n }
    Write-Avance $part $texte
  }
  $LASTEXITCODE
}
function Get-Empreinte([string]$fichier) { (Get-FileHash -LiteralPath $fichier -Algorithm SHA256).Hash.ToLower() }

function Remove-Textures {  # celles d'ici seulement : un fichier que le joueur a changé ou ajouté reste
  if (Test-Path -LiteralPath $atelier) { Remove-Item -LiteralPath $atelier -Recurse -Force }
  if (-not (Test-Path -LiteralPath $liste)) { return }
  foreach ($l in [IO.File]::ReadAllLines($liste)) {
    $f = "$donnees\$($l.Substring(66))"; if ((Test-Path -LiteralPath $f) -and (Get-Empreinte $f) -eq $l.Substring(0, 64)) { Remove-Item -LiteralPath $f -Force }
  }
  foreach ($d in 'textures', 'textures-png', 'boutons-xbox') {
    if ((Test-Path -LiteralPath "$donnees\$d") -and -not (Get-ChildItem -LiteralPath "$donnees\$d" -Force | Select-Object -First 1)) { Remove-Item -LiteralPath "$donnees\$d" }
  }
  Remove-Item -LiteralPath $liste
}

function New-Textures([int]$de) {
  # arrêté net pendant un déballage, l'un de ces deux dossiers peut être à moitié plein ; les images déjà agrandies, elles, restent
  if (Test-Path -LiteralPath "$atelier\.en-cours") { foreach ($d in 'uv', 'python') { if (Test-Path -LiteralPath "$atelier\$d") { Remove-Item -LiteralPath "$atelier\$d" -Recurse -Force } } }
  [void][IO.Directory]::CreateDirectory($atelier); [IO.File]::WriteAllText("$atelier\.en-cours", '')
  # uv garde ses téléchargements dans le dossier personnel, sauf si on lui en donne un autre
  $env:UV_PYTHON_INSTALL_DIR = "$atelier\uv\python"; $env:UV_CACHE_DIR = "$atelier\uv\cache"
  if (-not (Test-Path -LiteralPath "$atelier\textures")) {
    if (Invoke-Suivi $de 99 textures.ps1 @($Iso, $atelier)) {
      Stop-Avec 'Le jeu est construit, mais pas ses textures. Recommencez : elles reprendront où elles en étaient. Ou décochez-les.' `
        'The game is built, but not its textures. Set up again and they go on where they stopped, or turn them off.'
    }
  }
  $dossiers = @(@('png', 'textures-png'), @('boutons-xbox', 'boutons-xbox'), @('textures', 'textures'))
  if (-not (Test-Path -LiteralPath "$atelier\liste")) {
    $lignes = foreach ($d in $dossiers) { foreach ($f in Get-ChildItem -LiteralPath "$atelier\$($d[0])" -File) { "$(Get-Empreinte $f.FullName)  $($d[1])\$($f.Name)" } }
    [IO.File]::WriteAllLines("$atelier\liste.partielle", [string[]]$lignes); Move-Item -LiteralPath "$atelier\liste.partielle" -Destination "$atelier\liste"
  }
  foreach ($d in $dossiers) {
    $source = "$atelier\$($d[0])"; $place = "$donnees\$($d[1])"; if (-not (Test-Path -LiteralPath $source)) { continue }
    if (Test-Path -LiteralPath $place) {  # ce que le joueur avait gardé passe devant. Effacer d'abord : plusieurs noms partagent une image, et un seul change
      foreach ($f in Get-ChildItem -LiteralPath $place -File) { Remove-Item -LiteralPath "$source\$($f.Name)" -ErrorAction SilentlyContinue; Copy-Item -LiteralPath $f.FullName -Destination $source }
      Remove-Item -LiteralPath $place -Recurse -Force
    }
    Move-Item -LiteralPath $source -Destination $place
  }
  Move-Item -LiteralPath "$atelier\liste" -Destination $liste -Force; Remove-Item -LiteralPath $atelier -Recurse -Force
}

function Complete-Reglages {  # RecompLauncher peut écrire keys.ini avant nous, avec ses seuls réglages : ils passent dans le fichier entier, qui explique les autres et les touches
  $f = "$donnees\partie\keys.ini"; $entier = [IO.File]::ReadAllText("$ici\keys-depart.ini")
  if (Test-Path -LiteralPath $f) {
    $avant = [IO.File]::ReadAllText($f); if ($avant -match '(?m)^# keys\.ini') { return }
    foreach ($m in [regex]::Matches($avant, '(?m)^[ \t]*([a-z0-9_]+)[ \t]*=[ \t]*([A-Za-z0-9_.,+: -]*?)[ \t\r]*$')) {
      $motif = "(?m)^(# )?$($m.Groups[1].Value) *=.*$"; $ligne = "$($m.Groups[1].Value) = $($m.Groups[2].Value)"
      if ($entier -match $motif) { $entier = [regex]::Replace($entier, $motif, $ligne) } else { $entier += "$ligne`n" }
    }
  }
  [void][IO.Directory]::CreateDirectory("$donnees\partie"); [IO.File]::WriteAllText($f, $entier)
}

function Test-AJour {  # tout est-il déjà fait ? Alors tout s'arrête là. Dans une fonction : « exit » dans un fichier chargé ne quitterait que lui
  # RecompLauncher a vérifié le disque ; un autre lanceur, peut-être pas. « wrong-input game » rouvre la ligne où le joueur choisit son image
  if (-not $Iso -or -not (Test-Path -LiteralPath $Iso -PathType Leaf) -or -not (Test-Disque $Iso)) {
    $raison = "Ce n'est pas l'image du jeu européen (SLES-53393), la seule que ces outils connaissent.", 'This is not an image of the European game (SLES-53393), the only one these tools know.'
    Write-Host "wrong-input game $(Dit $raison[0] $raison[1])"; Stop-Avec $raison[0] $raison[1]
  }
  Write-Avance 1 (Dit 'Vérification' 'Checking')
  # de quoi dépend le programme : les outils qui le font, et le disque (sa taille et sa date : le relire en entier prendrait trop de temps à chaque version)
  $disque = Get-Item -LiteralPath $Iso
  $script:voulu = "$($disque.Length) $($disque.LastWriteTimeUtc.Ticks) " + ((@('construire.ps1', 'construire.sh', 'entries.txt', 'pas-de-temps.pnach', 'programmes-vu.py', 'lanceur.cpp', 'icone.png' | ForEach-Object { "$ici\$_" }) +
      @(Get-ChildItem -LiteralPath "$ici\corrections" -Filter *.patch | Sort-Object Name | ForEach-Object { $_.FullName }) | ForEach-Object { Get-Empreinte $_ }) -join ' ')
  $script:marque = "$donnees\construit.txt"
  $script:construit = (Test-Path -LiteralPath "$donnees\windows\ps2run.exe") -and (Test-Path -LiteralPath $marque) -and [IO.File]::ReadAllText($marque) -eq $voulu
  if ($construit) {
    if (-not $Textures) { Remove-Textures }
    if (-not $Textures -or (Test-Path -LiteralPath $liste)) { Write-Host 'progress 1 Already built'; exit 0 }
  }
}

function Invoke-Preparation {
  [void][IO.Directory]::CreateDirectory($Work)
  # laissés par un git tué net, ils bloqueraient le suivant
  if (Test-Path -LiteralPath "$Work\kit\.git") { Get-ChildItem -LiteralPath "$Work\kit\.git" -Filter *.lock -Recurse -Force | Remove-Item -Force }
  $besoin = if ($construit -or (Test-Path -LiteralPath "$Work\resultat\version.txt")) { 1 } else { 5 }; $agrandir = $Textures -and -not (Test-Path -LiteralPath $liste); if ($agrandir) { $besoin += 3 }
  $libre = [math]::Floor((New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($Work))).AvailableFreeSpace / 1GB)
  if ($libre -lt $besoin) {
    Stop-Avec "Il ne reste que $libre Go sur ce disque, et il en faut environ $besoin. Faites de la place, puis recommencez." "Only $libre GB are free on this drive, and it takes about $besoin. Make some room, then set up again."
  }
  $fin = if ($agrandir) { 25 } else { 97 }; $debut = 2
  if (-not $construit) {
    if (Test-Path -LiteralPath $marque) { Remove-Item -LiteralPath $marque }  # écrit de nouveau à la fin : une construction interrompue recommence
    Write-Avance 2 (Dit 'Téléchargement des outils de construction, 343 Mo la première fois' 'Downloading the build tools, 343 MB the first time')
    if (Invoke-Suivi 2 $fin construire.ps1 @($Iso, $Work)) {
      # RecompLauncher reconnaît ces mots, et propose un dossier au chemin plus court
      if ($Work.Length -gt 100) { Write-Host (Dit "Le chemin de ce dossier est peut-être trop long (path too long) : $($Work.Length) caractères." "This folder's path may be the reason (path too long): $($Work.Length) characters.") }
      exit 1
    }
    if (Invoke-Suivi $fin $fin installer.ps1 @($Work)) { exit 1 }
    Complete-Reglages
    [IO.File]::WriteAllText($marque, $voulu); $debut = $fin
  }
  if ($agrandir) { New-Textures $debut } elseif (-not $Textures) { Remove-Textures }
  Write-Host "progress 1 $(Dit 'Prêt' 'Ready')"
}
