"""construire.cmd et installer.ps1 sur un vrai Windows (dans la CI), avec de faux programmes : la vraie construction demande le disque."""
import glob
import hashlib
import os
import shutil
import subprocess

import pytest
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, JEU, OUTILS

windows = pytest.mark.skipif(os.name != 'nt', reason='outils de Windows')
POWERSHELL = ('powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass')


def lance(*mots, **options):
    # avec cette variable, que certains outils posent, cmd ne cherche plus dans le dossier courant
    env = {k: v for k, v in os.environ.items() if k.upper() != 'NODEFAULTCURRENTDIRECTORYINEXEPATH'}
    return subprocess.run([str(m) for m in mots], capture_output=True, encoding='oem', stdin=subprocess.DEVNULL, timeout=120, env=env, **options)


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


def test_accents_lisibles_par_powershell():
    """sans la marque UTF-8 au début du fichier, Windows PowerShell 5.1 lit « première » de travers"""
    scripts = glob.glob(os.path.join(OUTILS, '*.ps1'))
    assert len(scripts) == 5
    for f in scripts:
        with open(f, 'rb') as g:
            assert g.read(3) == b'\xef\xbb\xbf', f


@windows
@pytest.mark.parametrize('nom', ['construire.ps1', 'installer.ps1', 'preparer.ps1', 'setup.ps1', 'textures.ps1'])
def test_syntaxe(nom):
    code = "$e = $null; [void][Management.Automation.Language.Parser]::ParseFile($env:SCRIPT, [ref]$null, [ref]$e); $e; exit @($e).Count"
    r = subprocess.run([*POWERSHELL, '-Command', code], capture_output=True, encoding='oem', env={**os.environ, 'SCRIPT': os.path.join(OUTILS, nom)})
    assert r.returncode == 0, r.stdout


@windows
@pytest.mark.parametrize('nom', ['construire.cmd', 'textures.cmd'])
def test_le_script_dit_ce_qu_il_lui_faut(nom):
    r = lance('cmd', '/d', '/c', nom, cwd=OUTILS)    # sans son chemin : cmd /c le coupe au premier « & »
    assert r.returncode == 2 and f'outils\\{nom} "<image du disque>.iso"' in r.stdout
    os.environ['LANGUE'] = 'en'
    try: r = lance('cmd', '/d', '/c', nom, cwd=OUTILS)
    finally: os.environ['LANGUE'] = 'fr'
    assert r.returncode == 2 and f'outils\\{nom} "<disc image>.iso"' in r.stdout


@windows
@pytest.mark.parametrize('nom', ['construire.cmd', 'textures.cmd'])
def test_image_absente(tmp_path, nom):
    r = lance('cmd', '/d', '/c', nom, tmp_path / 'pas là.iso', tmp_path / 'travail', cwd=OUTILS)
    assert r.returncode == 1 and 'Image du disque introuvable' in r.stdout and not (tmp_path / 'travail').exists()


@pytest.fixture(params=['Windows PowerShell', 'PowerShell 7'])
def depuis(request, tmp_path, monkeypatch):
    """la fenêtre d'où part la commande : PowerShell 7 passe ses modules à ce qu'il lance, et Get-FileHash y manque à Windows PowerShell"""
    modules = tmp_path / 'modules' / 'Microsoft.PowerShell.Utility'
    modules.mkdir(parents=True)
    if request.param == 'PowerShell 7':
        (modules / 'Microsoft.PowerShell.Utility.psd1').write_text(
            "@{ ModuleVersion = '7.0.0.0'; NestedModules = 'Microsoft.PowerShell.Commands.Utility.dll'; CmdletsToExport = 'Get-FileHash', 'Write-Host' }")
    monkeypatch.setenv('PSModulePath', str(tmp_path / 'modules'))


