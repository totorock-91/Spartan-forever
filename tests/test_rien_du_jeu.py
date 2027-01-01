"""La règle du projet : rien de ce qui vient du disque ne part en ligne."""
import os
import subprocess

import pytest
from conftest import RACINE

# les images du projet, faites pour lui : l'icône (docs/images/icon.svg), un dessin inventé qui compare les lignes, et le menu F1 dessiné seul
DESSINS = {'Spartan-PC/outils/icone.png', 'docs/images/lines.png', 'docs/images/menu.png'}
INTERDITS = ('.iso', '.bin', '.cue', '.chd', '.elf', '.psu', '.max', '.ps2', '.dds', '.png', '.jpg', '.tm2', '.pak', '.exe', '.state', '.inputs', '.onnx')


def suivis():
    r = subprocess.run(['git', '-C', RACINE, 'ls-files', '-z'], capture_output=True, encoding='utf-8')
    if r.returncode or not r.stdout:
        pytest.skip("pas un dépôt Git")
    return [f for f in r.stdout.split('\0') if f and os.path.isfile(os.path.join(RACINE, f))]


def test_aucun_fichier_du_jeu_dans_git():
    assert [f for f in suivis() if f.lower().endswith(INTERDITS) and f not in DESSINS] == []


def test_aucun_gros_fichier_dans_git():
    assert [f for f in suivis() if os.path.getsize(os.path.join(RACINE, f)) > 100_000] == []


def test_les_dessins_sont_la():
    assert set(suivis()) >= DESSINS


def test_fins_de_ligne():
    """cmd.exe veut CRLF ; bash refuse un script qui en a"""
    for f in suivis():
        if f.endswith(('.cmd', '.sh')):
            with open(os.path.join(RACINE, f), 'rb') as g:
                contenu = g.read()
            assert contenu.count(b'\r\n') == (contenu.count(b'\n') if f.endswith('.cmd') else 0), f
