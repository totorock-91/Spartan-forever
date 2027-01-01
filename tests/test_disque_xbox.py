"""La copie du disque où L1, L2, R1, R2 s'écrivent LB, LT, RB, RT."""
import os
import shutil
import subprocess
import sys

import pytest
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, OUTILS, charge

xbox = charge('disque-xbox.py')


def textes(langues=22 * 7):
    """les 22 touches des 18 phrases, une fois par langue, avec du texte à ne pas toucher autour"""
    noms = [p.decode() for p in xbox.PHRASES]
    phrases = [f'[{n}]\r\n{{L1 + R2}}' if i < 4 else f'[{n}]\r\n{{Appuyez sur L{i % 2 + 1} !}}' for i, n in enumerate(noms)]
    return ('// L1 reste\r\n' + '\r\n'.join(phrases) + '\r\n[AUTRE_TEXTE]{R1 reste, XL1 et L12 aussi}\r\n').encode() * langues


def lance(monkeypatch, *chemins):
    monkeypatch.setattr(sys, 'argv', ['disque-xbox.py', *map(str, chemins)])
    xbox.main()


def test_touches_renommees_et_rien_d_autre(tmp_path, monkeypatch):
    source, copie = tmp_path / 'a.iso', tmp_path / 'b' / 'copie.iso'
    source.write_bytes(textes())
    lance(monkeypatch, source, copie)
    avant, apres = source.read_bytes(), copie.read_bytes()
    assert avant == textes() and len(apres) == len(avant)
    assert sum(x != y for x, y in zip(avant, apres, strict=True)) == xbox.ATTENDU
    assert b'{LB + RT}' in apres and b'// L1 reste' in apres and b'{R1 reste, XL1 et L12 aussi}' in apres


@pytest.mark.parametrize('contenu', [textes(22 * 7 - 1), b'un autre disque'])
def test_autre_disque_refuse_sans_laisser_de_copie(tmp_path, monkeypatch, contenu):
    (tmp_path / 'a.iso').write_bytes(contenu)
    with pytest.raises(SystemExit, match="Rien n'est gardé"):
        lance(monkeypatch, tmp_path / 'a.iso', tmp_path / 'copie.iso')
    assert [f.name for f in tmp_path.iterdir()] == ['a.iso']


def test_l_original_n_est_jamais_ecrase(tmp_path, monkeypatch):
    (tmp_path / 'a.iso').write_bytes(textes())
    with pytest.raises(SystemExit, match='autre nom'):
        lance(monkeypatch, tmp_path / 'a.iso', tmp_path / 'a.iso')
    assert (tmp_path / 'a.iso').read_bytes() == textes()


@pytest.mark.parametrize('present', [True, False])
def test_cherche_la_bonne_image(tmp_path, present):
    """sans argument, comme l'appelle installer.sh : le jeu européen, même si un autre disque vient avant lui"""
    outils = tmp_path / 'Spartan PC [1]' / 'outils'
    (outils / 'textures').mkdir(parents=True)
    for nom in ('disque-xbox.py', 'textures/langue.py'):
        shutil.copy(os.path.join(OUTILS, nom), outils / nom)
    (outils.parent / 'Autre jeu.iso').write_bytes(AUTRE_DISQUE)
    if present:
        (tmp_path / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN + textes())
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(outils / 'disque-xbox.py')], capture_output=True, encoding='utf-8')
    assert (r.returncode == 0) == present and (f'{xbox.ATTENDU} touches renommées' in r.stdout) == present, r.stderr
    assert [f.name for f in (outils.parent / 'boutons-xbox').glob('*')] == (['Spartan (touches Xbox).iso'] if present else [])
    assert present or 'Image du jeu européen (SLES-53393) introuvable' in r.stderr


def test_vrai_disque(vrai_disque, tmp_path, monkeypatch, capsys):
    lance(monkeypatch, vrai_disque, tmp_path / 'copie.iso')
    assert f'{xbox.ATTENDU} touches' in capsys.readouterr().out
