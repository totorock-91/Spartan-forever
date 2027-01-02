"""La vraie construction par setup.sh ou setup.cmd, avec un jeu inventé : tout se télécharge, se corrige et se compile comme chez un joueur, puis le programme obtenu tourne.
Il faut Internet, 5 Go et dix minutes ou plus : CONSTRUCTION=<dossier de travail> pytest tests/test_construction_reelle.py
Avec APPIMAGE_ESSAI=<l'AppImage> à la place, c'est elle qui construit, comme RecompLauncher la lance : ni Internet, ni conteneur, en une minute ou deux."""
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import time
import zlib
from pathlib import Path

import pytest
from conftest import JEU, OUTILS, RACINE, image_disque

APPIMAGE = os.environ.get('APPIMAGE_ESSAI', '')
pytestmark = pytest.mark.skipif(not (APPIMAGE or os.environ.get('CONSTRUCTION')), reason='ni CONSTRUCTION=<dossier de travail> (5 Go, dix minutes ou plus), ni APPIMAGE_ESSAI')
WINDOWS = os.name == 'nt'


CLAIR, FONCE = (220, 180, 90), (40, 60, 130)    # les deux couleurs du sol
HORLOGE = [0x57C170, 0x57C174, *range(0x57CB88, 0x57CB9C, 4)]    # où Spartan garde sa cadence, puis la durée d'un pas et ce qu'il en tire
DRAPEAU, TEMOIN = 0x57CBA4, 0x57CBB0    # où la correction dit que la cadence est doublée, et où le faux jeu écrit un nombre qui en dépend
COMPTE = 0x24080000    # l'instruction « addiu t0, zero, … » qui donne ce nombre : 60, ou 120 quand la cadence est doublée
TEXTES, ETIQUETTES = 0x5CB56C, 0x57C198    # où Spartan garde l'objet de ses textes, et ce qui le fait reconnaître
PHRASE = b'L1 + R1, L2 ou R2 ; HELL2, L23'    # les deux derniers ne sont pas des boutons
DAMIER = '89f42646e0309544-00001980'    # le nom que PCSX2 donne à la texture du sol


def horloge(pas):
    """les sept mots pour tant de pas par seconde"""
    return [struct.unpack('<I', struct.pack('<f', v))[0] if i != 1 else v for i, v in enumerate((pas, pas, 1 / pas, 1 / pas ** 2, 15 / pas, 20 / pas, 7 / pas))]


