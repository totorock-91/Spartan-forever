"""setup.sh et setup.cmd, avec de faux scripts qui notent comment ils sont lancés : la vraie construction est essayée par test_construction_reelle.py."""
import os
import shutil
import subprocess
import time

import pytest
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, JEU, OUTILS, RACINE

WINDOWS = os.name == 'nt'
linux = pytest.mark.skipif(WINDOWS, reason='setup de Linux')
windows = pytest.mark.skipif(not WINDOWS, reason='setup de Windows')

# chacun note son nom et ses mots ; construire échoue si ECHOUE le demande, et textures laisse son dossier, comme le vrai
FAUX_SH = '''#!/bin/bash
printf '%s' "$(basename "$0")" >> "$NOTES"; printf '|%s' "$@" >> "$NOTES"; echo >> "$NOTES"
case "$(basename "$0")" in construire.sh) [ -z "$ECHOUE" ] || exit 7 ;; textures.sh) mkdir -p "$2/textures" ;; esac
'''
FAUX_PS1 = '''
"$($MyInvocation.MyCommand.Name)|$($args -join '|')" | Out-File -Append -Encoding utf8 $env:NOTES
if ($MyInvocation.MyCommand.Name -eq 'construire.ps1' -and $env:ECHOUE) { exit 7 }
if ($MyInvocation.MyCommand.Name -eq 'textures.ps1') { [void](New-Item -ItemType Directory -Force "$($args[1])\\textures") }
exit 0
'''


@pytest.fixture
def projet(tmp_path):
    """un projet au nom difficile, sans image du disque ; lance(mots) rend le résultat, et les appels notés"""
    ici = tmp_path / "l'été & moi" / 'Spartan-forever'
    outils = ici / 'Spartan-PC' / 'outils'
    outils.mkdir(parents=True)
    shutil.copy(os.path.join(RACINE, 'setup.cmd' if WINDOWS else 'setup.sh'), ici)
    shutil.copy(os.path.join(JEU, 'VERSION'), ici / 'Spartan-PC')
    shutil.copy(os.path.join(OUTILS, 'setup.ps1' if WINDOWS else 'langue.sh'), outils)
    for nom in ('construire', 'installer', 'textures') if WINDOWS else ('construire', 'installer', 'textures', 'lanceur-kde'):
        script = outils / (nom + ('.ps1' if WINDOWS else '.sh'))
        script.write_text(FAUX_PS1 if WINDOWS else FAUX_SH)
        script.chmod(0o755)

    class Projet:
        dossier, jeu, travail, notes = ici, ici / 'Spartan-PC', ici / 'travail', tmp_path / 'notes.txt'

        @staticmethod
        def env(**plus):
            propre = {k: v for k, v in os.environ.items() if k.upper() not in ('DISPLAY', 'WAYLAND_DISPLAY', 'NODEFAULTCURRENTDIRECTORYINEXEPATH')}
            return {**propre, 'NOTES': str(Projet.notes), 'ECHOUE': '', 'SPARTAN_SANS_PAUSE': '1', **plus}

        @staticmethod
        def lance(*mots, **env):
            # sous Windows, le chemin de ces essais est trop long : setup.cmd prendrait un dossier de travail à la racine du disque
            commande = ['cmd', '/d', '/c', 'setup.cmd', '-Work', str(ici / 'travail')] if WINDOWS else [str(ici / 'setup.sh')]
            return subprocess.run([*commande, *map(str, mots)], cwd=ici, env=Projet.env(**env), capture_output=True, encoding='oem' if WINDOWS else 'utf-8',
                                  stdin=subprocess.DEVNULL, timeout=120)

        @staticmethod
        def appels():
            return [ligne.split('|') for ligne in Projet.notes.read_text(encoding='utf-8-sig').replace('\ufeff', '').splitlines()] if Projet.notes.exists() else []
    return Projet


OUI, SANS = ('-Yes', '-NoTextures') if WINDOWS else ('--yes', '--no-textures')


