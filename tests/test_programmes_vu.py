"""Le script qui relit sur le disque les programmes graphiques du jeu."""
import hashlib
import os
import struct
import subprocess
import sys

import pytest
from conftest import OUTILS, charge, image_disque

vu = charge('programmes-vu.py')


def paquet(adresse, instructions):
    """un paquet MPG : <adresse> en instructions, 256 instructions au plus"""
    n = len(instructions) // 8
    return struct.pack('<I', 0x4a << 24 | (n & 0xff) << 16 | adresse) + instructions


def test_paquets_rejoues_dans_l_ordre_malgre_le_remplissage():
    m = bytearray(4096)
    octets = paquet(0, b'A' * 16) + bytes(12) + paquet(1, b'B' * 8) + b'reste'
    suite = vu.rejoue(octets, 0, 2, m)
    assert m[:24] == b'A' * 8 + b'B' * 8 + bytes(8)    # le second paquet récrit la deuxième instruction
    assert octets[suite:] == b'reste'


def test_zero_veut_dire_256_instructions():
    m = bytearray(4096)
    vu.rejoue(paquet(0, b'x' * 2048), 0, 1, m)
    assert m == b'x' * 2048 + bytes(2048)


def test_paquet_hors_de_la_memoire_refuse():
    with pytest.raises(ValueError, match='hors de la mémoire'):
        vu.rejoue(paquet(511, b'x' * 16), 0, 1, bytearray(4096))


def test_les_noms_sont_ceux_que_le_kit_attend():
    noms = vu.NOMS_VU0 + vu.NOMS_VU1_A + vu.NOMS_VU1_B
    assert (len(vu.NOMS_VU0), len(vu.NOMS_VU1_A) + len(vu.NOMS_VU1_B), len(set(noms))) == (27, 19, 46)
    for nom in noms:
        cle, adresse = nom.split('_')
        assert len(cle) == 16 and int(cle, 16) and int(adresse, 16) % 8 == 0
        assert int(adresse, 16) < (vu.VU0 if nom in vu.NOMS_VU0 else vu.VU1)


def test_dates_fixes_pour_une_construction_reproductible(tmp_path):
    """le traducteur range les programmes par date de fichier : l'ordre ne doit pas dépendre du moment ni du disque dur"""
    trouvees = [('vu0', b'a', ['ZZ_0000', 'AA_0000'], ''), ('vu1', b'b', ['CC_0000'], ''), ('vu1', b'c', ['BB_0000'], '')]
    dates = []
    for essai in ('un', 'deux'):
        vu.ecris(trouvees, tmp_path / essai)
        dates.append([(tmp_path / essai / f).stat().st_mtime for f in ('vu0/ZZ_0000.bin', 'vu0/AA_0000.bin', 'vu1/CC_0000.bin', 'vu1/BB_0000.bin')])
    assert dates[0] == dates[1] == sorted(set(dates[0]))
    assert (tmp_path / 'un' / 'vu1' / 'BB_0000.bin').read_bytes() == b'c'


@pytest.mark.parametrize('fichiers, message', [
    ({'AUTRE.ELF': b'rien'}, 'introuvable'),
    ({vu.PROGRAMME: bytes(vu.DEBUT + 0x4500)}, "Rien n'est écrit"),
    ({vu.PROGRAMME: b'trop court'}, "Rien n'est écrit"),
])
def test_autre_disque_refuse_sans_rien_ecrire(disque, tmp_path, fichiers, message):
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(OUTILS, 'programmes-vu.py'), disque(fichiers), str(tmp_path / 'vu')],
                       capture_output=True, encoding='utf-8')
    assert r.returncode == 1 and message in r.stderr
    assert not (tmp_path / 'vu').exists()


@pytest.mark.parametrize('contenu', [b'', bytes(100_000), image_disque({vu.PROGRAMME: b'x'})[:17 * 2048]], ids=['vide', 'autre chose', 'copie interrompue'])
def test_fichier_qui_n_est_pas_un_disque_entier(tmp_path, contenu):
    (tmp_path / 'faux.iso').write_bytes(contenu)
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(OUTILS, 'programmes-vu.py'), str(tmp_path / 'faux.iso'), str(tmp_path / 'vu')],
                       capture_output=True, encoding='utf-8')
    assert r.returncode == 1 and 'introuvable' in r.stderr and 'Traceback' not in r.stderr


def test_vrai_disque(vrai_disque, tmp_path, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['programmes-vu.py', vrai_disque, str(tmp_path)])
    vu.main()
    empreintes = [hashlib.md5(f.read_bytes()).hexdigest() for f in sorted(tmp_path.glob('vu?/*.bin'))]
    assert len(empreintes) == 46 and len(set(empreintes)) == 3


def test_la_liste_des_fonctions_vient_du_vrai_disque(vrai_disque):
    """entries.txt est ce que points-entree.py trouve dans le programme du jeu"""
    r = subprocess.run([sys.executable, '-I', os.path.join(OUTILS, 'points-entree.py'), vrai_disque], check=True, capture_output=True, encoding='utf-8')
    with open(os.path.join(OUTILS, 'entries.txt'), encoding='utf-8') as f: assert r.stdout == f.read()
