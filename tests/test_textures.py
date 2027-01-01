"""Toute la chaîne des textures, sur un faux disque et un faux modèle : extraction, agrandissement, pack, boutons."""
import json
import os
import random
import shutil
import struct
import subprocess
import sys
import zipfile

import pytest
from conftest import OUTILS

np = pytest.importorskip('numpy')
xxhash = pytest.importorskip('xxhash')
Image = pytest.importorskip('PIL.Image')
TEXTURES = os.path.join(OUTILS, 'textures')


def outil(nom, *mots):
    r = subprocess.run([sys.executable, os.path.join(TEXTURES, nom), *map(str, mots)], capture_output=True, encoding='utf-8',
                       env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    assert r.returncode == 0, r.stderr
    return r.stdout


def fausses_tables(chemin):
    """le même fichier que PCSX2, aux ordres de pixels tirés au sort : place dans la mémoire de chaque pixel d'un bloc"""
    tables, texte = {}, ''
    for nom, h, l in (('columnTable32', 8, 8), ('columnTable8', 16, 16), ('columnTable4', 16, 32)):
        t = np.array(random.Random(nom).sample(range(h * l), h * l)).reshape(h, l)
        tables[nom] = t
        texte += f'constexpr u16 {nom}[{h}][{l}] =\n{{\n' + ''.join('\t{' + ', '.join(map(str, r)) + '}, // 7\n' for r in t) + '};\n'
    chemin.write_text(texte)
    return tables


def tim2(l, h, kind, pixels, palette=b'', couleurs=0, niveaux=1):
    entete = struct.pack('<IIIHHBBBBHH', 48 + len(pixels) + len(palette), len(palette), len(pixels), 48, couleurs, 0, niveaux,
                         0x83 if palette else 0, kind, l, h) + bytes(24)
    return b'TIM2' + struct.pack('<BBH', 4, 0, 1) + bytes(8) + entete + pixels + palette


def pak(fichiers, alignement=64):
    noms = b''.join(n.encode('utf-16le') + b'\0\0' for n in fichiers)
    position = 16 + len(noms) + 4 * len(fichiers)
    fins, corps = [], b''
    debut = position
    for c in fichiers.values():
        bourre = -position % alignement
        corps += bytes(bourre) + c
        position += bourre + len(c)
        fins.append(position)
    assert debut + len(corps) == position
    return struct.pack('<4sIII', b'PAK1', len(noms) // 2, len(fichiers), alignement) + noms + struct.pack(f'<{len(fins)}I', *fins) + corps


def faux_modele():
    """un modèle ncnn d'une couche qui ne change rien, puis deux agrandissements ×2 : le résultat attendu est donc connu"""
    couches = ['Input data 0 1 data', 'Convolution c 1 1 data a 0=3 1=1 4=0 5=1 6=9', 'Interp i 1 1 a b 0=1 1=2 2=2', 'Interp j 1 1 b output 0=1 1=2 2=2']
    return {'.param': ('7767517\n4 4\n' + '\n'.join(couches) + '\n').encode(), '.bin': struct.pack('<I12f', 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)}


def empreinte_lente(indices, table, quatre_bits=False):
    """le calcul du nom, écrit pixel par pixel : bloc après bloc, chaque pixel à sa place dans la mémoire"""
    bh, bl = table.shape
    octets = bytearray()
    for y in range(0, indices.shape[0], bh):
        for x in range(0, indices.shape[1], bl):
            bloc = [0] * (bh * bl)
            for j in range(bh):
                for i in range(bl):
                    bloc[table[j, i]] = int(indices[y + j, x + i])
            octets += bytes(a | b << 4 for a, b in zip(bloc[::2], bloc[1::2], strict=True)) if quatre_bits else bytes(bloc)
    return xxhash.xxh3_64_intdigest(bytes(octets))


@pytest.fixture(scope='module')
def extrait(tmp_path_factory):
    """trois textures (256 couleurs à deux niveaux, 16 couleurs transparente, couleurs vraies) sorties d'un faux disque"""
    from conftest import image_disque
    t = tmp_path_factory.mktemp('textures')
    tables = fausses_tables(t / 'GSTables.cpp')
    alea = np.random.default_rng(1)
    huit, petit = alea.integers(0, 256, (32, 64), np.uint8), alea.integers(0, 256, (16, 32), np.uint8)
    quatre = alea.integers(0, 16, (32, 32), np.uint8)
    pal8 = b''.join(bytes((i, 255 - i, i // 2, 128)) for i in range(256))
    pal4 = b''.join(bytes((i * 16, 0, 99, i * 8)) for i in range(16))
    vraies = b''.join(bytes((x * 8, y * 8, 40, 128)) for y in range(16) for x in range(16))
    a = tim2(64, 32, 5, huit.tobytes() + petit.tobytes(), pal8, 256, 2)
    b = tim2(32, 32, 4, (quatre.reshape(-1)[::2] | quatre.reshape(-1)[1::2] << 4).tobytes(), pal4, 16)
    archive = pak({'TEXTURES\\MUR.TM2': a, 'lisezmoi.txt': b'rien', 'TEXTURES\\FEUILLE.TM2': b, 'COPIE\\MUR.TM2': a, 'CIEL.TM2': tim2(16, 16, 3, vraies)})
    (t / 'jeu.iso').write_bytes(image_disque({'DATA/NIVEAU.PAK': archive, 'AUTRE.BIN': b'x'}))
    sortie = outil('extraire.py', t / 'jeu.iso', t / 'GSTables.cpp', t)
    assert 'archives 1 entries 4 unique files 3' in sortie
    images = {m['id'].split('_')[0]: m for m in json.loads((t / 'manifest.json').read_text())}
    return t, tables, images, dict(huit=huit, petit=petit, quatre=quatre, pal8=pal8, pal4=pal4)


def test_images_extraites(extrait):
    t, _, images, d = extrait
    assert set(images) == {'MUR', 'FEUILLE', 'CIEL'}
    mur = np.asarray(Image.open(t / 'src' / (images['MUR']['id'] + '.png')))
    assert (mur == np.frombuffer(d['pal8'], np.uint8).reshape(256, 4)[d['huit']]).all()
    feuille = np.asarray(Image.open(t / 'src' / (images['FEUILLE']['id'] + '.png')))
    assert (feuille == np.frombuffer(d['pal4'], np.uint8).reshape(16, 4)[d['quatre']]).all()
    assert images['MUR']['paths'] == ['NIVEAU.PAK:TEXTURES/MUR.TM2', 'NIVEAU.PAK:COPIE/MUR.TM2']


def test_noms_de_pcsx2(extrait):
    """les noms sous lesquels le programme cherche les textures, refaits par un second calcul"""
    _, tables, images, d = extrait
    noms = [n for _, n in images['MUR']['names']]
    h, p = empreinte_lente(d['huit'], tables['columnTable8']), xxhash.xxh3_64_intdigest(d['pal8'])
    assert f'{h:x}-{p:x}-{0x13 | 6 << 6 | 5 << 10:08x}' in noms
    h, p = empreinte_lente(d['quatre'], tables['columnTable4'], True), xxhash.xxh3_64_intdigest(d['pal4'])
    assert [n for _, n in images['FEUILLE']['names']] == [f'{h:x}-{p:x}-{0x14 | 5 << 6 | 5 << 10:08x}']


def test_agrandissement_et_pack(extrait):
    pytest.importorskip('onnxruntime')
    pytest.importorskip('etcpak')
    t, _, images, _ = extrait
    for fin, octets in faux_modele().items():
        (t / f'modele{fin}').write_bytes(octets)
    outil('modele.py', t / 'modele', t / 'modele.onnx')
    for part in (0, 1):
        outil('agrandir.py', t, t / 'modele.onnx', part, 2, 1)
    outil('pack.py', t, t / 'pack', t / 'png', 2)
    noms = {n for m in images.values() for _, n in m['names']}
    assert {f.stem for f in (t / 'pack').iterdir()} == noms
    for m in images.values():
        source = np.asarray(Image.open(t / 'src' / (m['id'] + '.png'))).astype(int)
        grand = np.asarray(Image.open(t / 'png' / (m['id'] + '.png'))).astype(int)
        assert grand.shape == (4 * m['h'], 4 * m['w'], 4)
        assert (grand[..., 3] == source.repeat(4, 0).repeat(4, 1)[..., 3]).all()    # le jeu teste l'opacité : 128 doit rester 128
        visible = grand[..., 3] > 0
        assert np.abs(grand - source.repeat(4, 0).repeat(4, 1))[visible].max() <= 1
    # la texture à deux niveaux est en .dds ; le nom du second niveau donne une image deux fois plus petite
    for niveau, nom in images['MUR']['names']:
        entete = (t / 'pack' / f'{nom}.dds').read_bytes()[:128]
        assert entete[:4] == b'DDS ' and struct.unpack_from('<2I', entete, 12) == (128 >> niveau, 256 >> niveau)


def images_a_boutons(dossier):
    for nom, cote in (('ICONS_7d9913', 256), ('UI_PAGE1_465b3e', 1024)):
        Image.new('RGBA', (cote, cote), (10, 20, 30, 128)).save(dossier / f'{nom}.png')


@pytest.fixture
def script(extrait, tmp_path):
    """le vrai script, textures.sh ou textures.cmd, sur le faux disque ; la table et le modèle sont déjà là, il ne lui reste que les bibliothèques à prendre"""
    if not shutil.which('uv'):
        pytest.skip('uv manque')
    travail = tmp_path / "l'ete & moi" / 'travail'
    (travail / 'png').mkdir(parents=True)
    shutil.copy(extrait[0] / 'GSTables.cpp', travail)
    images_a_boutons(travail / 'png')
    with zipfile.ZipFile(travail / 'real-esrgan.zip', 'w') as z:
        for fin, octets in faux_modele().items():
            z.writestr(f'models/realesrgan-x4plus-anime{fin}', octets)

    def lance(**env):
        propre = {k: v for k, v in os.environ.items() if k.upper() not in ('MODELE', 'NODEFAULTCURRENTDIRECTORYINEXEPATH')}
        commande = ['cmd', '/d', '/c', 'textures.cmd'] if os.name == 'nt' else [os.path.join(OUTILS, 'textures.sh')]
        r = subprocess.run([*commande, str(extrait[0] / 'jeu.iso'), str(travail)], cwd=OUTILS, env={**propre, 'PYTHONDONTWRITEBYTECODE': '1', **env},
                           capture_output=True, encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL)
        return r, travail
    lance.travail = travail
    return lance


def test_le_script_de_bout_en_bout(extrait, script):
    r, travail = script()
    assert r.returncode == 0, r.stdout + r.stderr
    noms = {n for m in extrait[2].values() for _, n in m['names']}
    assert {f.stem for f in (travail / 'textures').iterdir()} == noms and not (travail / 'textures.partiel').exists()
    assert len(list((travail / 'boutons-xbox').glob('*.dds'))) == 4
    lignes = (travail / 'png' / 'noms.csv').read_text(encoding='utf-8-sig').splitlines()
    assert len(lignes) == 1 + len(noms) and lignes[1].startswith(extrait[2]['CIEL']['id'] + '.png;16x16;0;') and lignes[1].endswith(';NIVEAU.PAK')
    r, _ = script()    # le pack est fait : il ne doit pas être remplacé
    assert r.returncode == 1 and 'existe d' in r.stdout + r.stderr


@pytest.mark.skipif(os.name != 'nt' or 'PC_NEUF' not in os.environ, reason='PC_NEUF=1, sous Windows : tout télécharger, environ 200 Mo')
def test_windows_sans_rien(extrait, script):
    """chez un joueur, il n'y a ni uv, ni bibliothèques, ni modèle : tout vient d'Internet et reste dans le dossier de travail"""
    travail, systeme = script.travail, os.environ['WINDIR']
    (travail / 'real-esrgan.zip').unlink()
    (travail / 'GSTables.cpp').unlink()
    r, _ = script(PATH=f'{systeme}\\System32;{systeme};{systeme}\\System32\\WindowsPowerShell\\v1.0')
    assert r.returncode == 0, r.stdout + r.stderr
    assert (travail / 'uv' / 'uv.exe').exists() and (travail / 'uv' / 'cache').is_dir() and not list(travail.glob('**/*.partiel'))
    assert len(list((travail / 'textures').iterdir())) == len({n for m in extrait[2].values() for _, n in m['names']})
    assert (travail / 'modele.onnx').stat().st_size > 10_000_000    # le vrai modèle


def test_modele_introuvable(script):
    r, travail = script(MODELE='pas là')
    assert r.returncode == 1 and 'Modèle introuvable : pas là' in r.stderr and not (travail / 'textures').exists()


def test_agrandissement_en_echec(script):
    """avant, le script s'arrêtait sans un mot ; relancé, il reprend"""
    _, travail = script(MODELE='pas là')
    (travail / 'modele.onnx').write_text('abîmé', encoding='utf-8')
    r, _ = script()
    assert r.returncode == 1 and "L'agrandissement a échoué" in r.stderr and 'agrandir-0.log' in r.stderr and not (travail / 'textures').exists()
    (travail / 'modele.onnx').unlink()
    assert script()[0].returncode == 0 and (travail / 'textures').exists()


@pytest.mark.skipif(os.name == 'nt', reason='faux curl pour Linux')
def test_modele_abime_refuse(script, tmp_path):
    """un téléchargement coupé ou remplacé ne sert pas, et l'essai suivant le reprend"""
    _, travail = script(MODELE='pas là')
    (travail / 'real-esrgan.zip').unlink()
    (tmp_path / 'bin').mkdir()
    (tmp_path / 'bin' / 'curl').write_text('#!/bin/bash\nwhile [ "$1" != -o ]; do shift; done; echo coupé > "$2"\n')
    (tmp_path / 'bin' / 'curl').chmod(0o755)
    r, _ = script(PATH=f'{tmp_path / "bin"}:{os.environ["PATH"]}')
    assert r.returncode == 1 and "n'est pas le fichier attendu" in r.stderr and not list(travail.glob('real-esrgan*'))


def test_boutons_xbox(tmp_path):
    images_a_boutons(tmp_path)
    outil('boutons.py', tmp_path, tmp_path / 'boutons')
    fichiers = sorted((tmp_path / 'boutons').iterdir())
    assert len(fichiers) == 4 and all(f.suffix == '.dds' for f in fichiers)
    octets = next(f for f in fichiers if f.name.startswith('f08d')).read_bytes()
    assert len(octets) == 128 + 1024 * 1024 * 4
    image = np.frombuffer(octets, np.uint8, offset=128).reshape(1024, 1024, 4)
    assert (image[:768] == (10, 20, 30, 128)).all()                   # le reste de l'image n'est pas touché
    a = image[768:896, 896:1024]
    assert a[64, 64, 3] == 128 and a[0, 0, 3] == 0                    # un disque opaque, des coins vides
    assert (a[..., 1].astype(int) - a[..., 0] > 80).sum() > 500       # la lettre A est verte
