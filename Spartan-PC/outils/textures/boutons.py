#!/usr/bin/env python3
"""Dessine les boutons de la manette Xbox (A, B, X, Y) à la place des symboles PlayStation du jeu, dans le même style.

  uv run --with-requirements requirements.txt boutons.py [dossier des PNG] [dossier de sortie]
  (sans dossiers : textures-png et boutons-xbox du dossier du jeu)

Le jeu n'affiche des boutons qu'avec deux images : ICONS dans les menus, UI_PAGE1 pendant la partie. Croix devient A, Rond B, Carré X et
Triangle Y ; le reste de ces images n'est pas touché. La sortie est en .dds : le programme prend un .dds avant le .png du même nom, les
images d'origine restent donc en place dans textures/. Le lanceur y pose ou en retire ces fichiers selon la manette branchée."""
import os, struct, sys
import numpy as np
from PIL import Image

E = 4   # le pack est quatre fois plus grand que le jeu ; les mesures ci-dessous sont en pixels du jeu
F = 8   # chaque pixel du pack est la moyenne de 8 × 8 points

# image, ses noms dans le pack, cases des boutons (coin haut gauche, taille), disque dans la case (centre, rayon), ombre portée
IMAGES = [
    ('ICONS_7d9913', ['e70434af77888082-aa0ba14d565954fb-00001993', '182164057b1960f4-aa0ba14d565954fb-0000199b'],
     {'B': (0, 0), 'A': (32, 0), 'Y': (0, 32), 'X': (32, 32)}, 32, (17.4, 15.2), 12.3, True),
    ('UI_PAGE1_465b3e', ['f08d123555ccbb81-72ff57d7777ed48-0000221b', '6e641ba51f25a0ca-72ff57d7777ed48-00002213'],
     {'B': (192, 192), 'A': (224, 192), 'Y': (192, 224), 'X': (224, 224)}, 32, (16.0, 16.0), 12.0, False),
]
COULEURS = {'A': (96, 214, 62), 'B': (255, 58, 44), 'X': (58, 150, 255), 'Y': (255, 205, 30)}


def polygone(x, y, pts):
    """distance signée à un polygone (négative dedans)"""
    d = np.full(x.shape, 1e9); dedans = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        ex, ey = x1 - x0, y1 - y0; t = np.clip(((x - x0) * ex + (y - y0) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(x - x0 - t * ex, y - y0 - t * ey))
        if y0 != y1: dedans ^= ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * ex / ey)
    return np.where(dedans, -d, d)


def panse(x, y, g, h, d, b, r):
    """distance signée à un rectangle (gauche, haut, droite, bas) dont seuls les coins de droite sont arrondis"""
    cx, cy, mx, my = (g + d) / 2, (h + b) / 2, (d - g) / 2, (b - h) / 2; k = np.where(x > cx, r, 0)
    qx, qy = np.abs(x - cx) - mx + k, np.abs(y - cy) - my + k
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - k


def lettre(c, x, y):
    """distance signée à la lettre, haute de 14, centrée sur (0, 0)"""
    if c == 'A':
        return np.maximum(polygone(x, y, [(-6.6, 7), (-2.0, -7), (2.0, -7), (6.6, 7), (3.2, 7), (2.25, 3.9), (-2.25, 3.9), (-3.2, 7)]),
                          -polygone(x, y, [(0, -3.7), (1.45, 1.2), (-1.45, 1.2)]))
    if c == 'X':
        a = [(-6.4, -7), (-2.55, -7), (6.4, 7), (2.55, 7)]
        return np.minimum(polygone(x, y, a), polygone(x, y, [(-u, v) for u, v in a]))
    if c == 'Y':
        return polygone(x, y, [(-6.5, -7), (-2.75, -7), (0, -1.75), (2.75, -7), (6.5, -7), (1.7, 1.5), (1.7, 7), (-1.7, 7), (-1.7, 1.5)])
    plein = np.minimum(panse(x, y, -5.2, -7, 4.6, 0.6, 3.5), panse(x, y, -5.2, -0.6, 5.3, 7, 3.8))
    return np.maximum(plein, -np.minimum(panse(x, y, -1.9, -4.3, 1.5, -1.45, 1.42), panse(x, y, -1.9, 1.25, 2.1, 4.3, 1.52)))


