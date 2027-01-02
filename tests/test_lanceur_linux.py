"""Spartan.sh, avec un faux programme qui dit comment il a été lancé."""
import json
import os
import shutil
import signal
import subprocess
import sys
import time

import pytest
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, JEU

pytestmark = pytest.mark.skipif(os.name == 'nt', reason='lanceur de Linux')

FAUX_PROGRAMME = f'''#!{sys.executable}
import json, os, signal, sys, time
print(json.dumps({{'mots': sys.argv[1:], 'env': {{k: v for k, v in os.environ.items() if k.startswith(('PS2_', 'SDL_APP'))}}}}), flush=True)
fin = os.environ.get('FIN', '0')
if fin == 'attend':    # comme le vrai : à l'arrêt, il finit d'écrire la carte mémoire
    signal.signal(signal.SIGTERM, lambda *_: (time.sleep(.2), open('sauvegarde.txt', 'w').close(), os._exit(1)))
    time.sleep(20)
if fin == 'plante':
    os.kill(os.getpid(), signal.SIGSEGV)
sys.exit(int(fin))
'''


@pytest.fixture
def jeu(tmp_path):
    """un dossier de jeu au nom difficile, et de quoi le lancer"""
    ici = tmp_path / "l'été %u" / 'Spartan PC'
    for d in ('linux', 'partie', 'textures', 'boutons-xbox', 'outils'):
        (ici / d).mkdir(parents=True)
    shutil.copy(os.path.join(JEU, 'Spartan.sh'), ici)
    shutil.copy(os.path.join(JEU, 'outils', 'keys-depart.ini'), ici / 'outils')
    (ici / 'linux' / 'ps2run').write_text(FAUX_PROGRAMME)
    (ici / 'linux' / 'ps2run').chmod(0o755)
    (ici.parent / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)
    faux = tmp_path / 'bin'
    faux.mkdir()
    (faux / 'kdialog').write_text(f'#!/bin/sh\necho "$4" > "{tmp_path}/fenetre.txt"\n')
    (faux / 'ldd').write_text('#!/bin/sh\n')
    (faux / 'ldconfig').write_text('#!/bin/sh\necho "libshaderc_shared.so.1 (libc6,x86-64) => /usr/lib64/libshaderc_shared.so.1"\n')
    for f in faux.iterdir():
        f.chmod(0o755)

    class Jeu:
        dossier = ici
        fenetre = tmp_path / 'fenetre.txt'
        faux_programmes = faux

        @staticmethod
        def lance(*mots, **env):
            propre = {k: v for k, v in os.environ.items() if not k.startswith(('PS2_', 'BOUTONS', 'SDL_'))}
            r = subprocess.run([str(ici / 'Spartan.sh'), *mots], capture_output=True, encoding='utf-8',
                               env={**propre, 'PATH': f'{faux}:{os.environ["PATH"]}', 'DISPLAY': ':99', **env})
            r.lance = json.loads(r.stdout) if r.stdout.startswith('{') else None
            return r

        @staticmethod
        def valeur(r, option):
            return r.lance['mots'][r.lance['mots'].index(option) + 1]
    return Jeu


def test_lancement(jeu):
    r = jeu.lance('--fullscreen')
    assert r.returncode == 0 and r.stderr == ''
    assert os.path.samefile(jeu.valeur(r, '--disc'), jeu.dossier.parent / 'Spartan.iso')
    assert r.lance['mots'][-1] == '--fullscreen'
    assert jeu.valeur(r, '--memcard') == str(jeu.dossier / 'partie' / 'spartan.ps2')
    assert r.lance['env']['PS2_TEX_PACK'] == str(jeu.dossier / 'textures') and r.lance['env']['PS2_TEX_BUTTONS'] == str(jeu.dossier / 'boutons-xbox')
    assert r.lance['env']['PS2_GS_FIXES'] == 'mipmap=0,trilinearFiltering=2,anisotropy=16'
    assert r.lance['env']['SDL_APP_ID'] == 'spartan-forever'    # le nom du lanceur KDE, pour l'icône de la fenêtre
    assert jeu.valeur(r, '--widescreen-patches') == str(jeu.dossier / 'outils' / '16-9.txt')


@pytest.mark.parametrize('choix', ['', 'playstation', 'Xbox'])
def test_boutons_choisis_par_le_joueur(jeu, choix):
    """le programme reconnaît la manette ; BOUTONS passe avant elle"""
    assert jeu.lance(BOUTONS=choix).lance['env']['PS2_BUTTONS'] == choix


