"""Les corrections s'appliquent à la version du kit que demande construire.sh. Demande Internet : KIT=<dossier vide ou déjà préparé> pytest"""
import os
import re
import shutil
import struct
import subprocess

import pytest
from conftest import OUTILS


@pytest.fixture(scope='module')
def kit():
    """les sources du kit, préparées comme le fait construire.sh"""
    dossier = os.environ.get('KIT', '')
    if not dossier:
        pytest.skip('KIT ne donne pas de dossier où télécharger le kit')
    with open(os.path.join(OUTILS, 'construire.sh'), encoding='utf-8') as f:
        depot, version = re.search(r'^depot=(\S+); version=([0-9a-f]{40})$', f.read(), re.M).groups()
    with open(os.path.join(OUTILS, 'textures.sh'), encoding='utf-8') as f:
        assert version in f.read()    # la table des noms de textures vient de la même version
    if not os.path.isdir(os.path.join(dossier, '.git')):
        subprocess.run(['git', 'init', '-q', dossier], check=True)
        subprocess.run(['git', '-C', dossier, 'fetch', '-q', '--depth', '1', depot, version], check=True)
    r = subprocess.run([os.path.join(OUTILS, 'sources-kit.sh'), dossier, depot, version, os.path.join(OUTILS, 'corrections')],
                       capture_output=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr
    return dossier


def test_corrections_sur_le_vrai_kit(kit):
    changes = subprocess.run(['git', '-C', kit, 'diff', '--name-only'], check=True, capture_output=True, encoding='utf-8').stdout.split()
    corriges = set()
    for nom in os.listdir(os.path.join(OUTILS, 'corrections')):
        with open(os.path.join(OUTILS, 'corrections', nom), encoding='utf-8') as f:
            corriges |= set(re.findall(r'^\+\+\+ b/(\S+)', f.read(), re.M))
    assert set(changes) == corriges


def programme_vu0():
    """un programme VU0 inventé qui appelle son propre sous-programme (BAL) et en revient (JR), comme quatre de ceux du jeu : (nom, mémoire)"""
    rien, haut, fin, vi15 = 0x8000033c, 0x2ff, 0x40000000, 15
    bal, jr = 0x21 << 25 | vi15 << 16 | 3, 0x24 << 25 | vi15 << 11    # l'appel saute à la cinquième instruction ; vi15 garde l'adresse du retour
    paires = [(bal, haut), (rien, haut), (rien, haut | fin), (rien, haut), (jr, haut), (rien, haut)]
    cle = 0xcbf29ce484222325    # l'empreinte que le kit met dans le nom : adresse et contenu de chaque instruction
    for i, (bas, au_dessus) in enumerate(paires):
        for octet in struct.pack('<3I', i * 8, bas, au_dessus):
            cle = (cle ^ octet) * 0x100000001b3 % 2**64
    return f'{cle:016X}_0000.bin', b''.join(struct.pack('<2I', *p) for p in paires).ljust(4096, b'\0')


def traduit(sources, tmp_path):
    """compile le traducteur de programmes graphiques de ces sources, lui donne le programme inventé, et rend ce qu'il en dit"""
    traducteur = tmp_path / 'vurecomp.exe'
    recomp = os.path.join(sources, 'recomp')
    subprocess.run(['clang++', '-std=c++20', '-O1', '-I', os.path.join(sources, 'runtime', 'include'), os.path.join(recomp, 'vurecomp.cpp'),
                    os.path.join(recomp, 'vurecomp_gen.cpp'), '-o', str(traducteur)], check=True)
    nom, memoire = programme_vu0()
    (tmp_path / 'vu0').mkdir()
    (tmp_path / 'vu0' / nom).write_bytes(memoire)
    r = subprocess.run([str(traducteur), '-', str(tmp_path / 'sortie'), '--vu0-dir', str(tmp_path / 'vu0')], capture_output=True, encoding='utf-8')
    assert r.returncode == 0, r.stderr
    return r.stdout + r.stderr


@pytest.mark.skipif(not shutil.which('clang++'), reason='clang++ manque')
def test_programme_vu0_avec_sous_programme_compile(kit, tmp_path):
    """avant sa version du 25/12/2026, le kit les laissait à l'interprète, sans que rien ne le dise : un tiers du temps dans une scène 3D"""
    dit = traduit(kit, tmp_path)
    assert 'interpreter' not in dit and dit.startswith('1 VU programs'), dit


COMPTEUR = r'''
#include "quickmenu.hpp"
#include <cstdio>
int main() {
    using quickmenu::Command;
    quickmenu::Picture p;
    for (int hauteur : {448, 720, 1080, 1440, 2160}) {
        quickmenu::Menu::draw_fps(hauteur, "50 FPS", p);
        int clairs = 0;
        for (std::uint32_t c : p.rgba) clairs += (c & 0xFF) > 200;
        std::printf("%d %d %d %d %d %d %zu\n", hauteur, p.x, p.y, p.width, p.height, clairs, p.rgba.size());
    }
    quickmenu::Menu menu;
    menu.open();
    quickmenu::Values v;
    std::printf("%s\n", menu.row_text(Command::fps, v).c_str());
    v.fps = true;
    std::printf("%s\n", menu.row_text(Command::fps, v).c_str());
    for (int i = 0; i < 40 && menu.side() != Command::fps; ++i) menu.move(1);
    std::printf("%d %d\n", menu.side() == Command::fps, menu.choose() == Command::fps);
}
'''


@pytest.mark.skipif(not shutil.which('clang++'), reason='clang++ manque')
def test_compteur_fps(kit, tmp_path):
    """en petit dans le coin en haut à gauche, quelle que soit la fenêtre, et une ligne du menu F1 qui se choisit"""
    (tmp_path / 'essai.cpp').write_text(COMPTEUR, encoding='utf-8')
    programme = tmp_path / 'essai.exe'
    hote = os.path.join(kit, 'host')
    subprocess.run(['clang++', '-std=c++20', '-I', hote, str(tmp_path / 'essai.cpp'), os.path.join(hote, 'quickmenu.cpp'), '-o', str(programme)], check=True)
    lignes = subprocess.run([str(programme)], check=True, capture_output=True, encoding='utf-8').stdout.splitlines()
    for ligne in lignes[:5]:
        hauteur, x, y, largeur, haut, clairs, points = map(int, ligne.split())
        assert 0 < x == y <= hauteur / 50 and 14 <= haut <= hauteur / 20 and largeur < hauteur / 4, ligne
        assert points == largeur * haut and clairs > 0, ligne
    assert lignes[5:] == ['FPS counter: off', 'FPS counter: on', '1 1']


def test_reglages_de_depart_a_jour(kit):
    """keys-depart.ini reprend le texte que le programme écrit lui-même, où trois réglages seulement sont changés : ses remarques sont donc toutes dans le programme"""
    with open(os.path.join(kit, 'host', 'keymap.cpp'), encoding='utf-8') as f:
        source = f.read()
    with open(os.path.join(OUTILS, 'keys-depart.ini'), encoding='utf-8') as f:
        lignes = f.read().splitlines()
    remarques = [ligne[2:] for ligne in lignes if ligne.startswith('# ')]
    assert len(remarques) > 50 and [r for r in remarques if r not in source] == []
    assert {'scale = 4', 'renderer = pcsx2', 'widescreen = on', 'mouse_stick = camera', 'fast_forward_speed = 4'} <= set(lignes)


TOUCHES = r'''
#include "keymap.hpp"
#include <cstdio>
int main() { std::fputs(keymap::default_file_text().c_str(), stdout); }
'''


@pytest.mark.skipif(not shutil.which('clang++') or not shutil.which('sdl2-config'), reason='clang++ ou SDL2 manque')
def test_touches_de_depart_du_programme(kit, tmp_path):
    """« Restore defaults » du menu F1 doit rendre les mêmes touches que keys-depart.ini, et non celles d'un autre jeu"""
    (tmp_path / 'essai.cpp').write_text(TOUCHES, encoding='utf-8')
    hote, sdl = os.path.join(kit, 'host'), subprocess.run(['sdl2-config', '--cflags', '--libs'], check=True, capture_output=True, encoding='utf-8').stdout.split()
    subprocess.run(['clang++', '-std=c++20', '-I', hote, '-I', os.path.join(kit, 'runtime', 'include'), str(tmp_path / 'essai.cpp'), os.path.join(hote, 'keymap.cpp'),
                    '-o', str(tmp_path / 'essai.exe'), *sdl], check=True)
    ecrit = subprocess.run([str(tmp_path / 'essai.exe')], check=True, capture_output=True, encoding='utf-8').stdout.splitlines()
    def touches(lignes): return [x for x in lignes if ' = ' in x and not x.startswith('#') and x.split()[0] not in ('scale', 'renderer', 'widescreen')]
    with open(os.path.join(OUTILS, 'keys-depart.ini'), encoding='utf-8') as f: assert touches(ecrit) == touches(f.read().splitlines()) != []