@windows
def test_telechargement_abime_refuse(tmp_path, depuis):
    """rien ne se déballe ni ne se lance si l'empreinte n'est pas la bonne, et le fichier part pour que l'essai suivant le reprenne"""
    (tmp_path / 'jeu.iso').write_bytes(DISQUE_EUROPEEN)
    zip_abime = tmp_path / 'travail' / 'kit' / 'downloads' / 'MinGit-2.56.0.2-64-bit.zip'
    zip_abime.parent.mkdir(parents=True)
    zip_abime.write_text('coupé', encoding='utf-8')
    r = lance('cmd', '/d', '/c', 'construire.cmd', tmp_path / 'jeu.iso', f'{tmp_path / "travail"}\\', cwd=OUTILS)
    assert r.returncode == 1 and "n'est pas le fichier attendu" in r.stdout and not zip_abime.exists()
    assert not (tmp_path / 'travail' / 'resultat').exists()


@windows
def test_autre_edition_refusee_avant_tout_telechargement(tmp_path):
    (tmp_path / 'autre.iso').write_bytes(AUTRE_DISQUE)
    r = lance('cmd', '/d', '/c', 'construire.cmd', tmp_path / 'autre.iso', tmp_path / 'travail', cwd=OUTILS)
    assert r.returncode == 1 and "autre.iso n'est pas l'image du jeu europ" in r.stdout and not (tmp_path / 'travail').exists()


@pytest.fixture
def jeu(tmp_path):
    """le dossier du jeu chez le joueur, avec sa sauvegarde"""
    ici = tmp_path / "l'ete & moi" / 'Spartan PC'
    for d in ('outils', 'partie', 'textures', 'boutons-xbox'):
        (ici / d).mkdir(parents=True)
    for f in ('VERSION', 'Spartan.cmd'):
        shutil.copy(os.path.join(JEU, f), ici)
    shutil.copy(os.path.join(OUTILS, 'installer.ps1'), ici / 'outils')
    (ici / 'partie' / 'spartan.ps2').write_text('ma partie')
    return ici


@pytest.fixture
def installe(tmp_path, jeu):
    """installe(contenu, commit) : une construction, puis son installation"""
    def fait(contenu, commit='neuf', abime=None):
        neuf = tmp_path / 'travail' / 'resultat'
        (neuf / 'windows').mkdir(parents=True, exist_ok=True)
        programmes = {'windows/ps2run.exe': contenu, 'Spartan.exe': f'lance {contenu}'}
        for nom, dedans in programmes.items():
            (neuf / nom).write_text('coupé' if abime == nom else dedans, encoding='utf-8')
        lignes = ['version 2.0.0', f'commit {commit}', 'kit abc', 'construit le 2027-01-01', *(f'{empreinte(dedans)}  {nom}' for nom, dedans in programmes.items())]
        (neuf / 'version.txt').write_text('\n'.join(lignes) + '\n', newline='\n')
        return lance(*POWERSHELL, '-File', jeu / 'outils' / 'installer.ps1', neuf.parent)
    return fait


@windows
def test_installation(jeu, installe, depuis):
    r = installe('un')
    assert r.returncode == 0, r.stdout + r.stderr
    assert (jeu / 'windows' / 'ps2run.exe').read_text() == 'un' and (jeu / 'Spartan.exe').read_text() == 'lance un' and 'commit neuf' in r.stdout
    assert (jeu / 'partie' / 'spartan.ps2').read_text() == 'ma partie' and not (jeu / 'ancienne-version').exists()
    assert (jeu / 'version.txt').read_bytes() == (jeu.parent.parent / 'travail' / 'resultat' / 'version.txt').read_bytes()


@windows
def test_ancienne_version_gardee(jeu, installe):
    installe('un', 'c1')
    installe('deux', 'c2')
    installe('deux', 'c2')    # la même, installée deux fois : la plus ancienne reste
    assert (jeu / 'windows' / 'ps2run.exe').read_text() == 'deux'
    assert (jeu / 'ancienne-version' / 'windows' / 'ps2run.exe').read_text() == 'un'
    assert 'commit c1' in (jeu / 'ancienne-version' / 'version.txt').read_text()
    (jeu / 'version.txt').unlink()    # copié à la main, sans sa description : celle d'avant ne doit pas passer pour la sienne
    installe('trois', 'c3')
    assert (jeu / 'ancienne-version' / 'windows' / 'ps2run.exe').read_text() == 'deux' and not (jeu / 'ancienne-version' / 'version.txt').exists()


