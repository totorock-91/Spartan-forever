#!/usr/bin/env python3
"""Copie l'image du disque en y nommant les touches de la manette Xbox : L1, L2, R1, R2 deviennent LB, LT, RB, RT dans les textes du jeu.

  python3 disque-xbox.py ["<image du disque>.iso"] ["<copie>.iso"]

Sans argument : l'image rangée dans le dossier du jeu ou juste au-dessus, copiée dans boutons-xbox/, où le lanceur la prend quand il
affiche les boutons Xbox. L'image d'origine est seulement lue. Sur btrfs, la copie ne prend presque pas de place."""
import glob, mmap, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures'))
from langue import dit

# les seules phrases affichées qui nomment ces touches (menu pause, « Liste des commandes ») ; les autres « L1 » ou « R2 » du disque sont des
# commentaires ou des noms internes. Chacune des 22 archives du disque a ses textes en 7 langues, et chaque langue nomme 22 touches.
PHRASES = (b'SHIELD_BUTTON SHIELD_BUTTON_BOTH CENTERED_SHIELD_BUTTON SWEEPING_SHIELD_BUTTON ROLL_BUTTON POWER_STAB_BUTTON POWER_SWIPE_BUTTON '
           b'POWER_BUTTON_BOTH CHARGED_ATTACK_BUTTON CHARGED_SWEEP_BUTTON CHARGED_BUTTON_BOTH BOW_BUTTON SHOT_GUN_BUTTON ARROWS_BUTTON_BOTH '
           b'POWER_BOW_BUTTON POWER_SHOTGUN_BUTTON CHARGED_BOW_BUTTON CHARGED_SHOTGUN_BUTTON').split()
ATTENDU = 22 * 7 * 22
TEXTE = re.compile(rb'\[(?:' + b'|'.join(PHRASES) + rb')\]\s*\{([^{}]{1,300})\}')
TOUCHE = re.compile(rb'(?<![A-Za-z0-9])[LR][12](?![A-Za-z0-9])')


def bon_disque(chemin):
    """le nom du programme du jeu européen est au début de l'image, dans le répertoire du disque"""
    with open(chemin, 'rb') as f: return b'SLES_533.93;1' in f.read(1 << 20)


def copie(source, but):
    with open(source, 'rb') as s, open(but, 'wb') as b:
        try:
            import fcntl; fcntl.ioctl(b, 0x40049409, s.fileno())        # FICLONE : les deux fichiers partagent leur contenu (btrfs, xfs)
        except (ImportError, OSError): shutil.copyfileobj(s, b, 1 << 24)


def main():
    jeu = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) > 1: source = sys.argv[1]
    else: source = next((f for d in (jeu, os.path.dirname(jeu)) for f in sorted(glob.glob(os.path.join(glob.escape(d), '*.[iI][sS][oO]'))) if bon_disque(f)), '')
    if not os.path.isfile(source): sys.exit(dit('Image du jeu européen (SLES-53393) introuvable : donnez son chemin.\n\n' + __doc__,
                                             'Image of the European game (SLES-53393) not found: give its path.\n\n  python3 disque-xbox.py ["<disc image>.iso"] ["<copy>.iso"]'))
    but = sys.argv[2] if len(sys.argv) > 2 else os.path.join(jeu, 'boutons-xbox', os.path.splitext(os.path.basename(source))[0] + ' (touches Xbox).iso')
    if os.path.exists(but) and os.path.samefile(source, but): sys.exit(dit("La copie doit porter un autre nom que l'image d'origine.", 'The copy needs another name than the original image.'))
    os.makedirs(os.path.dirname(os.path.abspath(but)), exist_ok=True); partiel = but + '.partiel'; n = 0
    try:
        copie(source, partiel)
        with open(partiel, 'r+b') as f, mmap.mmap(f.fileno(), 0) as m:
            for t in TEXTE.finditer(m):
                for x in TOUCHE.finditer(t.group(1)):
                    i = t.start(1) + x.start() + 1; m[i] = {ord('1'): ord('B'), ord('2'): ord('T')}[m[i]]; n += 1
            m.flush()
        if n != ATTENDU:
            sys.exit(dit(f"{n} touches trouvées au lieu de {ATTENDU} : ce n'est pas le disque SLES-53393, ou il est déjà modifié. Rien n'est gardé.",
                         f'{n} button names found in place of {ATTENDU}: this is not the disc SLES-53393, or it was changed already. Nothing is kept.'))
        os.replace(partiel, but)
    finally:
        if os.path.exists(partiel): os.remove(partiel)
    print(dit(f'{n} touches renommées : {but}', f'{n} button names changed: {but}'))


if __name__ == '__main__': main()
