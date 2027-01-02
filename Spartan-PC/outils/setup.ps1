# De l'image de votre disque au jeu, d'un seul coup (Windows 10 et 11) : construit le programme, le met en place, puis fait les textures.
#
#   setup.cmd ["<image du disque>.iso"] [-Textures | -NoTextures] [-Work <dossier de travail>] [-Yes]
#   setup.cmd --prepare "--game=<image du disque>.iso" [--textures]     pour RecompLauncher : ni fenêtre, ni question, ni textures si on ne les demande pas
#
# Sans image donnée, il prend celle du jeu européen rangée dans le dossier du projet, dans Spartan-PC ou dans le dossier au-dessus ; sinon, il la demande. Relancez-le
# après une mise à jour : ce qui n'a pas changé n'est pas refait. -Yes prend la réponse proposée à chaque question.
param([string]$Iso, [switch]$Textures, [switch]$NoTextures, [string]$Work, [switch]$Yes, [switch]$Help, [switch]$Prepare)
$env:PSModulePath = "$PSHOME\Modules;$env:PSModulePath"  # PowerShell 7 passe ses modules à ce qu'il lance : sans cette ligne, Get-FileHash y serait introuvable
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; $ici = $PSScriptRoot; $jeu = Split-Path $ici; $projet = Split-Path $jeu
$donnees = if ($env:RECOMPLAUNCHER_DATA) { $env:RECOMPLAUNCHER_DATA } else { $jeu }  # RecompLauncher a son dossier pour tout ce qui n'est pas dans l'archive, voir Spartan.cmd
if ($Prepare) { $Yes = $true; $Iso = $env:SPARTAN_JEU; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false }  # l'image vient de setup.cmd ; RecompLauncher lit de l'UTF-8
# les messages en français sur un Windows en français, en anglais ailleurs ; « set LANGUE=fr » ou « set LANGUE=en » force le choix. Les autres scripts suivent
$langue = if ("$(if ($env:LANGUE) { $env:LANGUE } else { (Get-UICulture).Name })" -like 'fr*') { 'fr' } else { 'en' }; $env:LANGUE = $langue
function Dit([string]$francais, [string]$anglais) { if ($langue -eq 'fr') { $francais } else { $anglais } }
function Stop-Avec([string]$francais, [string]$anglais) { Write-Host; Write-Host (Dit $francais $anglais) -ForegroundColor Red; exit 1 }
function Test-Oui([bool]$proposee, [string]$francais, [string]$anglais) {  # vrai si la réponse est oui ; Entrée prend la réponse proposée
  if ($Yes) { return $proposee }
  $choix = if ($proposee) { Dit '[O/n]' '[Y/n]' } else { Dit '[o/N]' '[y/N]' }
  $reponse = Read-Host "$(Dit $francais $anglais) $choix"
  if ($reponse) { $reponse -match '^[oOyY]' } else { $proposee }
}
function Test-Disque([string]$fichier) {  # le nom du programme du jeu européen est au début de l'image
  $f = [IO.File]::OpenRead($fichier); $debut = New-Object byte[] 1MB; [void]$f.Read($debut, 0, 1MB); $f.Close()
  [Text.Encoding]::ASCII.GetString($debut).Contains('SLES_533.93;1')
}
function Find-Disque([string[]]$dossiers) {  # le dossier au-dessus n'existe pas quand le projet est à la racine d'un disque dur
  foreach ($d in $dossiers | Where-Object { $_ }) { Get-ChildItem -LiteralPath $d -Filter *.iso -File -ErrorAction SilentlyContinue | Where-Object { Test-Disque $_.FullName } | Select-Object -First 1 -ExpandProperty FullName }
}
function Test-JeuOuvert { [bool](Get-Process -Name ps2run, Spartan -ErrorAction SilentlyContinue | Where-Object { $_.Path -in "$donnees\windows\ps2run.exe", "$jeu\Spartan.exe" }) }
function Invoke-Etape([string]$script, [object[]]$mots) {  # dans un autre PowerShell : construire.ps1 change les variables d'environnement
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$ici\$script" @mots
  if ($LASTEXITCODE) { Stop-Avec "Arrêté : la raison est au-dessus. Relancez setup.cmd, ce qui est déjà fait reste." 'Stopped: the reason is above. Run setup.cmd again, what is done stays.' }
}
if ($Help) {
  Dit ((Get-Content -LiteralPath $PSCommandPath -Encoding UTF8 -TotalCount 7 | ForEach-Object { $_ -replace '^# ?', '' }) -join "`n") @'
From your disc image to the game in one go (Windows 10 and 11): builds the program, puts it in place, then makes the textures.

  setup.cmd ["<disc image>.iso"] [-Textures | -NoTextures] [-Work <work folder>] [-Yes]
  setup.cmd --prepare "--game=<disc image>.iso" [--textures]     for RecompLauncher: no window, no questions, and textures only when asked for

Without an image, it takes the one of the European game that lies in the project's folder, in Spartan-PC or in the folder above; if there is none, it asks. Run it
again after an update: what has not changed is not made again. -Yes takes the suggested answer to every question.
'@
  exit 0
}
Write-Host "Spartan-forever $([IO.File]::ReadAllText("$jeu\VERSION").Trim())"
if (-not $Work -and $donnees -ne $jeu) { $Work = "$donnees\cache" }
# 1. ce PC peut-il construire le jeu, et le faire tourner ?
$noyau = Add-Type -Name Noyau -Namespace Spartan -PassThru -MemberDefinition '[DllImport("kernel32.dll")] public static extern bool IsProcessorFeaturePresent(uint numero);'
if (-not [Environment]::Is64BitOperatingSystem -or -not $noyau::IsProcessorFeaturePresent(40)) {  # 40 : PF_AVX2_INSTRUCTIONS_AVAILABLE
  Stop-Avec "Ce processeur ne connaît pas l'AVX2 : le jeu ne démarrerait pas. Il faut un Intel Core de 2013 ou plus récent, ou un AMD Ryzen." `
    'This processor does not have AVX2: the game would not start. It takes an Intel Core from 2013 or later, or an AMD Ryzen.'
}
if ($Prepare) { . "$ici\preparer.ps1"; Test-AJour }  # il s'arrête là si tout est à jour
# Windows 11 peut refuser tout programme qu'il ne connaît pas, et ceux d'ici sont neufs. 0 : désactivé, 1 : activé, 2 : à l'essai, il ne refuse encore rien
$controle = try { (Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy' -Name VerifiedAndReputablePolicyState -ErrorAction Stop).VerifiedAndReputablePolicyState } catch { 0 }
if ($controle -eq 1) {
  Write-Host (Dit ("Le « Contrôle intelligent des applications » de Windows est activé. Il refuse les programmes que Windows ne connaît pas, et celui-ci va être fabriqué sur " +
      "votre PC : le jeu risque de ne pas démarrer. Il n'y a pas d'exception pour un seul programme. Il se règle dans Sécurité Windows, Contrôle des applications et du navigateur, et vaut pour tout le PC.") `
      ("Smart App Control is on. It blocks programs that Windows does not know, and this one will be made on your PC: the game may not start. There is no exception for a single " +
      'program. Its setting is in Windows Security, App & browser control, and counts for the whole PC.')) -ForegroundColor Yellow
  if (-not (Test-Oui $false 'Continuer quand même ?' 'Go on anyway?')) { exit 1 }
}
# 2. l'image du disque
if (-not $Iso) { $Iso = Find-Disque $projet, $jeu, (Split-Path $projet) | Select-Object -First 1 }
if (-not $Iso -and -not $Yes) {
  Add-Type -AssemblyName System.Windows.Forms
  $fenetre = New-Object Windows.Forms.OpenFileDialog -Property @{ Title = (Dit "L'image du disque européen (SLES-53393)" 'The image of the European disc (SLES-53393)'); Filter = 'ISO (*.iso)|*.iso' }
  Write-Host (Dit "Choisissez l'image du disque dans la fenêtre qui s'ouvre." 'Choose the disc image in the window that opens.')
  if ($fenetre.ShowDialog() -eq 'OK') { $Iso = $fenetre.FileName }
}
if (-not $Iso) {
  Stop-Avec "Image du disque introuvable : placez votre fichier .iso dans $projet, ou donnez son chemin : setup.cmd `"<image>.iso`"" `
    "Disc image not found: put your .iso file in $projet, or give its path: setup.cmd `"<image>.iso`""
}
if (-not (Test-Path -LiteralPath $Iso -PathType Leaf)) { Stop-Avec "Image du disque introuvable : $Iso" "Disc image not found: $Iso" }
$Iso = (Resolve-Path -LiteralPath $Iso).ProviderPath; $nom = Split-Path -Leaf $Iso
if (-not (Test-Disque $Iso)) {
  Stop-Avec "$nom n'est pas l'image du jeu européen (SLES-53393), la seule que ces outils connaissent." "$nom is not an image of the European game (SLES-53393), the only one these tools know."
}
Write-Host (Dit "Disque : $Iso" "Disc: $Iso")
if ($Prepare) { Invoke-Preparation; exit 0 }
# 3. ce qu'il reste à faire, et la place
if (-not $Work) { $Work = "$projet\travail"; if ($Work.Length -gt 80) { $Work = "$env:SystemDrive\spartan-forever" } }  # Windows s'arrête à 260 caractères, et le kit a des dossiers profonds
$neuf = -not (Test-Path -LiteralPath $Work) -or -not (Get-ChildItem -LiteralPath $Work -Force | Select-Object -First 1)
$Work = [IO.Directory]::CreateDirectory($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Work)).FullName.TrimEnd('\')
if ($neuf) { [IO.File]::WriteAllText("$Work\.spartan-forever", '') }  # un dossier neuf ou vide est à nous : lui seul pourra être effacé à la fin
$faire = if (Test-Path -LiteralPath "$donnees\textures") { $false } elseif ($Textures) { $true } elseif ($NoTextures) { $false } else {
  Test-Oui $true 'Faire aussi les textures ×4 et les boutons Xbox ? Une demi-heure de plus sur un PC rapide, sur le processeur seulement. Vous pourrez déjà jouer.' `
    'Make the ×4 textures and the Xbox buttons too? Half an hour more on a fast PC, on the processor only. You will be able to play already.'
}
$besoin = if ($faire) { 8 } else { 5 }; $libre = [math]::Floor((New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($Work))).AvailableFreeSpace / 1GB)
if ($libre -lt $besoin -and -not (Test-Oui $false "Il ne reste que $libre Go libres, et il en faut environ $besoin. Continuer quand même ?" "Only $libre GB are free, and it takes about $besoin. Go on anyway?")) { exit 1 }
if (Test-JeuOuvert) { Stop-Avec 'Le jeu est ouvert : fermez-le, puis relancez.' 'The game is open: close it, then start again.' }
# 4. le programme. Le lanceur cherche un .iso dans le dossier du jeu et juste au-dessus : une image rangée ou nommée autrement y est reliée, jamais par-dessus un
# autre fichier, et sans prendre de place si elle est sur le même disque dur
if (-not (Find-Disque $jeu, $projet)) {
  $lien = "$projet\$([IO.Path]::GetFileNameWithoutExtension($Iso))"; if (Test-Path -LiteralPath "$lien.iso") { $lien += ' (SLES-53393)' }
  try { [void](New-Item -ItemType HardLink -Path "$lien.iso" -Value $Iso) } catch {
    Write-Host (Dit "Copie de $nom dans $projet, où le jeu la cherche" "Copying $nom to $projet, where the game looks for it"); Copy-Item -LiteralPath $Iso -Destination "$lien.iso"
  }
}
Write-Host (Dit 'Construction du jeu : 5 à 10 minutes la première fois, plus le téléchargement de 343 Mo. Le PC reste utilisable.' `
  'Building the game: 5 to 10 minutes the first time, and 343 MB to download. You can go on using the PC.')
Invoke-Etape construire.ps1 @($Iso, $Work, '-Installer')
# 5. les textures
if ($faire) {
  Write-Host (Dit 'Le jeu est prêt : vous pouvez déjà jouer avec Spartan.exe. Les textures sont en route ; interrompues, elles reprennent où elles en étaient.' `
    'The game is ready: you can play already, with Spartan.exe. The textures are under way; when interrupted, they go on where they stopped.')
  if (-not (Test-Path -LiteralPath "$Work\textures")) { Invoke-Etape textures.ps1 @($Iso, $Work) }
  if (Test-JeuOuvert) {
    Write-Host (Dit 'Les textures sont faites. Fermez le jeu pour les mettre en place.' 'The textures are done. Close the game to put them in place.')
    while (Test-JeuOuvert) { Start-Sleep -Seconds 2 }
  }
  Invoke-Etape installer.ps1 @($Work)
}
# 6. et après
if ((Test-Path -LiteralPath "$Work\.spartan-forever") -and (Test-Oui $false 'Effacer le dossier de travail ? Le garder rend la prochaine mise à jour plus rapide.' `
      'Delete the work folder? Keeping it makes the next update faster.')) { Remove-Item -LiteralPath $Work -Recurse -Force }
if (-not $Yes -and (Test-Oui $true 'Mettre un raccourci sur le bureau ?' 'Put a shortcut on the desktop?')) {
  $raccourci = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Spartan-forever.lnk")
  $raccourci.TargetPath = "$jeu\Spartan.exe"; $raccourci.WorkingDirectory = $jeu; $raccourci.Save()
}
Write-Host; Write-Host (Dit "C'est prêt : $jeu\Spartan.exe" "All done: $jeu\Spartan.exe") -ForegroundColor Green
if (-not $Yes -and (Test-Oui $true 'Jouer maintenant ?' 'Play now?')) { Start-Process -FilePath "$jeu\Spartan.exe" }
exit 0
