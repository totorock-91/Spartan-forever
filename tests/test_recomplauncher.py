"""recomplauncher.json dit vrai, et l'étape que RecompLauncher lance (setup --prepare) fait ce qu'il attend, avec de faux outils de construction."""
import json
import os
import re
import shutil
import subprocess

import pytest
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, JEU, OUTILS, RACINE

WINDOWS = os.name == 'nt'
with open(os.path.join(RACINE, 'recomplauncher.json'), encoding='utf-8') as f: FICHE = json.load(f)


def lit(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding='utf-8-sig') as f: return f.read()


def test_programmes_dans_l_archive():
    """chacun existe, un par système, et celui de Linux garde son droit d'exécution dans git, donc dans l'archive"""
    for etape in ('prepare', 'start'):
        appimage, cmd, sh = FICHE[etape]['program']
        assert appimage.endswith('.AppImage')    # RecompLauncher la reconnaît à cela, sous n'importe quel nom, et lance son AppRun
        assert cmd.endswith('.cmd') and os.path.isfile(os.path.join(RACINE, cmd)) and os.path.isfile(os.path.join(RACINE, sh))
        r = subprocess.run(['git', '-C', RACINE, 'ls-files', '-s', sh], capture_output=True, encoding='utf-8')
        if r.stdout: assert r.stdout.startswith('100755')


def test_reglages_du_fichier():
    """chaque réglage a son nom dans keys.ini, et sa valeur de départ est celle du jeu : sinon, la page montrerait un faux choix"""
    depart = dict(re.findall(r'^(?:# )?(\w+) = (.*)$', lit('Spartan-PC', 'outils', 'keys-depart.ini'), re.M))
    for s in FICHE['settings']:
        if s.get('in') == 'args': continue
        cles = {s['slider']['key']} if 'slider' in s else {c for choix in s['choices'] for c in choix['set']}
        assert cles == set(s['defaults'])
        for cle in cles: assert cle in depart, cle
        if 'choices' in s: assert s['choices'][[c['set'] for c in s['choices']].index(s['defaults'])]
    exemples = {'double_rate'}    # cette ligne-là montre comment le mettre en marche, pas sa valeur de départ
    for s in FICHE['settings']:
        for cle, valeur in s.get('defaults', {}).items(): assert cle in exemples or depart[cle] == valeur, cle
    for cle, valeur in FICHE['config'][0]['ensure'].items(): assert depart[cle] == valeur


def test_codes_expliques():
    """chaque code que les lanceurs rendent à RecompLauncher a son explication"""
    donnes = set(re.findall(r'\barret (\d+) ', lit('Spartan-PC', 'Spartan.sh'))) | set(re.findall(r'set "CODE=(\d+)"', lit('Spartan-PC', 'Spartan.cmd')))
    assert donnes == set(FICHE['exit_codes']) - {'2'}    # 2 vient du jeu : une option qu'il ne connaît pas


def test_disque_connu():
    """la copie que construire.sh et Spartan.cmd connaissent ; son CRC32 vient de Redump (redump.org/disc/7850)"""
    jeu, = FICHE['inputs']
    assert str(jeu['dumps'][0]['size']) in lit('Spartan-PC', 'Spartan.cmd') and jeu['check'] == {'ids': ['SLES-53393'], 'iso9660': 'SLES_533.93'}