def bouton(c, taille, centre, rayon, ombre):
    """une case du pack : couleurs et opacité, de 0 à 1"""
    n = taille * E * F; v = (np.arange(n) + .5) / (E * F); X, Y = np.meshgrid(v, v); x, y = X - centre[0], Y - centre[1]; r = np.hypot(x, y)
    bord = .5 / (E * F); couvre = lambda d: np.clip(.5 - d / (2 * bord), 0, 1)       # d < 0 : dedans
    # le disque : une bille sombre et brillante, éclairée d'en haut à gauche comme celles du jeu
    R = rayon - 1.0; nx, ny = x / R, y / R; nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lum = np.clip(-.42 * nx - .62 * ny + .66 * nz, 0, 1); gris = .125 + .31 * lum
    u, w = (nx + .43) * .84 + (ny + .66) * .54, -(nx + .43) * .54 + (ny + .66) * .84                                         # axes du reflet
    reflet = np.exp(-((u / .46) ** 2 + (w / .20) ** 2) ** 1.2); gris = gris + (.97 - gris) * .92 * reflet
    gris = gris + .10 * np.clip((np.hypot(nx, ny) - .80) / .2, 0, 1) * np.clip(.7 * nx + .7 * ny, 0, 1)                      # liseré en bas à droite
    rvb = np.repeat(gris[..., None], 3, 2) * np.array([.985, .99, 1.02])
    rvb *= couvre(r - R)[..., None]                                                                                        # contour noir
    # la lettre : sa couleur, un peu plus claire en haut, et un filet sombre autour
    k = rayon / 12.0; d = lettre(c, x / k, y / k) * k; arrondi = .35
    rvb *= (1 - .80 * np.clip(1 - np.maximum(d - arrondi, 0) / 1.0, 0, 1) ** 1.5)[..., None]
    teinte = np.array(COULEURS[c]) / 255 * (1.06 - .012 * (y / k + 7))[..., None]; m = couvre(d - .12)[..., None]
    rvb = np.clip(rvb * (1 - m) + np.clip(teinte, 0, 1) * m, 0, 1)
    a = couvre(r - rayon)
    if ombre:                                                                                                              # vers le bas à gauche
        q = np.hypot(x + 1.1, y - .9); o = .62 * np.clip((rayon + 2.6 - q) / 4.2, 0, 1) ** 1.6; a = a + (1 - a) * o
    # moyenne des 8 × 8 points, couleurs pesées par l'opacité pour ne pas éclaircir les bords
    m = taille * E; p = (rvb * a[..., None]).reshape(m, F, m, F, 3).mean((1, 3)); a = a.reshape(m, F, m, F).mean((1, 3))
    return p / np.maximum(a, 1e-6)[..., None], a


def dds(im):
    """DDS sans perte, le format que lit PCSX2"""
    h, w = im.shape[:2]
    return (struct.pack('<4s7I44x', b'DDS ', 124, 0x100F, h, w, w * 4, 0, 1) + struct.pack('<8I', 32, 0x41, 0, 32, 0xff, 0xff00, 0xff0000, 0xff000000)
            + struct.pack('<4I4x', 0x1000, 0, 0, 0) + im.tobytes())


def main():
    jeu = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    png = sys.argv[1] if len(sys.argv) > 1 else os.path.join(jeu, 'textures-png'); sortie = sys.argv[2] if len(sys.argv) > 2 else os.path.join(jeu, 'boutons-xbox')
    os.makedirs(sortie, exist_ok=True)
    for nom, noms, cases, taille, centre, rayon, ombre in IMAGES:
        im = np.asarray(Image.open(os.path.join(png, nom + '.png')).convert('RGBA')).copy()
        for c, (x, y) in cases.items():
            rvb, a = bouton(c, taille, centre, rayon, ombre); n = taille * E; z = im[y * E:y * E + n, x * E:x * E + n]
            z[..., :3] = (rvb * 255 + .5).astype(np.uint8); z[..., 3] = (a * 128 + .5).astype(np.uint8)                      # 128 : opaque sur PS2
        for n in noms:
            with open(os.path.join(sortie, n + '.dds'), 'wb') as f: f.write(dds(im))
        print(nom, '->', len(noms), '.dds')


if __name__ == '__main__': main()