@pytest.mark.parametrize('fin, code', [('7', 7), ('plante', 139)])
def test_le_jeu_s_arrete_sur_une_erreur(jeu, fin, code):
    """avant, depuis le menu ou Steam, la fenêtre disparaissait sans un mot"""
    r = jeu.lance(FIN=fin)
    assert r.returncode == code and f"s'est arrêté sur une erreur ({code})" in jeu.fenetre.read_text()


@pytest.mark.parametrize('envoi', [signal.SIGTERM, signal.SIGINT])
def test_steam_ou_ctrl_c_arretent_aussi_le_jeu(jeu, envoi, tmp_path):
    env = {**os.environ, 'PATH': f'{jeu.faux_programmes}:{os.environ["PATH"]}', 'DISPLAY': ':99', 'FIN': 'attend'}
    p = subprocess.Popen([str(jeu.dossier / 'Spartan.sh')], stdout=subprocess.PIPE, env=env, cwd=tmp_path, preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
    p.stdout.readline()    # le jeu est lancé
    time.sleep(.2)
    p.send_signal(envoi)
    assert p.wait(10) == 0 and (tmp_path / 'sauvegarde.txt').exists() and not jeu.fenetre.exists()


def test_reglages_choisis_par_le_joueur(jeu):
    r = jeu.lance(PS2_GS_FIXES='mipmap=1', PS2_TEX_PACK='/ailleurs')
    assert (r.lance['env']['PS2_GS_FIXES'], r.lance['env']['PS2_TEX_PACK']) == ('mipmap=1', '/ailleurs')


def test_disque_introuvable(jeu):
    (jeu.dossier.parent / 'Spartan.iso').unlink()
    r = jeu.lance()
    assert r.returncode == 1 and 'Image du disque introuvable' in jeu.fenetre.read_text()


def test_autres_disques_a_cote(jeu):
    """le premier fichier .iso venu n'est pas forcément le jeu"""
    (jeu.dossier / 'Autre jeu.iso').write_bytes(AUTRE_DISQUE)
    (jeu.dossier.parent / 'A.iso').write_bytes(b'')
    r = jeu.lance()
    assert os.path.samefile(jeu.valeur(r, '--disc'), jeu.dossier.parent / 'Spartan.iso') and r.stderr == ''


def test_image_en_majuscules(jeu):
    (jeu.dossier.parent / 'Spartan.iso').rename(jeu.dossier.parent / 'JEU.ISO')
    assert jeu.valeur(jeu.lance(), '--disc').endswith('/JEU.ISO')


def test_seulement_un_autre_disque(jeu):
    (jeu.dossier.parent / 'Spartan.iso').write_bytes(AUTRE_DISQUE)
    r = jeu.lance()
    assert r.returncode == 1 and r.lance is None
    assert "« Spartan.iso » n'est pas l'image du jeu européen (SLES-53393)" in jeu.fenetre.read_text()


def test_programme_manquant(jeu):
    """avant, l'icône du menu ne faisait rien du tout"""
    (jeu.dossier / 'linux' / 'ps2run').unlink()
    r = jeu.lance()
    assert r.returncode == 1 and "Le jeu n'est pas encore construit" in r.stderr
    assert "Le jeu n'est pas encore construit" in jeu.fenetre.read_text()


@pytest.mark.parametrize('langue, debut', [({'LANGUE': 'en'}, 'The game is not built yet'), ({'LANG': 'de_DE.UTF-8'}, 'The game is not built yet'),
                                           ({'LANG': 'fr_CA.UTF-8'}, "Le jeu n'est pas encore construit")])
def test_dans_la_langue_du_systeme(jeu, langue, debut):
    (jeu.dossier / 'linux' / 'ps2run').unlink()
    assert debut in jeu.lance(**{'LANGUE': '', 'LC_ALL': '', 'LC_MESSAGES': '', **langue}).stderr


@pytest.mark.parametrize('ldd, message', [
    ('libSDL2-2.0.so.0 => not found', 'Il manque la bibliothèque SDL2. Debian, Ubuntu: sudo apt install libsdl2-2.0-0 libshaderc1'),
    ("ps2run: /lib/libm.so.6: version `GLIBC_2.44' not found (required by ps2run)\nlibSDL2-2.0.so.0 => not found", 'Ce Linux est trop ancien pour le programme du jeu')])
def test_le_programme_ne_peut_pas_demarrer(jeu, ldd, message):
    """avant, seul un terminal le disait, en anglais : depuis le menu ou Steam, il ne se passait rien"""
    (jeu.faux_programmes / 'ldd').write_text(f"#!/bin/sh\ncat <<'FIN'\n{ldd}\nFIN\n")
    r = jeu.lance()
    assert r.returncode == 1 and r.lance is None and message in jeu.fenetre.read_text()


def test_sans_shaderc_le_jeu_previent_et_se_lance(jeu):
    """le programme dessine alors avec son ancien moteur, sans les corrections de l'image : seul le journal le disait"""
    (jeu.faux_programmes / 'ldconfig').write_text('#!/bin/sh\necho "libc.so.6 (libc6,x86-64) => /lib64/libc.so.6"\n')
    r = jeu.lance()
    assert r.returncode == 0 and r.lance and 'Il manque la bibliothèque shaderc' in jeu.fenetre.read_text()


def test_reglages_de_depart_sur_une_installation_neuve(jeu):
    shutil.rmtree(jeu.dossier / 'partie')
    assert jeu.lance().returncode == 0
    lignes = (jeu.dossier / 'partie' / 'keys.ini').read_text().splitlines()
    assert {'renderer = pcsx2', 'scale = 4', 'widescreen = on', 'mouse_stick = camera'} <= set(lignes)


def test_reglages_du_joueur_jamais_remplaces(jeu):
    (jeu.dossier / 'partie' / 'keys.ini').write_text('scale = 8\n')
    jeu.lance()
    assert (jeu.dossier / 'partie' / 'keys.ini').read_text() == 'scale = 8\n'


@pytest.fixture
def recomplauncher(jeu, tmp_path):
    """le jeu comme RecompLauncher le range : ce qui est construit dans son dossier, et le disque resté chez le joueur"""
    donnees, disque = jeu.dossier.parent / 'recompdata', tmp_path / 'mon disque.iso'
    donnees.mkdir()
    for d in ('linux', 'textures'): (jeu.dossier / d).rename(donnees / d)
    (jeu.dossier.parent / 'Spartan.iso').rename(disque)
    jeu.donnees, jeu.disque, jeu.env = donnees, str(disque), {'RECOMPLAUNCHER': '1', 'RECOMPLAUNCHER_DATA': str(donnees)}
    return jeu


def test_depuis_recomplauncher(recomplauncher):
    """tout ce qui s'écrit va dans son dossier : ses mises à jour remplacent le reste"""
    jeu = recomplauncher
    r = jeu.lance('--disc', jeu.disque, '--fps', **jeu.env)
    assert r.returncode == 0 and r.lance['mots'].count('--disc') == 1 and jeu.valeur(r, '--disc') == jeu.disque and r.lance['mots'][-1] == '--fps', r.stderr
    assert jeu.valeur(r, '--game-dir') == str(jeu.donnees / 'partie') and jeu.valeur(r, '--memcard') == str(jeu.donnees / 'partie' / 'spartan.ps2')
    assert r.lance['env']['PS2_TEX_PACK'] == str(jeu.donnees / 'textures') and r.lance['env']['PS2_TEX_BUTTONS'] == str(jeu.donnees / 'boutons-xbox')
    assert (jeu.donnees / 'partie' / 'keys.ini').exists() and '--fullscreen' not in r.lance['mots']
    assert '--fullscreen' in jeu.lance('--disc', jeu.disque, **jeu.env, RECOMPLAUNCHER_MODE='bigpicture').lance['mots']


def test_recomplauncher_dit_lui_meme_pourquoi(recomplauncher):
    """un code par raison, expliqué dans recomplauncher.json, et pas de fenêtre de plus : à la manette, personne ne pourrait la fermer"""
    jeu = recomplauncher
    assert jeu.lance('--disc', '/nulle/part.iso', **jeu.env).returncode == 21
    (jeu.faux_programmes / 'ldd').write_text('#!/bin/sh\necho "libSDL2-2.0.so.0 => not found"\n')
    assert jeu.lance('--disc', jeu.disque, **jeu.env).returncode == 22
    (jeu.faux_programmes / 'ldd').write_text('#!/bin/sh\necho "version GLIBC_2.44 not found"\n')
    assert jeu.lance('--disc', jeu.disque, **jeu.env).returncode == 23
    (jeu.donnees / 'linux' / 'ps2run').unlink()
    assert jeu.lance('--disc', jeu.disque, **jeu.env).returncode == 20 and not jeu.fenetre.exists()


def test_disque_donne_sans_recomplauncher(jeu, tmp_path):
    """Spartan.sh --disc : pour Steam ou un autre lanceur, sans rien déplacer"""
    (jeu.dossier.parent / 'Spartan.iso').rename(tmp_path / 'ailleurs.iso')
    r = jeu.lance('--disc', str(tmp_path / 'ailleurs.iso'))
    assert jeu.valeur(r, '--disc') == str(tmp_path / 'ailleurs.iso') and jeu.valeur(r, '--game-dir') == str(jeu.dossier / 'partie')
