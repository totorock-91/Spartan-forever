"""construire.sh avec un faux kit et un faux podman : la vraie construction demande le disque."""
import os
import re
import shutil
import subprocess

import pytest
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, JEU, OUTILS

pytestmark = pytest.mark.skipif(os.name == 'nt', reason='la construction se fait sous Linux')

# il fait ce que chaque étape laisse dans les sources, sauf pour la commande qui contient $ECHOUE
FAUX_PODMAN = '''#!/bin/bash
[ "$1" = image ] && exit 0
[ ! -e /proc/$$/fd/9 ] || { echo "le verrou est resté ouvert"; exit 1; }
tout="$*"    # la commande vient après « nice » : avant, il y a des chemins, où $ECHOUE pourrait se trouver aussi
if [ -n "$ECHOUE" ]; then case "${tout##* nice -n 15 }" in *"$ECHOUE"*) echo "erreur simulée : disque plein"; exit 125 ;; esac; fi
for mot in "$@"; do case "$mot" in *:/work) sources="${mot%:/work}" ;; esac; done
mkdir -p "$sources"/build/{native,win}-spartan "$sources/third_party/llvm-mingw"
echo linux > "$sources/build/native-spartan/ps2run"; echo windows > "$sources/build/win-spartan/ps2run.exe"
echo "fait : $*"
if [ -n "$SANS_MOTEUR" ]; then    # ce que dit port.sh quand il se contente de l'ancien moteur d'affichage
  mkdir -p "$sources/build/renderer-native-1"; echo "erreur de compilation simulée" > "$sources/build/renderer-native-1/failed.log"
  echo "renderer: the new graphics could not be built on this PC, so the game is built with the classic graphics only"
fi
'''
FAUX_MD5SUM = '#!/bin/sh\ncat > /dev/null; echo "${MD5:-491931ef831f87bb22cceef3aca14871}  -"\n'    # celui du vrai disque


@pytest.fixture
def construit(tmp_path):
    """construit(echoue) : construire.sh depuis un dossier au nom difficile ; rend ce qu'il a dit et son dossier de travail"""
    def git(*mots):
        return subprocess.run(['git', '-C', str(kit), '-c', 'user.name=test', '-c', 'user.email=test@example.invalid', *mots],
                              check=True, capture_output=True, encoding='utf-8').stdout.strip()
    kit, jeu, travail, faux = tmp_path / 'kit', tmp_path / "l'été & moi" / 'Spartan PC', tmp_path / 'mon travail', tmp_path / 'bin'
    kit.mkdir()
    faux.mkdir()
    git('init', '-q', '-b', 'main')
    (kit / 'a.txt').write_text('un\n')
    git('add', '.')
    git('commit', '-q', '-m', 'kit')
    (jeu / 'outils' / 'corrections').mkdir(parents=True)
    (jeu / 'outils' / 'corrections' / 'a.patch').write_text('--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-un\n+deux\n')
    shutil.copy(os.path.join(JEU, 'VERSION'), jeu)
    for nom in ('construire.sh', 'langue.sh', 'sources-kit.sh', 'noter-version.sh', 'entries.txt', 'pas-de-temps.pnach'):
        shutil.copy(os.path.join(OUTILS, nom), jeu / 'outils')
    for nom in ('programmes-vu.py', 'entetes-windows.py'):    # ils lisent le vrai disque et le vrai compilateur
        (jeu / 'outils' / nom).write_text('')
    script = jeu / 'outils' / 'construire.sh'
    texte, n = re.subn(r'^depot=.*$', f'depot={kit}; version={git("rev-parse", "HEAD")}', script.read_text(encoding='utf-8'), flags=re.M)
    assert n == 1
    script.write_text(texte, encoding='utf-8')
    for nom, contenu in (('podman', FAUX_PODMAN), ('md5sum', FAUX_MD5SUM)):
        (faux / nom).write_text(contenu)
        (faux / nom).chmod(0o755)
    (tmp_path / 'jeu.iso').write_bytes(DISQUE_EUROPEEN)
    (tmp_path / 'autre.iso').write_bytes(AUTRE_DISQUE)

    def lance(echoue='', disque='jeu.iso', **env):
        # comme preparer.sh, qui ouvre le verrou avant : podman ne doit pas l'hériter, il le garderait ouvert dans un programme à lui
        ouvre = ['bash', '-c', 'exec 9> "$VERROU"; "$@"', '-'] if 'VERROU' in env else []
        r = subprocess.run([*ouvre, str(script), str(tmp_path / disque), str(travail)], capture_output=True, encoding='utf-8',
                           env={**os.environ, 'PATH': f'{faux}:{os.environ["PATH"]}', 'ECHOUE': echoue, **env})
        return r, travail
    return lance


