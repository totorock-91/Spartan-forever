#!/usr/bin/env python3
"""Fait jouer les 14 missions et les 6 arènes du vrai jeu par un joueur qui tape au hasard, sans fenêtre, sans son et sans manette, et en garde des images.

  uv run --no-project --with pillow tests/missions.py <ps2run> "<image du disque>.iso" <carte mémoire> <dossier de sortie> [images de jeu par épreuve] [--120]

Avec --120, les épreuves se jouent à 120 images par seconde : deux fois plus d'images pour la même durée, et les mêmes touches aux mêmes moments.
À refaire après tout changement du kit ou d'une correction (sous Linux). La carte mémoire doit avoir tout débloqué ; seule sa copie sert. Écrit un dossier
par épreuve (journal.txt et huit images) et planche.jpg, à regarder : le programme ne voit que les arrêts et les images vides, pas une image fausse.
Ce n'est pas une partie jouée. Rien de tout cela ne doit aller en ligne : ce sont des images du jeu."""
import concurrent.futures
import glob
import os
import re
import shutil
import subprocess
import sys
import time

from PIL import Image, ImageStat

JEU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Spartan-PC')
DEBUT = 3000    # l'image de jeu où commence chaque épreuve : juste après la liste des missions, ou des arènes
# de l'allumage à cette liste, en 60 Hz ; une touche s'écrit <image de jeu>:<bouton>[:<durée>]
MENU = ['300:start', '600:cross', '900:down', '1000:cross', '1300:cross', '1600:cross', '1900:start', '2200:cross']
LISTES = {'mission': [*(f'{i}:down' for i in range(2750, 2841, 30)), '2900:cross'], 'arene': [*(f'{i}:down' for i in range(2750, 2811, 30)), '2880:cross']}


def touches(genre, rang, fin):
    """choisir l'épreuve, passer les scènes, puis se battre au hasard"""
    t, i = [f'{DEBUT + 10 + 60 * n}:right' for n in range(rang)], DEBUT + 30 + 60 * rang
    t += [f'{i}:cross']
    if genre == 'mission':
        t += [f'{i + 60}:cross']
        ronde, pas = [(0, 'start'), (24, 'cross'), (50, 'up:70'), (60, 'cross'), (90, 'cross'), (130, 'square'), (160, 'lup:80'), (170, 'cross'), (200, 'square'),
                      (230, 'cross'), (260, 'triangle')], 300
        depart = i + 480
    else:    # les réglages de l'arène, puis « commencer »
        for n, bouton in enumerate(['down'] * 3 + ['right'] * 4 + ['cross']): t += [f'{i + 60 + 20 * n}:{bouton}']
        t += [f'{i + 320}:cross']
        ronde, pas, depart = [(0, 'square'), (30, 'triangle'), (60, 'up:50'), (110, 'cross')], 140, i + 560
    return t + [f'{j + d}:{b}' for j in range(depart, fin, pas) for d, b in ronde]


def joue(programme, disque, carte, dossier, options, delai):
    """une session du jeu dans son propre dossier ; rend le journal et la durée"""
    partie = os.path.join(dossier, 'partie')
    os.makedirs(partie, exist_ok=True)
    shutil.copy(carte, os.path.join(partie, 'carte.ps2'))
    shutil.copy(os.path.join(JEU, 'outils', 'keys-depart.ini'), os.path.join(partie, 'keys.ini'))
    env = {k: v for k, v in os.environ.items() if not k.startswith(('PS2_', 'SDL_')) and k not in ('DISPLAY', 'WAYLAND_DISPLAY')}
    env |= {'SDL_AUDIODRIVER': 'dummy', 'PS2_PAD_NO_HARDWARE': '1', 'PS2_THREADS': '1', 'PS2_GS': 'pcsx2', 'PS2_SCALE': '1',
            'PS2_GS_FIXES': 'mipmap=0,trilinearFiltering=2,anisotropy=16', **{k: v for k, v in os.environ.items() if k in ('PS2_TEX_PACK', 'PS2_GS_API')}}
    commande = [programme, '--disc', disque, '--game-dir', partie, '--memcard', os.path.join(partie, 'carte.ps2'), '--widescreen', '--widescreen-patches',
                os.path.join(JEU, 'outils', '16-9.txt'), '--no-record', '--frames-dir', dossier, '--frame-every', '1000000', *options]
    debut = time.monotonic()
    with open(os.path.join(dossier, 'journal.txt'), 'wb') as f:
        try: code = subprocess.run(['nice', '-n', '15', *commande], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=delai).returncode
        except subprocess.TimeoutExpired: code = 'trop long'
    with open(os.path.join(dossier, 'journal.txt'), encoding='utf-8', errors='replace') as f: return code, f.read(), time.monotonic() - debut


