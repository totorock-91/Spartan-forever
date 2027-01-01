"""pas-de-temps.pnach : les instructions du jeu qui ont deux versions, l'une pour 60 images par seconde et l'autre pour 120."""
import os
import re
import struct
import sys

from conftest import OUTILS

sys.path.insert(0, os.path.join(OUTILS, 'textures'))
from disque import walk    # noqa: E402


def blocs():
    """les conditions du fichier : (adresse de la variable, valeur attendue, {adresse: instruction})"""
    trouves = []
    with open(os.path.join(OUTILS, 'pas-de-temps.pnach'), encoding='utf-8') as f:
        lignes = [ligne for texte in f if (ligne := texte.split('//')[0].strip())]
    while lignes:
        code, variable = (int(v, 16) for v in re.fullmatch(r'patch=1,EE,([0-9A-F]{8}),extended,([0-9A-F]{8})', lignes.pop(0)).groups())
        assert code >> 24 == 0xe0
        nombre, lignes_du_bloc = code >> 16 & 0xff, {}
        for _ in range(nombre):    # une de trop ou une de moins, et la suite du fichier serait mal comprise
            adresse, mot = (int(v, 16) for v in re.fullmatch(r'patch=1,EE,2([0-9A-F]{7}),extended,([0-9A-F]{8})', lignes.pop(0)).groups())
            assert adresse % 4 == 0 and adresse not in lignes_du_bloc
            lignes_du_bloc[adresse] = mot
        trouves.append((variable, code & 0xffff, lignes_du_bloc))
    return trouves


def test_chaque_instruction_a_ses_deux_versions():
    (double, un, a), (double2, zero, b), (second, un2, c), (second2, zero2, d) = blocs()
    assert (un, zero, un2, zero2) == (1, 0, 1, 0) and double == double2 and second == second2 == double + 2
    assert list(a) == list(b) and list(c) == list(d) and not set(a) & set(c)
    assert all(a[x] != b[x] for x in a) and all(c[x] != d[x] for x in c)
    with open(os.path.join(OUTILS, 'corrections', 'vers-120-images.patch'), encoding='utf-8') as f:
        assert f'kOwn = 0x{double - 8:08X}u;' in f.read()    # la correction écrit bien là où ces instructions regardent


def test_a_60_images_le_jeu_garde_ses_instructions(vrai_disque):
    with open(vrai_disque, 'rb') as f:
        f.seek(next(position for nom, position, _ in walk(vrai_disque) if nom == 'SLES_533.93'))
        programme = f.read(4 << 20)
    for _, valeur, instructions in blocs():
        if valeur == 0:    # le programme est chargé d'un bloc en 0x200000, et commence à l'octet 0x100 de son fichier
            for a, mot in instructions.items(): assert struct.unpack_from('<I', programme, 0x100 + a - 0x200000)[0] == mot, hex(a)