@pytest.mark.parametrize('echoue, journal', [
    ('setup.sh', '1-outils.log'), ('port.sh', '2-linux.log'), ('fetch_win_cross.sh', '3-windows-outils.log'), ('cmake', '4-windows.log'), ('ninja', '4-windows.log')])
def test_un_echec_s_explique(construit, echoue, journal):
    """avant, le script s'arrêtait sans un mot, et rien ne disait où chercher"""
    r, travail = construit(echoue)
    assert r.returncode == 125
    assert 'erreur simulée : disque plein' in r.stderr and f'Tout est dans {travail / journal}' in r.stderr
    assert not (travail / 'resultat' / 'version.txt').exists()


def test_construction_entiere_apres_un_echec(construit):
    construit('ninja')
    r, travail = construit()
    assert r.returncode == 0 and r.stderr == '', r.stderr
    assert (travail / 'resultat' / 'linux' / 'ps2run').read_text() == 'linux\n'
    assert (travail / 'resultat' / 'windows' / 'ps2run.exe').read_text() == 'windows\n'
    assert 'windows/ps2run.exe' in (travail / 'resultat' / 'version.txt').read_text()
    assert 'erreur simulée' not in (travail / '4-windows.log').read_text(encoding='utf-8')    # les journaux repartent de zéro
    assert '--pnach games/spartan/pas-de-temps.pnach' in (travail / '2-linux.log').read_text(encoding='utf-8') and (travail / 'linux/games/spartan/pas-de-temps.pnach').exists()
    assert '-static-libstdc++' in (travail / '2-linux.log').read_text(encoding='utf-8')    # sans cela, le programme ne démarre que sur un Linux aussi récent que le conteneur


def test_le_conteneur_surveille_le_verrou(construit, tmp_path):
    """RecompLauncher tue l'étape d'un coup : sans cela, le conteneur continuait seul, et l'essai suivant écrivait en même temps que lui"""
    r, travail = construit(VERROU=str(tmp_path / 'verrou'))
    assert r.returncode == 0, r.stdout + r.stderr
    journal = (travail / '2-linux.log').read_text(encoding='utf-8')
    assert f'-v {tmp_path}/verrou:/verrou' in journal and 'flock /verrou' in journal and ' nice -n 15 env LDFLAGS' in journal
    assert 'verrou' not in (construit()[1] / '2-linux.log').read_text(encoding='utf-8')    # sans RecompLauncher, rien ne change


def test_dossier_de_travail_d_un_autre_conteneur(construit):
    """les réglages de CMake nomment les outils du conteneur qui les a faits : avec un autre, la construction s'arrêtait"""
    _, travail = construit()
    vieux = travail / 'windows' / 'build' / 'win-spartan' / 'CMakeCache.txt'
    vieux.write_text('garde')
    assert construit()[0].returncode == 0 and vieux.exists()    # le même conteneur : ce qui est compilé reste, la construction suivante est rapide
    (travail / 'conteneur.txt').write_text('localhost/spartan-dev:f45\n')
    assert construit()[0].returncode == 0 and not vieux.exists()


def test_autre_edition_refusee_avant_tout_telechargement(construit):
    r, travail = construit(disque='autre.iso')
    assert r.returncode == 1 and "« autre.iso » n'est pas l'image du jeu européen (SLES-53393)" in r.stderr and not travail.exists()


def test_sans_le_moteur_d_affichage_rien_n_est_livre(construit):
    """le kit se contente alors de l'ancien : le jeu marcherait, avec une moins bonne image, et rien ne le dirait"""
    r, travail = construit(SANS_MOTEUR='1')
    assert r.returncode == 1 and 'erreur de compilation simulée' in r.stderr and "le moteur d'affichage ne se compile pas" in r.stderr
    assert not (travail / 'resultat' / 'version.txt').exists()


def test_copie_du_disque_abimee_signalee(construit):
    r, travail = construit(MD5='d41d8cd98f00b204e9800998ecf8427e')
    assert r.returncode == 0 and "« jeu.iso » n'est pas la copie connue de ce disque" in r.stderr and (travail / 'resultat' / 'version.txt').exists()