def programme_ps2():
    """un programme de PlayStation 2 inventé, qui affiche comme Spartan : il dessine une image de 448 lignes, une blanche et une noire, la réduit à 224 vers l'écran,
    puis commence l'image suivante, toute rouge. Les 20 premières images sont pleines, les 20 suivantes à demi assombries ; les 20 d'après ne sont que
    des demi-images vertes, puis vient un sol en damier, en perspective comme les décors du jeu.
    Au départ, il écrit aussi la durée d'un pas aux adresses où Spartan la garde, et à chaque image le nombre 60, par une instruction à deux versions"""
    def registres(*paires): return [(valeur & 2**64 - 1, numero) for numero, valeur in paires]
    def cadre(page, format_, lignes): return registres((0x4c, page | 8 << 16 | format_ << 24), (0x40, 511 << 16 | lignes - 1 << 48))
    def rectangles(couleur, *boites): return registres((0, 6), (1, couleur | 0x80 << 24), *((5, x << 4 | y << 20) for x0, y0, x1, y1 in boites for x, y in ((x0, y0), (x1, y1))))

    def copie(lumiere):    # par bandes de 32 pixels, comme le jeu, qui fait ses fondus en assombrissant cette copie
        bandes = [r for x in range(0, 512, 32) for r in ((3, x << 4), (5, x << 4), (3, x + 32 << 4 | 448 << 20), (5, x + 32 << 4 | 224 << 20))]
        return cadre(0x80, 1, 224) + registres((0x3f, 0), (6, 8 << 14 | 9 << 26 | 9 << 30), (0x14, 0x61), (8, 5), (0, 0x156), (1, lumiere * 0x10101 | 0x80 << 24), *bandes)

    depart = registres((0x1a, 1), (0x4e, 0xc0 | 1 << 32), (0x18, 0), (0x47, 3 << 16), (0x46, 1), (0x42, 0x44))
    raies = cadre(0, 0, 448) + rectangles(0, (0, 0, 512, 448)) + rectangles(0xffffff, *((0, y, 512, y + 1) for y in range(0, 448, 2)))
    rouge = cadre(0, 0, 448) + rectangles(0xff, (0, 0, 512, 448))
    def flottants(a, b): return struct.unpack('<Q', struct.pack('<2f', a, b))[0]
    def sommet(x, y, u, v, q):    # plus c'est près, plus la profondeur est grande
        return registres((1, 0x80808080 | struct.unpack('<I', struct.pack('<f', q))[0] << 32), (2, flottants(u * q, v * q)), (5, x << 4 | y << 20 | int(q * 0x800000) << 32))
    coins = [sommet(0, 0, 0, 16, .125), sommet(512, 0, 4, 16, .125), sommet(0, 448, 0, 0, 1), sommet(512, 448, 4, 0, 1)]    # le haut de l'image est huit fois plus loin que le bas
    damier = b''.join(struct.pack('<4B', *(CLAIR if (x // 32 + y // 32) % 2 else FONCE), 0x80) for y in range(64) for x in range(64))
    envoi = registres((0x50, 0x2800 << 32 | 1 << 48), (0x51, 0), (0x52, 64 | 64 << 32), (0x53, 0))
    sol = registres((0x4e, 0xc0)) + cadre(0, 0, 448) + rectangles(0xff00ff, (0, 0, 512, 448)) + registres((0x47, 5 << 16), (0x3f, 0), (6, 0x2800 | 1 << 14 | 6 << 26 | 6 << 30 | 1 << 34), (0x14, 0x60), (8, 0), (0, 0x13))
    sol += coins[0] + coins[1] + coins[2] + coins[1] + coins[2] + coins[3] + registres((0x4e, 0xc0 | 1 << 32), (0x47, 3 << 16))    # avec le test de profondeur, puis sans
    dessins = [[depart + raies + copie(0x80) + rouge], [depart + raies + copie(0x40) + rouge], [depart + cadre(0x80, 1, 224) + rectangles(0xff00, (0, 0, 512, 224))],
               [depart + envoi, damier, sol + copie(0x80) + rouge]]
    donnees, places = struct.pack('<4Q', 0xff25, 3, 0x80 | 8 << 9 | 1 << 15, 636 | 50 << 12 | 4 << 23 | 2559 << 32 | 447 << 44), []    # l'écran : PMODE, SMODE2, DISPFB1, DISPLAY1
    for dessin in dessins:    # des registres, ou une image à envoyer
        debut = len(donnees)
        for partie in dessin:
            if isinstance(partie, bytes): donnees += struct.pack('<2Q', len(partie) // 16 | 2 << 58, 0) + partie
            else: donnees += struct.pack('<2Q', len(partie) | (partie is dessin[-1]) << 15 | 1 << 60, 0xe) + b''.join(struct.pack('<2Q', *r) for r in partie)
        places.append((0x100400 + debut, (len(donnees) - debut) // 16))

    phrase = 0x100400 + len(donnees)
    donnees += PHRASE.ljust(32, b'\0') + struct.pack('<321I', *[phrase] * 321)    # la table des textes, comme celle de Spartan
    textes = 0x100400 + len(donnees)
    donnees += struct.pack('<10I', *[0] * 7, phrase + 32, 321, ETIQUETTES) + bytes(-(len(donnees) + 40) % 16)

    def mot(code, source, but, nombre): return code << 26 | source << 21 | but << 16 | nombre & 0xffff
    addiu, sltiu, andi, ori, lui, sw, ld, sd, beq, bne, zero = 9, 11, 12, 13, 15, 43, 55, 63, 4, 5, 0
    programme = [mot(addiu, zero, 4, 1), mot(addiu, zero, 5, 2), mot(addiu, zero, 6, 1), mot(addiu, zero, 3, 2), 12]    # SetGsCrt : entrelacé, 60 Hz, demi-images
    programme += [mot(lui, zero, 16, 0x1200), mot(lui, zero, 17, 0x10), mot(ori, 17, 17, 0x400), mot(lui, zero, 18, 0x1001), mot(ori, 16, 19, 0x1000)]
    programme += [m for i, registre in enumerate((0, 0x20, 0x70, 0x80)) for m in (mot(ld, 17, 8, 8 * i), mot(sd, 16, 8, registre))] + [mot(addiu, zero, 8, 1), mot(sw, 18, 8, -0x2000)]
    for adresse, valeur in [*zip(HORLOGE, horloge(60)), (TEXTES, textes)]:    # 60 pas par seconde, et la place des textes
        programme += [mot(lui, zero, 10, adresse + 0x8000 >> 16), mot(lui, zero, 8, valeur >> 16), mot(ori, 8, 8, valeur), mot(sw, 10, 8, adresse)]
    boucle = len(programme)    # attendre la fin d'une image, les compter, choisir le dessin, l'envoyer
    programme += [mot(addiu, zero, 8, 8), mot(sd, 19, 8, 0), mot(ld, 19, 9, 0), mot(andi, 9, 9, 8), mot(beq, 9, zero, -3), 0, mot(addiu, 20, 20, 1)]
    programme += [mot(lui, zero, 10, TEMOIN + 0x8000 >> 16), COMPTE | 60, mot(sw, 10, 8, TEMOIN)]
    for n, (place, taille) in enumerate(places):
        programme += [mot(lui, zero, 10, place >> 16), mot(ori, 10, 10, place), mot(ori, zero, 9, taille)]
        if n < 3: programme += [mot(sltiu, 20, 8, 20 * n + 21), mot(bne, 8, zero, (16, 10, 4)[n]), 0]
    programme += [mot(sw, 18, 10, -0x5ff0), mot(sw, 18, 9, -0x5fe0), mot(ori, zero, 8, 0x101), mot(sw, 18, 8, -0x6000)]
    programme += [mot(beq, zero, zero, boucle - len(programme) - 1), 0]
    corps = struct.pack(f'<{len(programme)}I', *programme).ljust(0x400, b'\0') + donnees
    entete = b'\x7fELF\x01\x01\x01'.ljust(16, b'\0') + struct.pack('<HHIIIIIHHHHHH', 2, 8, 1, 0x100000, 52, 0, 0, 52, 32, 1, 40, 0, 0)
    return (entete + struct.pack('<8I', 1, 0x100, 0x100000, 0, len(corps), len(corps), 7, 16)).ljust(0x100, b'\0') + corps


def memoire_lue(dit):
    """ce que PS2_PEEK a affiché à la fin : adresse -> mot"""
    return {int(adresse, 16) + 4 * i: int(v, 16) for adresse, mots in re.findall(r'^\[peek\] ([0-9A-F]+):((?: [0-9A-F]{8})+)', dit, re.M) for i, v in enumerate(mots.split())}


def etat(dossier):
    """chaque fichier, avec sa taille et sa date : ce que l'AppImage ne doit jamais changer chez elle, ni ailleurs"""
    return sorted(f'{f.relative_to(dossier)} {f.lstat().st_size} {f.lstat().st_mtime_ns}' for f in dossier.rglob('*') if not f.is_dir() and 'recompdata' not in f.parts)


def lance_appimage(appdir, *mots, avant=None, **env):
    """comme RecompLauncher : dépliée, sans APPIMAGE, avec un dossier personnel vide et aucun outil de construction à portée"""
    maison = appdir.parent / 'maison'
    maison.mkdir(exist_ok=True)
    if avant: avant.write_text('\n'.join(etat(appdir.parent)), encoding='utf-8')
    (appdir / 'recompdata').mkdir(exist_ok=True)
    propre = {k: v for k, v in os.environ.items() if k not in ('APPIMAGE', 'LD_LIBRARY_PATH', 'XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'XDG_CACHE_HOME')}
    return subprocess.run([str(appdir / 'AppRun'), *mots], cwd=appdir, capture_output=True, encoding='utf-8', errors='replace', stdin=subprocess.DEVNULL, timeout=1800, env={
        **propre, 'PATH': '/usr/bin:/bin', 'HOME': str(maison), 'LANGUE': 'en', 'RECOMPLAUNCHER': '1', 'RECOMPLAUNCHER_DATA': str(appdir / 'recompdata'), 'APPDIR': str(appdir), **env})


@pytest.fixture(scope='module')
def construit(tmp_path_factory):
    """(ce que la construction a dit, son dossier de résultat, le faux disque) ; le projet est dans le dossier du faux disque"""
    ici = tmp_path_factory.mktemp('construction')
    jeu, disque = ici / 'Spartan-PC', ici / 'faux.iso'
    if APPIMAGE:    # dépliée, dans un dossier au nom difficile
        subprocess.run([os.path.abspath(APPIMAGE), '--appimage-extract'], cwd=ici, stdout=subprocess.DEVNULL, check=True)
        (ici / "l'été & moi").mkdir()
        appdir = (ici / 'squashfs-root').rename(ici / "l'été & moi" / 'spartan forever')
        jeu = appdir / 'usr' / 'share' / 'spartan-forever' / 'Spartan-PC'
    else:
        travail = os.path.abspath(os.environ['CONSTRUCTION'])
        shutil.copytree(OUTILS, jeu / 'outils', ignore=shutil.ignore_patterns('vu0', 'vu1', '__pycache__'))
        for nom in ('VERSION', 'Spartan.sh', 'Spartan.cmd'): shutil.copy(os.path.join(JEU, nom), jeu)
        shutil.copy(os.path.join(RACINE, 'setup.cmd' if WINDOWS else 'setup.sh'), ici)
    # les seules étapes qui demandent le vrai disque : ses programmes graphiques, et les adresses de ses fonctions
    (jeu / 'outils' / 'programmes-vu.py').write_text('print("pas de programmes graphiques dans le faux jeu")\n')
    (jeu / 'outils' / 'entries.txt').write_text('')
    programme = programme_ps2()
    compte = 0x100000 + programme.index(struct.pack('<I', COMPTE | 60)) - 0x100    # le programme est chargé en 0x100000, à partir de l'octet 0x100 de son fichier
    (jeu / 'outils' / 'pas-de-temps.pnach').write_text(''.join(    # les vraies instructions à deux versions sont celles du vrai jeu : ici, une seule, du faux
        f'patch=1,EE,E001000{double},extended,{DRAPEAU:08X}\npatch=1,EE,2{compte:07X},extended,{COMPTE | nombre:08X}\n' for double, nombre in ((1, 120), (0, 60))))
    disque.write_bytes(image_disque({'SYSTEM.CNF': b'BOOT2 = cdrom0:\\SLES_533.93;1\r\nVER = 1.01\r\nVMODE = PAL\r\n', 'SLES_533.93': programme}))
    if APPIMAGE:
        os.environ['LD_LIBRARY_PATH'] = str(appdir / 'usr' / 'lib')    # les essais lancent le programme directement, sans AppRun : SDL2 et shaderc sont là
        r = lance_appimage(appdir, '--prepare', f'--game={disque}', avant=ici / 'avant.txt')
        return r, str(appdir / 'recompdata'), str(disque)
    commande = ['cmd', '/d', '/c', 'setup.cmd', '-Yes', '-NoTextures', '-Work'] if WINDOWS else [str(ici / 'setup.sh'), '--yes', '--no-textures', '--work']
    env = {**os.environ, 'SPARTAN_SANS_PAUSE': '1', 'SPARTAN_MENU': str(ici / 'menu'), 'LANGUE': 'en'}    # l'entrée du menu va là, pas chez celui qui lance ce test
    r = subprocess.run([*commande, travail], cwd=ici, env=env, capture_output=True, encoding='oem' if WINDOWS else 'utf-8', errors='replace', stdin=subprocess.DEVNULL)
    return r, os.path.join(travail, 'resultat'), str(disque)


def test_tout_se_construit(construit):
    r, resultat, _ = construit
    assert r.returncode == 0, r.stdout[-6000:] + r.stderr[-6000:]
    attendus = {'windows/ps2run.exe', 'Spartan.exe'} if WINDOWS else {'linux/ps2run'} if APPIMAGE else {'linux/ps2run', 'windows/ps2run.exe'}
    with open(os.path.join(resultat, 'version.txt'), encoding='utf-8') as f:
        assert set(re.findall(r'^[0-9a-f]{64}  (\S+)$', f.read(), re.M)) == attendus


@pytest.mark.skipif(not APPIMAGE, reason='pas une AppImage')
def test_l_appimage_n_ecrit_que_dans_recompdata(construit):
    """RecompLauncher remplace tout le reste à chaque version, et ne sait ni garder ni effacer ce qui serait ailleurs"""
    r, donnees, disque = construit
    appdir = Path(donnees).parent
    avant = (Path(disque).parent / 'avant.txt').read_text(encoding='utf-8').splitlines()
    assert r.returncode == 0 and set(etat(appdir.parent)) ^ set(avant) == set()
    with open(appdir / 'recomplauncher.json', encoding='utf-8') as f: fiche = json.load(f)
    for d in fiche['prepare']['done']: assert os.path.isfile(d.replace('{data}', donnees))
    assert os.path.isfile(os.path.join(donnees, 'partie', 'keys.ini')) and not os.path.exists(os.path.join(donnees, 'cache', 'kit'))    # 400 Mo de sources, qui ne servent plus
    r = lance_appimage(appdir, '--prepare', f'--game={disque}')
    assert r.returncode == 0 and [x for x in r.stdout.splitlines() if x.startswith('progress')] == ['progress 0.01 Checking', 'progress 1 Already built'], r.stdout + r.stderr


@pytest.mark.skipif(not APPIMAGE, reason='pas une AppImage')
def test_l_appimage_en_un_seul_fichier(tmp_path):
    """comme chez un joueur sans lanceur ; sans FUSE, elle se déplie elle-même"""
    r = subprocess.run([os.path.abspath(APPIMAGE), '--version'], capture_output=True, encoding='utf-8', env={**os.environ, 'APPIMAGE_EXTRACT_AND_RUN': '1', 'HOME': str(tmp_path), 'LANGUE': 'en'})
    assert r.stdout.startswith('Spartan-forever ') and 'version unknown' in r.stdout    # rien n'est encore construit dans ce dossier personnel


@pytest.mark.skipif(bool(APPIMAGE), reason='une AppImage ne met rien dans le menu')
def test_tout_est_en_place(construit):
    """le programme dans le dossier du jeu, et de quoi le lancer"""
    r, _, disque = construit
    jeu = os.path.join(os.path.dirname(disque), 'Spartan-PC')
    assert 'All done' in r.stdout and all(os.path.isfile(os.path.join(jeu, f)) for f in (('windows/ps2run.exe', 'Spartan.exe') if WINDOWS else ('linux/ps2run', 'Spartan-forever.desktop')))
    v = subprocess.run(['cmd', '/d', '/c', 'Spartan.cmd', '--version'] if WINDOWS else [os.path.join(jeu, 'Spartan.sh'), '--version'], cwd=jeu, capture_output=True, encoding='utf-8', errors='replace')
    assert v.returncode == 0 and v.stdout.startswith('Spartan-forever '), v.stdout + v.stderr


def test_le_programme_tourne(construit, tmp_path):
    """sans fenêtre, sans son et sans carte graphique"""
    _, resultat, disque = construit
    programme = os.path.join(resultat, 'windows', 'ps2run.exe') if WINDOWS else os.path.join(resultat, 'linux', 'ps2run')
    r = subprocess.run([programme, '--disc', disque, '--game-dir', str(tmp_path), '--no-record', '--frames', '30'], cwd=tmp_path, capture_output=True, encoding='utf-8', errors='replace',
                       timeout=120, env={**os.environ, 'PS2_GS': 'cpu', 'SDL_AUDIODRIVER': 'dummy'})
    assert r.returncode == 0 and 'stopped after 30 frames' in r.stdout + r.stderr, r.stdout + r.stderr


@pytest.mark.parametrize('echelle', [1, 2])
def test_image_entiere(construit, tmp_path, echelle):
    """les 448 lignes que le jeu dessine, moins les 4 du bas, et non les 224 qu'il en tire pour une télévision ; avec PCSX2 et Direct3D 11 sous Windows, Vulkan sous Linux"""
    _, resultat, disque = construit
    programme = os.path.join(resultat, 'windows', 'ps2run.exe') if WINDOWS else os.path.join(resultat, 'linux', 'ps2run')
    prises = [15, 35, *range(39, 49)]
    r = subprocess.run([programme, '--disc', disque, '--game-dir', str(tmp_path), '--no-record', '--frames', '50', '--frames-dir', str(tmp_path), '--frame-every', '1000000',
                        *(mot for n in prises for mot in ('--frame-at', str(n)))], cwd=tmp_path, capture_output=True, encoding='utf-8', errors='replace', timeout=300,
                       env={**os.environ, 'PS2_GS': 'pcsx2', 'PS2_GS_API': 'd3d11' if WINDOWS else 'vulkan', 'PS2_SCALE': str(echelle), 'SDL_AUDIODRIVER': 'dummy'})
    assert r.returncode == 0 and "the game's whole pictures are shown" in r.stdout + r.stderr, r.stdout + r.stderr
    vues = {}
    for n in prises:    # chaque ligne de l'image : ses couleurs, une seule partout
        with open(tmp_path / f'frame_{n:05}.ppm', 'rb') as f:
            entete, taille, _, points = f.read().split(b'\n', 3)
        largeur, hauteur = map(int, taille.split())
        lignes = [points[y * largeur * 3:(y + 1) * largeur * 3] for y in range(hauteur)]
        assert entete == b'P6' and largeur == 512 * echelle
        vues[n] = [tuple(ligne[:3]) if ligne == ligne[:3] * largeur else None for ligne in lignes]
    def raies(blanc): return [(blanc,) * 3 if y // echelle % 2 == 0 else (0, 0, 0) for y in range(444 * echelle)]
    assert vues[15] == raies(255)
    assert vues[35] in (raies(127), raies(128))
    # puis les demi-images, sans aucun reste des images d'avant. Le kit laisse alors des lignes noires tout en haut : le vrai jeu n'en montre qu'une image par chargement
    haut, vert = 2 * echelle, [(0, 255, 0)] * (446 * echelle)
    assert vues[48][haut:] == vert and all(vue in (raies(127), raies(128)) or vue[haut:] == vert for n, vue in vues.items() if n > 38)


@pytest.mark.parametrize('echelle', [1, 2])
def test_sol_en_perspective(construit, tmp_path, echelle):
    """un décor filtré de loin et avec sa profondeur, sous les réglages des lanceurs : le compilateur de shaders de Wine ne sait pas le faire, celui de Windows doit"""
    _, resultat, disque = construit
    programme = os.path.join(resultat, 'windows', 'ps2run.exe') if WINDOWS else os.path.join(resultat, 'linux', 'ps2run')
    r = subprocess.run([programme, '--disc', disque, '--game-dir', str(tmp_path), '--no-record', '--frames', '75', '--frames-dir', str(tmp_path), '--frame-every', '1000000', '--frame-at', '72'],
                       cwd=tmp_path, capture_output=True, encoding='utf-8', errors='replace', timeout=300,
                       env={**os.environ, 'PS2_GS': 'pcsx2', 'PS2_GS_API': 'd3d11' if WINDOWS else 'vulkan', 'PS2_SCALE': str(echelle), 'SDL_AUDIODRIVER': 'dummy',
                            'PS2_GS_FIXES': 'mipmap=0,trilinearFiltering=2,anisotropy=16'})
    assert r.returncode == 0, r.stdout + r.stderr
    with open(tmp_path / 'frame_00072.ppm', 'rb') as f:
        _, taille, _, points = f.read().split(b'\n', 3)
    largeur, hauteur = map(int, taille.split())
    lignes = [[tuple(points[i:i + 3]) for i in range(y * largeur * 3, (y + 1) * largeur * 3, 3)] for y in range(hauteur)]
    assert not any(p[0] > 200 and p[1] < 60 and p[2] > 200 for ligne in lignes for p in ligne)    # rien ne reste du fond : le sol couvre tout
    def proche(p, couleur): return all(abs(a - b) <= 6 for a, b in zip(p, couleur))
    pres = [p for ligne in lignes[hauteur * 3 // 4:] for p in ligne]    # de près, les deux couleurs, nettes, à parts à peu près égales
    assert all(.25 < sum(proche(p, c) for p in pres) / len(pres) < .6 for c in (CLAIR, FONCE))


def image_unie(chemin, couleur):
    """un PNG de 64 × 64 points, tous de cette couleur ; 128 veut dire opaque sur PS2"""
    def bloc(nom, dedans): return struct.pack('>I', len(dedans)) + nom + dedans + struct.pack('>I', zlib.crc32(nom + dedans))
    points = zlib.compress((b'\0' + bytes([*couleur, 128]) * 64) * 64)
    chemin.parent.mkdir(exist_ok=True)
    chemin.write_bytes(b'\x89PNG\r\n\x1a\n' + bloc(b'IHDR', struct.pack('>2I5B', 64, 64, 8, 6, 0, 0, 0)) + bloc(b'IDAT', points) + bloc(b'IEND', b''))


@pytest.mark.parametrize('boutons, couleur, phrase', [('playstation', (200, 40, 40), PHRASE), ('xbox', (40, 40, 200), b'LB + RB, LT ou RT ; HELL2, L23')])
def test_boutons_de_la_manette(construit, tmp_path, boutons, couleur, phrase):
    """les images et les mots changent ensemble : celles du pack, ou celles de PS2_TEX_BUTTONS qui portent le même nom"""
    _, resultat, disque = construit
    programme = os.path.join(resultat, 'windows', 'ps2run.exe') if WINDOWS else os.path.join(resultat, 'linux', 'ps2run')
    image_unie(tmp_path / 'pack' / f'{DAMIER}.png', (200, 40, 40))
    image_unie(tmp_path / 'boutons' / f'{DAMIER}.png', (40, 40, 200))
    place = 0x100400 + programme_ps2().index(PHRASE) - 0x500    # le programme est chargé en 0x100000, à partir de l'octet 0x100 de son fichier
    r = subprocess.run([programme, '--disc', disque, '--game-dir', str(tmp_path), '--no-record', '--frames', '75', '--frames-dir', str(tmp_path), '--frame-every', '1000000', '--frame-at', '72'],
                       cwd=tmp_path, capture_output=True, encoding='utf-8', errors='replace', timeout=300,
                       env={**os.environ, 'PS2_GS': 'pcsx2', 'PS2_GS_API': 'd3d11' if WINDOWS else 'vulkan', 'SDL_AUDIODRIVER': 'dummy', 'PS2_PEEK': f'{place:X},20',
                            'PS2_TEX_PACK': str(tmp_path / 'pack'), 'PS2_TEX_BUTTONS': str(tmp_path / 'boutons'), 'PS2_BUTTONS': boutons})
    dit = r.stdout + r.stderr
    assert r.returncode == 0 and 'texture pack: 1 replacements' in dit, dit
    with open(tmp_path / 'frame_00072.ppm', 'rb') as f:
        _, taille, _, points = f.read().split(b'\n', 3)
    bas = points[-int(taille.split()[0]) * 3 * 40:]
    assert all(abs(a - b) <= 6 for i in range(0, len(bas), 3) for a, b in zip(bas[i:i + 3], couleur)), bas[:12]
    memoire = memoire_lue(dit)
    assert b''.join(struct.pack('<I', memoire[place + i]) for i in range(0, 32, 4)).rstrip(b'\0') == phrase


@pytest.mark.skipif(bool(APPIMAGE), reason="l'AppImage ne fait que le programme Linux")
def test_la_bonne_puce_graphique_sous_windows(construit):
    """les pilotes de NVIDIA et d'AMD donnent la puce rapide d'un portable aux programmes qui exportent ces deux noms"""
    with open(os.path.join(construit[1], 'windows', 'ps2run.exe'), 'rb') as f: programme = f.read()
    assert all(nom in programme for nom in (b'NvOptimusEnablement\0', b'AmdPowerXpressRequestHighPerformance\0'))


@pytest.mark.parametrize('pas', [60, 120])
def test_120_images(construit, tmp_path, pas):
    """deux fois plus d'images dans le même temps, et des pas deux fois plus courts : le jeu garde sa vitesse"""
    _, resultat, disque = construit
    programme = os.path.join(resultat, 'windows', 'ps2run.exe') if WINDOWS else os.path.join(resultat, 'linux', 'ps2run')
    r = subprocess.run([programme, '--disc', disque, '--game-dir', str(tmp_path), '--no-record', '--frames', '40', *(['--double-rate'] if pas == 120 else [])], cwd=tmp_path,
                       capture_output=True, encoding='utf-8', errors='replace', timeout=120, env={**os.environ, 'PS2_GS': 'cpu', 'SDL_AUDIODRIVER': 'dummy', 'PS2_PEEK': '57C170,A50'})
    dit = r.stdout + r.stderr
    cycles = int(re.search(r'stopped after 40 frames, (\d+) cycles', dit)[1])
    assert abs(cycles / 40 * pas - 294912000) < 3000000, dit    # une seconde de PlayStation 2, à 1 % près
    memoire = memoire_lue(dit)
    lus = [memoire[a] for a in HORLOGE]
    assert all(abs(lu - attendu) <= 4 for lu, attendu in zip(lus, horloge(pas))), [hex(v) for v in lus]    # le dernier chiffre des petits nombres peut changer
    assert memoire[TEMOIN] == pas and memoire[DRAPEAU] & 0xffff == (pas == 120)    # chaque cadence a pris sa version de l'instruction


@pytest.mark.skipif(WINDOWS or bool(APPIMAGE), reason='conteneur de Linux')
def test_un_conteneur_s_arrete_avec_ce_qui_l_a_lance(construit, tmp_path):
    """RecompLauncher tue tout le groupe d'un coup quand le joueur annule ; un conteneur n'en fait pas partie"""
    with open(os.path.join(OUTILS, 'construire.sh'), encoding='utf-8') as f: script = f.read()
    dans, image = re.search(r'^dans\(\) \{.*?^\}$', script, re.M | re.S)[0], re.search(r'^image=.*$', script, re.M)[0]
    essai = tmp_path / 'essai.sh'
    essai.write_text(f't="{tmp_path}"; iso="$t/essai.sh"; coeurs=1; mkdir -p "$t/linux/generated"; export VERROU="$t/verrou"; exec 9> "$VERROU"; flock 9\n{image}\n{dans}\n'
                     'dans "$t" bash -c "touch /work/parti; sleep 30; touch /work/fini"\n', encoding='utf-8')
    p = subprocess.Popen(['bash', str(essai)], process_group=0)
    for _ in range(100):
        if (tmp_path / 'parti').exists(): break
        time.sleep(.2)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    for _ in range(50):
        vivants = subprocess.run(['podman', 'ps', '--filter', f'volume={tmp_path}', '-q'], capture_output=True, encoding='utf-8').stdout
        if not vivants: break
        time.sleep(.2)
    assert (tmp_path / 'parti').exists() and vivants == ''


@pytest.mark.skipif(WINDOWS, reason='programme Linux')
def test_le_programme_linux_demarre_aussi_sur_un_systeme_plus_ancien(construit):
    """fait sous Fedora 45, il refusait de démarrer sur Ubuntu, Debian et le Steam Deck (glibc 2.44 demandée)"""
    programme = os.path.join(construit[1], 'linux', 'ps2run')
    def readelf(option):
        return subprocess.run(['readelf', option, '-W', programme], check=True, capture_output=True, encoding='utf-8', env={**os.environ, 'LC_ALL': 'C'}).stdout
    versions = readelf('--version-info')
    assert max(tuple(map(int, v.split('.'))) for v in re.findall(r'Name: GLIBC_([0-9.]+)', versions)) <= ((2, 35) if APPIMAGE else (2, 39))    # Ubuntu 22.04, ou Ubuntu 24.04 et Debian 13
    assert 'GLIBCXX' not in versions
    demandees = re.findall(r'NEEDED.*\[(.+)\]', readelf('--dynamic'))
    assert set(demandees) <= {'libSDL2-2.0.so.0', 'libm.so.6', 'libc.so.6', 'ld-linux-x86-64.so.2'}, demandees