def noms(projet): return [a[0].rpartition('.')[0] for a in projet.appels()]


def test_tout_d_un_coup(projet):
    """sans une question : le programme, sa mise en place, puis les textures"""
    (projet.dossier.parent / 'Autre.iso').write_bytes(AUTRE_DISQUE)
    (projet.dossier.parent / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    r = projet.lance(OUI)
    assert r.returncode == 0, r.stdout + r.stderr
    attendus = ['construire', 'textures', 'installer'] if WINDOWS else ['construire', 'installer', 'lanceur-kde', 'textures', 'installer']
    assert noms(projet) == attendus, r.stdout + r.stderr
    premier = projet.appels()[0]
    assert os.path.samefile(premier[1], projet.dossier.parent / 'Spartan.iso') and os.path.samefile(premier[2], projet.travail)
    assert projet.travail.exists() and "C'est pr" in r.stdout    # sans l'accent, que la console de Windows écrit à sa façon ; sans question, rien n'est effacé
    assert any(f.suffix == '.iso' for f in [*projet.dossier.iterdir(), *projet.jeu.iterdir()])    # le lanceur ne cherche pas si haut : l'image est reliée


def test_sans_textures(projet):
    (projet.dossier / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    assert projet.lance(OUI, SANS).returncode == 0
    assert 'textures' not in noms(projet) and [f.name for f in projet.jeu.glob('*.iso')] == []    # l'image est déjà à côté : rien à relier


def test_les_textures_du_joueur_restent(projet):
    (projet.dossier / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    (projet.jeu / 'textures').mkdir()
    assert projet.lance(OUI).returncode == 0 and 'textures' not in noms(projet)


def test_image_rangee_ailleurs(projet, tmp_path):
    """reliée là où le lanceur la trouve, avec un nom en .iso, et jamais par-dessus une autre édition du même nom"""
    (tmp_path / 'JEU.IMG').write_bytes(DISQUE_EUROPEEN)
    for d in (projet.dossier, projet.jeu): (d / 'JEU.iso').write_bytes(AUTRE_DISQUE)
    assert projet.lance(tmp_path / 'JEU.IMG', OUI, SANS).returncode == 0
    assert (projet.dossier / 'JEU.iso').read_bytes() == (projet.jeu / 'JEU.iso').read_bytes() == AUTRE_DISQUE
    assert [f.read_bytes() for d in (projet.dossier, projet.jeu) for f in d.glob('JEU (SLES-53393).iso')] == [DISQUE_EUROPEEN]


@linux
def test_image_en_majuscules(projet):
    (projet.dossier / 'JEU.ISO').write_bytes(DISQUE_EUROPEEN)
    assert projet.lance(OUI, SANS).returncode == 0 and (projet.jeu / 'JEU.iso').read_bytes() == DISQUE_EUROPEEN


def test_autre_edition_refusee(projet, tmp_path):
    (tmp_path / 'autre.iso').write_bytes(AUTRE_DISQUE)
    r = projet.lance(tmp_path / 'autre.iso', OUI)
    assert r.returncode == 1 and "n'est pas l'image du jeu europ" in r.stdout + r.stderr and projet.appels() == []


def test_image_absente(projet):
    r = projet.lance(OUI)
    assert r.returncode == 1 and 'Image du disque introuvable' in r.stdout + r.stderr and projet.appels() == []


def test_en_anglais(projet):
    r = projet.lance(OUI, LANGUE='en')
    assert r.returncode == 1 and 'Disc image not found' in r.stdout + r.stderr


def test_un_echec_arrete_tout(projet):
    (projet.dossier / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    r = projet.lance(OUI, ECHOUE='1')
    assert r.returncode != 0 and noms(projet) == ['construire'] and "C'est pr" not in r.stdout


@linux
def test_zip_sans_droits_d_execution(projet):
    (projet.dossier / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    for f in [projet.dossier / 'setup.sh', *(projet.jeu / 'outils').iterdir()]: f.chmod(0o644)
    r = subprocess.run(['bash', 'setup.sh', '--yes'], cwd=projet.dossier, env=projet.env(), capture_output=True, encoding='utf-8', stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and noms(projet)[0] == 'construire', r.stderr


@linux
def test_outil_manquant(projet, tmp_path):
    """dit lequel, et la commande qui l'installe"""
    vide = tmp_path / 'bin'
    vide.mkdir()
    for nom in ('bash', 'readlink', 'dirname', 'cat', 'uname', 'grep', 'sed', 'cut', 'git', 'python3', 'curl'):
        (vide / nom).symlink_to(shutil.which(nom))
    r = projet.lance(OUI, PATH=str(vide))
    assert r.returncode == 1 and 'Il manque : podman.' in r.stderr and projet.appels() == []


def repond(projet, reponses, *mots):
    """setup.sh dans un vrai terminal, où chaque question reçoit la réponse suivante ; rend son code et ce qu'il a affiché"""
    import pty
    lecture, ecriture = pty.openpty()
    p = subprocess.Popen([str(projet.dossier / 'setup.sh'), *map(str, mots)], cwd=projet.dossier, env=projet.env(), stdin=ecriture, stdout=ecriture, stderr=ecriture)
    os.close(ecriture)
    dit, reponses, fin = b'', list(reponses), time.monotonic() + 60
    while time.monotonic() < fin:
        try: morceau = os.read(lecture, 4096)
        except OSError: break    # le programme est fini
        dit += morceau
        if dit.rstrip().endswith((b'[O/n]', b'[o/N]')) and reponses: os.write(lecture, (reponses.pop(0) + '\n').encode())
    os.close(lecture)
    assert reponses == [], dit.decode()
    return p.wait(10), dit.decode()


@linux
@pytest.mark.parametrize('efface', [True, False])
def test_les_questions(projet, tmp_path, monkeypatch, efface):
    """non aux textures, puis les outils de construction : le dossier de travail, que setup.sh a créé, et l'image du conteneur, 1,8 Go que rien d'autre ne nomme"""
    (projet.dossier / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    with open(projet.jeu / 'outils' / 'construire.sh', 'a') as f: f.write('image=localhost/essai:1\n')
    (tmp_path / 'bin').mkdir()
    (tmp_path / 'bin' / 'podman').write_text(f'#!/bin/sh\necho "$*" >> "{tmp_path}/podman.txt"\n[ "$1" = image ] && echo 1830000000\nexit 0\n')
    (tmp_path / 'bin' / 'podman').chmod(0o755)
    monkeypatch.setenv('PATH', f'{tmp_path / "bin"}:{os.environ["PATH"]}')
    code, dit = repond(projet, ['n', 'o' if efface else ''])
    assert code == 0 and noms(projet) == ['construire', 'installer', 'lanceur-kde'] and 'environ 2 Go' in dit, dit
    assert projet.travail.exists() != efface and ('rmi localhost/essai:1' in (tmp_path / 'podman.txt').read_text()) == efface


@linux
def test_un_dossier_deja_la_n_est_jamais_efface(projet, tmp_path):
    (projet.dossier / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    (tmp_path / 'mes affaires').mkdir()
    (tmp_path / 'mes affaires' / 'photo.txt').write_text('à garder')
    code, dit = repond(projet, [''], '--work', tmp_path / 'mes affaires')    # une seule question : les textures
    assert code == 0 and 'Effacer' not in dit and (tmp_path / 'mes affaires' / 'photo.txt').exists() and 'textures' in noms(projet), dit


@windows
def test_zip_pas_extrait(projet):
    """lancé depuis la fenêtre du fichier ZIP, Windows n'extrait que setup.cmd"""
    shutil.rmtree(projet.jeu)
    r = projet.lance(OUI)
    assert r.returncode == 1 and 'Extract the whole ZIP file first' in r.stdout