@pytest.mark.skipif(WINDOWS, reason="l'archive se fait sous Linux")
def test_archive(tmp_path):
    """celle d'une version : recomplauncher.json en haut, les scripts exécutables, et un nom qui dit son système"""
    if subprocess.run(['git', '-C', RACINE, 'cat-file', '-e', 'HEAD:recomplauncher.json'], capture_output=True).returncode: pytest.skip('pas encore dans git')
    r = subprocess.run([os.path.join(RACINE, '.github', 'archive.sh'), 'HEAD', str(tmp_path)], capture_output=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr
    version = lit('Spartan-PC', 'VERSION').strip()
    assert sorted(f.name for f in tmp_path.iterdir()) == [f'Spartan-forever-{version}-windows-x64.zip', f'Spartan-forever-{version}-windows-x64.zip.sha256']
    import zipfile
    with zipfile.ZipFile(tmp_path / f'Spartan-forever-{version}-windows-x64.zip') as z:
        noms = z.namelist()
        assert {'Spartan-forever/recomplauncher.json', 'Spartan-forever/Spartan-PC/outils/preparer.ps1'} <= set(noms) and not [n for n in noms if '/tests/' in n or '/.github/' in n or '/appimage/' in n]
        for sh in ('setup.sh', 'Spartan-PC/Spartan.sh'): assert z.getinfo('Spartan-forever/' + sh).external_attr >> 16 & 0o111


# ---- setup --prepare : les vrais setup, preparer et installer ; la construction et les textures sont imitées, et notent leurs appels
FAUX_CONSTRUIRE_SH = '''#!/bin/bash
echo "construire|$*" >> "$NOTES"; echo "== 1/4 outils"; [ -z "$ECHOUE" ] || { echo "erreur simulée"; exit 7; }
t="$2"; mkdir -p "$t"/resultat/{linux,windows}; echo "programme $SORTE" | tee "$t/resultat/linux/ps2run" > "$t/resultat/windows/ps2run.exe"; chmod +x "$t/resultat/linux/ps2run"
echo "== 3/4 jeu"; "$(dirname "$0")/noter-version.sh" "$t/resultat" essai
exit 0
image=localhost/essai:1
'''
FAUX_TEXTURES_SH = '''#!/bin/bash
echo "textures|$*" >> "$NOTES"; mkdir -p "$2"/{png,boutons-xbox}; echo "== 2/4 agrandissement (journaux : $2/*.log)"; echo "   35%, encore 9 minutes environ"; [ -z "$ECHOUE" ] || exit 7
mkdir -p "$2/textures"; echo a > "$2/textures/a.dds"; ln "$2/textures/a.dds" "$2/textures/b.dds"; echo p > "$2/png/a b.png"; echo x > "$2/boutons-xbox/x.dds"
'''
FAUX_CONSTRUIRE_PS1 = '''param([string]$Iso, [string]$Travail)
"construire|$Iso|$Travail" | Out-File -Append -Encoding utf8 $env:NOTES; Write-Host '== 1/3 outils'; if ($env:ECHOUE) { Write-Host 'erreur simulee'; exit 7 }
[void](New-Item -ItemType Directory -Force "$Travail\\resultat\\windows"); $lignes = @('version essai', 'commit essai', 'kit essai')
foreach ($p in 'windows/ps2run.exe', 'Spartan.exe') {
  Set-Content -LiteralPath "$Travail\\resultat\\$p" "programme $env:SORTE"; $lignes += "$((Get-FileHash -LiteralPath "$Travail\\resultat\\$p").Hash.ToLower())  $p" }
[IO.File]::WriteAllText("$Travail\\resultat\\version.txt", ($lignes -join "`n") + "`n"); Write-Host '== 3/3 jeu'; exit 0
'''
FAUX_TEXTURES_PS1 = '''param([string]$Iso, [string]$Travail)
"textures|$Iso|$Travail" | Out-File -Append -Encoding utf8 $env:NOTES; foreach ($d in 'png', 'boutons-xbox') { [void](New-Item -ItemType Directory -Force "$Travail\\$d") }
Write-Host "== 2/4 agrandissement (journaux : $Travail\\*.log)"; Write-Host '   35%, encore 9 minutes environ'; if ($env:ECHOUE) { exit 7 }
[void](New-Item -ItemType Directory -Force "$Travail\\textures"); Set-Content "$Travail\\textures\\a.dds" a; [void](New-Item -ItemType HardLink -Path "$Travail\\textures\\b.dds" -Value "$Travail\\textures\\a.dds")
Set-Content "$Travail\\png\\a b.png" p; Set-Content "$Travail\\boutons-xbox\\x.dds" x; exit 0
'''
# les images déjà là : la base d'Ubuntu, que le joueur avait, et celle de la construction dès qu'elle est faite
FAUX_PODMAN = '#!/bin/bash\necho "podman|$*" >> "$NOTES"\n[ "$1 $2" != "image exists" ] || [[ $3 == *ubuntu:24.04 ]]\n'


@pytest.fixture
def lanceur(tmp_path):
    """RecompLauncher, en plus petit : le jeu installé dans un dossier au nom difficile, et l'étape lancée comme lui"""
    ici, maison = tmp_path / "l'été & moi" / 'Recomp Library' / 'spartan', tmp_path / 'maison'
    outils = ici / 'Spartan-PC' / 'outils'
    shutil.copytree(OUTILS, outils, ignore=shutil.ignore_patterns('__pycache__', 'textures'))
    for f in ('Spartan.sh', 'Spartan.cmd', 'VERSION'): shutil.copy(os.path.join(JEU, f), ici / 'Spartan-PC')
    for f in ('setup.sh', 'setup.cmd'): shutil.copy(os.path.join(RACINE, f), ici)
    for nom, sh, ps1 in (('construire', FAUX_CONSTRUIRE_SH, FAUX_CONSTRUIRE_PS1), ('textures', FAUX_TEXTURES_SH, FAUX_TEXTURES_PS1)):
        (outils / f'{nom}.sh').write_text(sh, encoding='utf-8')
        (outils / f'{nom}.ps1').write_text(ps1, encoding='utf-8')
    (tmp_path / 'bin').mkdir()
    (tmp_path / 'bin' / 'podman').write_text(FAUX_PODMAN)
    (tmp_path / 'bin' / 'podman').chmod(0o755)
    maison.mkdir()
    (tmp_path / 'mon disque & le vôtre.iso').write_bytes(DISQUE_EUROPEEN)

    class Lanceur:
        dossier, donnees, disque = ici, ici / 'recompdata', tmp_path / 'mon disque & le vôtre.iso'
        programme = ici / 'recompdata' / ('windows/ps2run.exe' if WINDOWS else 'linux/ps2run')
        notes = tmp_path / 'notes.txt'

        @staticmethod
        def prepare(*options, **env):
            e = FICHE['prepare']
            programme = ici / e['program'][1 if WINDOWS else 2]
            mots = [m.replace('{input:game}', str(Lanceur.disque)) for m in e['args']] + list(options)
            Lanceur.donnees.mkdir(exist_ok=True)
            propre = {k: v for k, v in os.environ.items() if k.upper() not in ('NODEFAULTCURRENTDIRECTORYINEXEPATH', 'XDG_DATA_HOME')}
            propre.update({'NOTES': str(Lanceur.notes), 'ECHOUE': '', 'SORTE': 'un', 'RECOMPLAUNCHER': '1', 'RECOMPLAUNCHER_DATA': str(Lanceur.donnees), 'LANGUE': 'en', **env})
            if not WINDOWS: propre.update(HOME=str(maison), PATH=f'{tmp_path / "bin"}:{os.environ["PATH"]}')
            # sous Windows, comme Rust lance un .cmd : tout entre guillemets, et une paire de plus, sans laquelle cmd couperait les chemins au premier « & »
            commande = 'cmd.exe /e:ON /v:OFF /d /c "' + ' '.join(f'"{m}"' for m in (programme, *mots)) + '"' if WINDOWS else [str(programme), *mots]
            r = subprocess.run(commande, cwd=programme.parent, env=propre, capture_output=True, encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL, timeout=120)
            r.avance = [(float(x.split(' ', 2)[1]), x.split(' ', 2)[2]) for x in r.stdout.splitlines() if x.startswith('progress ')]
            return r

        @staticmethod
        def appels(nom='construire'):
            if not Lanceur.notes.exists(): return 0
            return sum(x.lstrip('\ufeff').startswith(nom + '|') for x in Lanceur.notes.read_text(encoding='utf-8-sig').splitlines())

        @staticmethod
        def fichiers(): return {f for f in ici.rglob('*') if Lanceur.donnees not in f.parents and f != Lanceur.donnees} | set(maison.rglob('*'))
    return Lanceur


def test_premiere_fois(lanceur):
    """le jeu est construit dans le dossier de RecompLauncher, et nulle part ailleurs : ni dans l'archive, ni dans le dossier personnel"""
    avant = lanceur.fichiers()
    r = lanceur.prepare()
    assert r.returncode == 0, r.stdout + r.stderr
    parts = [p for p, _ in r.avance]
    assert parts == sorted(parts) and parts[0] == .01 and parts[-1] == 1 and any(.02 < p < .97 for p in parts), r.stdout
    assert lanceur.programme.read_text().strip() == 'programme un' and 'renderer = pcsx2' in (lanceur.donnees / 'partie' / 'keys.ini').read_text()
    for d in FICHE['prepare']['done']: assert os.path.isfile(d.replace('{data}', str(lanceur.donnees)))
    assert lanceur.fichiers() == avant


def test_deja_construit(lanceur):
    """après une mise à jour qui ne change rien au programme : un seul nombre avant la fin, sans quoi RecompLauncher ouvrirait une fenêtre"""
    assert lanceur.prepare().returncode == 0
    r = lanceur.prepare()
    assert r.returncode == 0 and r.avance == [(.01, 'Checking'), (1, 'Already built')] and lanceur.appels() == 1, r.stdout


@pytest.mark.parametrize('quoi', ['outils', 'disque', 'programme'])
def test_ce_qui_change_est_reconstruit(lanceur, quoi):
    assert lanceur.prepare().returncode == 0
    reglages = lanceur.donnees / 'partie' / 'keys.ini'
    reglages.write_text(reglages.read_text().replace('scale = 4\n', 'scale = 8\n').replace('l3          = X\n', 'l3          = P\n'))
    avant = reglages.read_text()
    if quoi == 'outils': (lanceur.dossier / 'Spartan-PC' / 'outils' / 'corrections' / 'sols-nets.patch').write_text('une autre version')
    if quoi == 'disque': os.utime(lanceur.disque, (1, 1))
    if quoi == 'programme': lanceur.programme.unlink()    # un antivirus, par exemple
    assert lanceur.prepare(SORTE='deux').returncode == 0 and lanceur.appels() == 2
    assert lanceur.programme.read_text().strip() == 'programme deux' and reglages.read_text() == avant and 'scale = 8\n' in avant


def test_reglages_ecrits_par_recomplauncher_avant_l_installation(lanceur):
    """il crée keys.ini dès que le joueur choisit son disque, avec ses seuls réglages : sans les autres lignes, rien n'expliquerait les touches"""
    (lanceur.donnees / 'partie').mkdir(parents=True)
    (lanceur.donnees / 'partie' / 'keys.ini').write_text('renderer=pcsx2\nscale=6\nwidescreen = off\ndouble_rate=on\nnouveau=oui\n')
    assert lanceur.prepare().returncode == 0
    lignes = (lanceur.donnees / 'partie' / 'keys.ini').read_text().splitlines()
    assert {'renderer = pcsx2', 'scale = 6', 'widescreen = off', 'double_rate = on', 'nouveau = oui', 'mouse_stick = camera'} <= set(lignes)
    assert lignes[0].startswith('# keys.ini') and 'scale = 4' not in lignes and '# double_rate = on' not in lignes


def test_un_echec_se_dit_et_recommence(lanceur):
    r = lanceur.prepare(ECHOUE='1')
    assert r.returncode != 0 and 'erreur simul' in r.stdout and not (lanceur.donnees / 'construit.txt').exists()
    assert lanceur.prepare().returncode == 0 and lanceur.appels() == 2


def test_mauvais_disque(lanceur):
    """la ligne qui rouvre le choix du disque, et la raison en dernier"""
    lanceur.disque.write_bytes(AUTRE_DISQUE)
    r = lanceur.prepare()
    assert r.returncode == 1 and 'wrong-input game This is not an image of the European game' in r.stdout and lanceur.appels() == 0


def test_textures_cochees_puis_decochees(lanceur):
    """décochées, celles d'ici s'en vont ; ce que le joueur a changé ou ajouté reste, et passe devant quand il les recoche"""
    r = lanceur.prepare('--textures')
    assert r.returncode == 0 and [t for _, t in r.avance[-3:-1]] == ['agrandissement', '35%, encore 9 minutes environ'] and r.avance[-2][0] == .48, r.stdout + r.stderr
    pack = lanceur.donnees / 'textures'
    assert {f.name for f in pack.iterdir()} == {'a.dds', 'b.dds'} and (lanceur.donnees / 'textures-png' / 'a b.png').exists() and (lanceur.donnees / 'boutons-xbox' / 'x.dds').exists()
    assert not (lanceur.donnees / 'cache' / 'textures-x4').exists()
    assert lanceur.prepare('--textures').avance[-1] == (1, 'Already built') and lanceur.appels('textures') == 1
    (pack / 'a.dds').unlink()
    (pack / 'a.dds').write_text('à moi')
    (pack / 'c.png').write_text('à moi aussi')
    assert lanceur.prepare().avance[-1] == (1, 'Already built') and lanceur.appels() == 1
    assert {f.name for f in pack.iterdir()} == {'a.dds', 'c.png'} and not (lanceur.donnees / 'textures-png').exists() and not (lanceur.donnees / 'boutons-xbox').exists()
    assert lanceur.prepare('--textures').returncode == 0 and lanceur.appels('textures') == 2
    assert [(pack / f).read_text().strip() for f in ('a.dds', 'b.dds', 'c.png')] == ['à moi', 'a', 'à moi aussi']


def test_textures_echouees_le_jeu_reste_construit(lanceur):
    construire = lanceur.dossier / 'Spartan-PC' / 'outils' / ('construire.ps1' if WINDOWS else 'construire.sh')
    construire.write_text(construire.read_text(encoding='utf-8').replace('ECHOUE', 'AUTRE'), encoding='utf-8')
    r = lanceur.prepare('--textures', ECHOUE='1')
    assert r.returncode == 1 and 'The game is built, but not its textures' in (r.stdout + r.stderr).strip().splitlines()[-1] and (lanceur.donnees / 'construit.txt').exists()
    assert lanceur.prepare('--textures').returncode == 0 and lanceur.appels() == 1 and (lanceur.donnees / 'textures' / 'a.dds').exists()


@pytest.mark.skipif(WINDOWS, reason='conteneur de Linux')
def test_le_conteneur_ne_laisse_rien(lanceur):
    """son image va hors du dossier du jeu, où RecompLauncher ne l'effacerait jamais. Celles que le joueur avait déjà restent"""
    for echoue in ('1', ''):
        lanceur.prepare(ECHOUE=echoue)
        effacees = [x for x in lanceur.notes.read_text().splitlines() if x.startswith('podman|rmi')]
        assert effacees == ['podman|rmi localhost/essai:1'] and not (lanceur.donnees / 'cache' / '.images').exists()
        lanceur.notes.write_text('')
