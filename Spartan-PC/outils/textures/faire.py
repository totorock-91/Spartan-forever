#!/usr/bin/env python3
"""Fait le pack de textures ×4 de bout en bout. textures.sh (Linux) et textures.ps1 (Windows) l'appellent, une fois Python et les
téléchargements prêts.

  faire.py "<image du disque>.iso" <GSTables.cpp> <modèle> <dossier de travail>

<modèle> : l'archive .zip de Real-ESRGAN, ou un autre modèle ncnn de même forme (son chemin, sans .param). Un calcul interrompu reprend où il
s'était arrêté : textures/ n'apparaît dans le dossier de travail qu'à la fin, quand tout est prêt."""
import csv, json, os, shutil, subprocess, sys, time
from langue import dit

ICI = os.path.dirname(os.path.abspath(__file__))


def outil(nom, *mots, **options):
    return subprocess.Popen([sys.executable, '-X', 'utf8', os.path.join(ICI, nom), *map(str, mots)], **options)


def attend(nom, processus):
    if processus.wait(): sys.exit(dit(f'{nom} a échoué (code {processus.returncode}) : le message est au-dessus.', f'{nom} failed (code {processus.returncode}): the message is above.'))


def part_faite(t, images):
    """la part des points déjà agrandis : les grandes images comptent plus que les petites"""
    faites = sum(m['w'] * m['h'] for m in images if os.path.exists(os.path.join(t, 'raw', m['id'] + '.rgb.png')))
    return faites / max(sum(m['w'] * m['h'] for m in images), 1)


def agrandit(t, taches):
    """plusieurs programmes à la fois, chacun avec son journal ; si l'un d'eux échoue, montre la fin du sien"""
    with open(os.path.join(t, 'manifest.json'), encoding='utf-8') as f: images = json.load(f)
    lances, debut, depart, dite = [], time.monotonic(), part_faite(t, images), 0
    for i in range(taches):
        journal = os.path.join(t, f'agrandir-{i}.log')
        with open(journal, 'wb') as f: lances.append((outil('agrandir.py', t, os.path.join(t, 'modele.onnx'), i, taches, 4, stdout=f, stderr=subprocess.STDOUT), journal))
    while any(p.poll() is None for p, _ in lances):    # une demi-heure sans rien dire, et on le croirait bloqué
        time.sleep(1); part = part_faite(t, images)
        if part >= dite + .05:
            reste = (time.monotonic() - debut) / max(part - depart, 1e-9) * (1 - part) / 60; dite = int(part * 20) / 20
            print(dit(f'   {part:.0%}, encore {reste:.0f} minutes environ', f'   {part:.0%}, about {reste:.0f} more minutes'), flush=True)
    codes = [p.wait() for p, _ in lances]
    for code, (_, journal) in zip(codes, lances):
        if code:
            with open(journal, encoding='utf-8', errors='replace') as f: print(*f.read().splitlines()[-20:], sep='\n', file=sys.stderr)
            sys.exit(dit(f"L'agrandissement a échoué (code {code}). Tout est dans {journal}. Relancez : ce qui est déjà fait reste.",
                         f'The enlargement failed (code {code}). All of it is in {journal}. Start again: what is done already stays.'))


def liste_des_noms(t):
    """png/noms.csv : pour chaque image, ses noms dans le pack et les archives du disque où elle se trouve"""
    with open(os.path.join(t, 'manifest.json'), encoding='utf-8') as f: images = json.load(f)
    with open(os.path.join(t, 'png', 'noms.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(['image PNG', "taille d'origine", 'niveau de détail', 'nom PCSX2 (fichier du pack)', 'présente dans'])
        for m in sorted(images, key=lambda m: m['id'].lower()):
            for niveau, nom in m['names']: w.writerow([m['id'] + '.png', f"{m['w']}x{m['h']}", niveau, nom, ' '.join(sorted({p.split(':')[0] for p in m['paths']}))])


def main():
    if len(sys.argv) != 5 or not os.path.isfile(sys.argv[1]): sys.exit(__doc__)
    iso, tables, modele, t = sys.argv[1:]; onnx, pack = os.path.join(t, 'modele.onnx'), os.path.join(t, 'textures')
    if os.path.exists(pack): sys.exit(dit(f"{pack} existe déjà : déplacez-le d'abord.", f'{pack} is already there: move it away first.'))
    if not os.path.isfile(modele if modele.lower().endswith('.zip') else modele + '.param'):
        sys.exit(dit(f'Modèle introuvable : {modele} (donnez son chemin sans .param)', f'Model not found: {modele} (give its path without .param)'))
    coeurs = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 1
    print('== 1/4 extraction', flush=True)
    p = outil('extraire.py', iso, tables, t, stdout=subprocess.PIPE, encoding='utf-8'); print(*p.communicate()[0].splitlines()[:2], sep='\n', flush=True); attend('extraire.py', p)
    print(dit('== 2/4 agrandissement x4 (journaux : ', '== 2/4 enlargement x4 (logs: ') + os.path.join(t, 'agrandir-*.log') + ')', flush=True)
    if not os.path.exists(onnx): attend('modele.py', outil('modele.py', modele, onnx + '.partiel')); os.replace(onnx + '.partiel', onnx)
    agrandit(t, max(coeurs // 5, 1))
    print('== 3/4 pack', flush=True)
    shutil.rmtree(pack + '.partiel', ignore_errors=True)  # celui d'un essai interrompu
    attend('pack.py', outil('pack.py', t, pack + '.partiel', os.path.join(t, 'png'), (coeurs + 1) // 2)); liste_des_noms(t)
    print(dit('== 4/4 boutons Xbox', '== 4/4 Xbox buttons'), flush=True)
    attend('boutons.py', outil('boutons.py', os.path.join(t, 'png'), os.path.join(t, 'boutons-xbox')))
    os.replace(pack + '.partiel', pack)


if __name__ == '__main__': main()