@windows
def test_textures_mises_en_place(jeu, installe):
    """les textures du joueur restent ; les boutons arrivent même si leur dossier est déjà là"""
    travail = jeu.parent.parent / 'travail'
    for nom in ('textures', 'png', 'boutons-xbox'):
        (travail / nom).mkdir(parents=True)
        (travail / nom / 'a.dds').write_text(f'{nom} neuf')
    (jeu / 'textures' / 'a.dds').write_text('ma retouche')
    r = installe('un')
    assert r.returncode == 0 and 'textures-png : mis en place' in r.stdout and 'boutons-xbox : copi' in r.stdout, r.stdout + r.stderr
    assert (jeu / 'textures' / 'a.dds').read_text() == 'ma retouche' and (jeu / 'textures-png' / 'a.dds').read_text() == 'png neuf'
    assert (jeu / 'boutons-xbox' / 'a.dds').read_text() == 'boutons-xbox neuf'
    shutil.rmtree(jeu / 'textures')
    assert 'textures : mis en place' in installe('un').stdout and (jeu / 'textures' / 'a.dds').read_text() == 'textures neuf'


@windows
def test_restes_de_la_2_0_0(jeu, installe):
    """son lanceur posait les boutons Xbox dans textures, et gardait une copie du disque : sans ménage, la manette PlayStation aurait des boutons Xbox"""
    for f in ('boutons-xbox/a.dds', 'textures/a.dds', 'boutons-xbox/b.dds'):
        (jeu / f).write_text('bouton')
    (jeu / 'textures' / 'b.dds').write_text('ma retouche')
    for f in ('Jeu (touches Xbox).iso', 'Seul (touches Xbox).iso'):
        (jeu / 'boutons-xbox' / f).write_text('copie')
    (jeu.parent / 'Jeu.iso').write_text('disque')
    r = installe('un')
    assert r.returncode == 0 and r.stdout.count('elle ne sert plus') == 1, r.stdout + r.stderr
    assert [f.name for f in (jeu / 'textures').iterdir()] == ['b.dds']
    assert sorted(f.name for f in (jeu / 'boutons-xbox').iterdir()) == ['Seul (touches Xbox).iso', 'a.dds', 'b.dds']    # sans son original, une copie reste


@windows
def test_le_programme_linux_garde_sa_ligne(jeu, installe):
    """Spartan.sh --version y cherche l'empreinte du programme Linux, que cette installation ne change pas"""
    (jeu / 'linux').mkdir()
    (jeu / 'linux' / 'ps2run').write_text('linux')
    linux = f"{empreinte('linux')}  linux/ps2run"
    (jeu / 'version.txt').write_text(f"version 1.0.0\ncommit vieux\nkit abc\nconstruit le 2026-12-26\n{linux}\n{empreinte('w')}  windows/ps2run.exe\n", newline='\n')
    for contenu in ('un', 'deux'):
        assert installe(contenu).returncode == 0
        assert (jeu / 'version.txt').read_text().splitlines() == [
            'version 2.0.0', 'commit neuf', 'kit abc', 'construit le 2027-01-01',
            'Windows seulement : linux/ps2run est encore celui de la version 1.0.0, commit vieux', linux,
            f'{empreinte(contenu)}  windows/ps2run.exe', f"{empreinte(f'lance {contenu}')}  Spartan.exe"]


@windows
@pytest.mark.parametrize('nom', ['windows/ps2run.exe', 'Spartan.exe'])
def test_construction_inachevee_refusee(jeu, installe, nom):
    r = installe('un', abime=nom)
    assert r.returncode == 1 and 'relancez construire.cmd' in r.stdout and not (jeu / 'windows').exists() and not (jeu / 'Spartan.exe').exists()


@windows
def test_jeu_ouvert(jeu, installe):
    installe('un')
    shutil.copy(os.path.join(os.environ['WINDIR'], 'System32', 'PING.EXE'), jeu / 'windows' / 'ps2run.exe')
    p = subprocess.Popen([jeu / 'windows' / 'ps2run.exe', '-n', '60', '127.0.0.1'], stdout=subprocess.DEVNULL)
    try:
        r = installe('deux')
    finally:
        p.kill()
        p.wait()
    assert r.returncode == 1 and 'Le jeu est ouvert' in r.stdout