def options(liste): return [mot for t in liste for mot in ('--press', t)]


def double(moment):
    """à 120 images par seconde, le même moment de l'épreuve tombe deux fois plus loin après son début, et une touche dure deux fois plus d'images"""
    image, bouton, *duree = moment.split(':')
    return ':'.join([str(2 * int(image) - DEBUT + 10), bouton, str(2 * int(duree[0] if duree else 6))])


def main():
    rapide, mots = '--120' in sys.argv, [m for m in sys.argv[1:] if m != '--120']
    if len(mots) not in (4, 5): sys.exit(__doc__)
    programme, disque, carte, sortie = map(os.path.abspath, mots[:4])
    images = int(mots[4]) if len(mots) > 4 else 9000    # 9 000 : deux minutes et demie de jeu
    fin, etats = DEBUT + images, os.path.join(sortie, 'etats')
    os.makedirs(etats, exist_ok=True)
    epreuves = [('mission', n) for n in range(14)] + [('arene', n) for n in range(6)]
    commun = (programme, disque, carte)

    def liste(genre):
        code, journal, _ = joue(*commun, os.path.join(sortie, f'liste-{genre}'), [*options(MENU + LISTES[genre]), '--save-state', f'{DEBUT - 10}:{etats}/{genre}', '--frames', str(DEBUT)], 180)
        if code or not os.path.exists(f'{etats}/{genre}'): sys.exit(f'La liste ({genre}) ne vient pas (code {code}) :\n' + '\n'.join(journal.splitlines()[-15:]))

    def epreuve(e):
        genre, rang = e
        dossier = os.path.join(sortie, f'{genre}-{rang + 1:02}')
        for f in glob.glob(os.path.join(glob.escape(dossier), '*.ppm')): os.remove(f)
        vues, appuis, arrivee = [DEBUT + n * images // 8 - 5 for n in range(1, 9)], touches(genre, rang, fin), fin
        if rapide: vues, appuis, arrivee = [2 * v - DEBUT + 10 for v in vues], [double(a) for a in appuis], 2 * fin - DEBUT + 10
        plus = ['--double-rate'] if rapide else []
        code, journal, duree = joue(*commun, dossier, ['--load-state', f'{etats}/{genre}', *plus, *options(appuis), *(mot for v in vues for mot in ('--frame-at', str(v))),
                                                       '--frames', str(arrivee)], 900)
        photos = sorted(glob.glob(os.path.join(glob.escape(dossier), '*.ppm')))
        ecarts = []
        for p in photos:
            with Image.open(p) as im: ecarts.append(max(ImageStat.Stat(im.convert('RGB')).stddev))
        arret = re.search(r'^\[ee\] (?:halted: (?!frame limit reached)|no translated code).*$', journal, re.M)    # cette limite est la fin normale
        juste = code == 0 and f'stopped after {arrivee} frames' in journal and not arret and len(photos) == 8 and sum(x > 8 for x in ecarts) >= 5
        print(f'{"bien" if juste else "ÉCHEC":5} {genre} {rang + 1:2}  {duree:5.0f} s, code {code}, {sum(x > 8 for x in ecarts)} images pleines sur {len(photos)} {arret.group(0) if arret else ""}', flush=True)
        return juste, photos

    debut = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max(len(os.sched_getaffinity(0)) // 2, 1)) as fils:
        list(fils.map(liste, LISTES))
        resultats = list(fils.map(epreuve, epreuves))
    planche = Image.new('RGB', (8 * 322, 20 * 182))
    for y, (_, photos) in enumerate(resultats):
        for x, p in enumerate(photos):
            with Image.open(p) as im: planche.paste(im.convert('RGB').resize((320, 180)), (x * 322, y * 182))
    planche.save(os.path.join(sortie, 'planche.jpg'), quality=88)
    ratees = sum(not juste for juste, _ in resultats)
    print(f'{20 - ratees} épreuves sur 20 en {time.monotonic() - debut:.0f} s. À regarder : {sortie}/planche.jpg')
    sys.exit(ratees > 0)


if __name__ == '__main__': main()
