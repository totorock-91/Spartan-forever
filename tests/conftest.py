"""De fausses données pour essayer les outils : aucun octet du jeu ici, ni dans la CI."""
import importlib.util
import os
import struct
import sys

import pytest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JEU = os.path.join(RACINE, 'Spartan-PC')
OUTILS = os.path.join(JEU, 'outils')
sys.path.insert(0, os.path.join(OUTILS, 'textures'))
sys.dont_write_bytecode = True
os.environ['LANGUE'] = 'fr'    # les scripts parlent la langue du système : ici, toujours la même


def charge(chemin):
    """un script des outils comme module, même quand son nom contient un tiret"""
    spec = importlib.util.spec_from_file_location(os.path.basename(chemin)[:-3].replace('-', '_'), os.path.join(OUTILS, chemin))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def image_disque(fichiers):
    """une image ISO 9660 minimale ; les fichiers sont à la racine ou dans un dossier (« DOSSIER/NOM »)"""
    S = 2048

    def fiche(nom, secteur, taille, dossier=False):
        n = 33 + len(nom) + (len(nom) + 1) % 2
        f = bytearray(n)
        f[0] = n
        struct.pack_into('<I', f, 2, secteur)
        struct.pack_into('<I', f, 10, taille)
        f[25] = 2 if dossier else 0
        f[32] = len(nom)
        f[33:33 + len(nom)] = nom
        return bytes(f)

    dossiers = {'': []}
    for nom in fichiers:
        d, _, _ = nom.rpartition('/')
        dossiers.setdefault(d, []).append(nom)
    place = {d: 18 + i for i, d in enumerate(dossiers)}
    secteur = 18 + len(dossiers)
    donnees, ou = b'', {}
    for nom, contenu in fichiers.items():
        ou[nom] = secteur
        donnees += contenu + bytes(-len(contenu) % S)
        secteur += (len(contenu) + S - 1) // S
    tables = b''
    for d, noms in dossiers.items():
        t = fiche(b'\0', place[d], S, True) + fiche(b'\1', 18, S, True)
        t += b''.join(fiche(n.rpartition('/')[2].encode() + b';1', ou[n], len(fichiers[n])) for n in noms)
        if d == '':
            t += b''.join(fiche(x.encode(), place[x], S, True) for x in dossiers if x)
        tables += t + bytes(S - len(t))
    descripteur = bytearray(S)
    descripteur[0:6] = b'\1CD001'
    descripteur[156:156 + 34] = fiche(b'\0', 18, S, True)
    return bytes(16 * S) + bytes(descripteur) + bytes(S) + tables + donnees


DISQUE_EUROPEEN = image_disque({'SLES_533.93': b'programme'})    # ce que les lanceurs cherchent : le nom du programme du jeu
AUTRE_DISQUE = image_disque({'SLUS_212.12': b'programme'})       # l'édition américaine


@pytest.fixture
def disque(tmp_path):
    """disque({nom: contenu}) -> chemin d'une fausse image du disque"""
    def fabrique(fichiers, nom='jeu.iso'):
        chemin = tmp_path / nom
        chemin.write_bytes(image_disque(fichiers))
        return str(chemin)
    return fabrique


@pytest.fixture
def vrai_disque():
    """l'image du vrai disque, seulement sur l'ordinateur du joueur : SPARTAN_ISO=<chemin> pytest"""
    chemin = os.environ.get('SPARTAN_ISO', '')
    if not os.path.isfile(chemin):
        pytest.skip("SPARTAN_ISO ne donne pas d'image du disque")
    return chemin
