"""La fenêtre de l'AppImage : l'image du disque, les textures, puis l'avancement. Elle lance la même étape que RecompLauncher, et rend 0 quand le jeu est prêt.

  fenetre.py <setup.sh>

Tout est à jour ? Elle ne s'ouvre pas. Sans écran, l'étape écrit dans le terminal."""
import atexit, os, queue, shutil, signal, subprocess, sys, threading

DONNEES = os.environ['RECOMPLAUNCHER_DATA']; DISQUE, TEXTURES = os.path.join(DONNEES, 'disque.txt'), os.path.join(DONNEES, 'textures.sha256')
LANGUE = next((v for v in (os.environ.get(n, '') for n in ('LANGUE', 'LC_ALL', 'LC_MESSAGES', 'LANG')) if v), 'en')


def dit(francais, anglais): return francais if LANGUE.startswith('fr') else anglais


def lit_disque():
    try:
        with open(DISQUE, encoding='utf-8', errors='surrogateescape') as f: chemin = f.read().strip('\n')
    except OSError: return ''
    return chemin if os.path.isfile(chemin) else ''


class Etape:
    """setup.sh --prepare dans son propre groupe, pour pouvoir tout arrêter d'un coup ; ses lignes arrivent dans une file, puis son code"""
    def __init__(self, disque, textures):
        self.lignes, self.dernieres, self.code = queue.Queue(), [], None
        self.p = subprocess.Popen(['bash', sys.argv[1], '--prepare', f'--game={disque}', *(['--textures'] if textures else [])], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, encoding='utf-8', errors='replace', start_new_session=True)
        threading.Thread(target=self.ecoute, daemon=True).start()
        atexit.register(self.arrete)  # quelle que soit la façon dont la fenêtre disparaît, rien ne continue derrière

    def ecoute(self):
        for ligne in self.p.stdout: self.lignes.put(ligne.rstrip('\n'))
        self.lignes.put(self.p.wait())

    def suite(self, attend=None):
        """('avance', part, texte), ('fin', code), ou None si rien n'est encore arrivé"""
        while True:
            try: x = self.lignes.get(timeout=attend) if attend else self.lignes.get_nowait()
            except queue.Empty: return None
            if isinstance(x, int): self.code = x; return 'fin', x
            if x.startswith('progress '): _, part, texte = x.split(' ', 2); return 'avance', float(part), texte
            if x.strip() and not x.startswith('wrong-input'): self.dernieres = [*self.dernieres[-7:], x]

    def arrete(self):
        if self.p.returncode is not None: return
        try: os.killpg(self.p.pid, signal.SIGKILL)
        except ProcessLookupError: pass


def choisit_fichier(racine):
    """la fenêtre de fichiers du bureau si elle est là, sinon celle de Tk"""
    titre = dit("L'image du disque européen (SLES-53393)", 'The image of the European disc (SLES-53393)')
    for nom, mots in (('kdialog', ['--title', titre, '--getopenfilename', os.path.expanduser('~'), '*.iso *.ISO']),
                      ('zenity', ['--file-selection', '--title', titre, '--file-filter', '*.iso *.ISO'])):
        if shutil.which(nom): return subprocess.run([nom, *mots], capture_output=True, encoding='utf-8', errors='surrogateescape').stdout.strip('\n')
    from tkinter import filedialog
    return filedialog.askopenfilename(parent=racine, title=titre, filetypes=[('ISO', '*.iso *.ISO')]) or ''


def fenetre(disque, etape):
    import tkinter as tk
    from tkinter import ttk
    r = tk.Tk(className='spartan-forever'); r.title('Spartan-forever'); r.resizable(False, False); ttk.Style().theme_use('clam')
    c = ttk.Frame(r, padding=24); c.grid()
    choix, textures, texte, pret = tk.StringVar(value=disque), tk.BooleanVar(value=os.path.exists(TEXTURES)), tk.StringVar(), [False]
    ttk.Label(c, text='Spartan: Total Warrior', font=('TkDefaultFont', 18, 'bold')).grid(columnspan=2, sticky='w')
    ttk.Label(c, wraplength=640, text=dit("Le jeu se construit ici, depuis l'image de votre disque PlayStation 2 européen (SLES-53393, un fichier .iso). Quelques minutes la première fois, sans rien télécharger.",
                                          'The game is built here, from the image of your European PlayStation 2 disc (SLES-53393, an .iso file). A few minutes the first time, and nothing to download.')
              ).grid(columnspan=2, sticky='w', pady=(6, 16))
    champ = ttk.Entry(c, textvariable=choix, width=58, state='readonly'); champ.grid(row=2, column=0, sticky='we')
    parcourt = ttk.Button(c, text=dit('Choisir…', 'Choose…')); parcourt.grid(row=2, column=1, padx=(8, 0))
    coche = ttk.Checkbutton(c, variable=textures, text=dit('Textures quatre fois plus grandes, et boutons Xbox : une demi-heure de plus sur un PC rapide, 3 Go',
                                                          'Textures four times larger, and the Xbox buttons: half an hour more on a fast PC, 3 GB')); coche.grid(columnspan=2, sticky='w', pady=12)
    barre = ttk.Progressbar(c, maximum=100, length=520); barre.grid(columnspan=2, sticky='we')
    ttk.Label(c, textvariable=texte, wraplength=640, justify='left').grid(columnspan=2, sticky='w', pady=(6, 12))
    action = ttk.Button(c); action.grid(columnspan=2, sticky='e')

    def repos():
        nonlocal etape
        etape = None; action.config(text=dit('Construire et jouer', 'Build and play'), command=lance, state='normal' if choix.get() else 'disabled')
        for w in (parcourt, coche): w.config(state='normal')

    def choisit():
        f = choisit_fichier(r)
        if f: choix.set(f); texte.set(''); repos()

    def lance():
        nonlocal etape
        etape = Etape(choix.get(), textures.get()); travaille()

    def travaille():
        action.config(text=dit('Annuler', 'Cancel'), command=annule, state='normal')
        for w in (parcourt, coche): w.config(state='disabled')
        suit()

    def annule(): etape.arrete(); texte.set(dit('Annulé. Ce qui est déjà fait reste.', 'Cancelled. What is done already stays.')); repos()

    def suit():
        while etape and (x := etape.suite()):
            if x[0] == 'avance': barre['value'] = x[1] * 100; texte.set(x[2])
            elif x[1] == 0:
                with open(DISQUE, 'w', encoding='utf-8', errors='surrogateescape') as f: f.write(choix.get() + '\n')
                pret[0] = True; r.destroy(); return
            else: barre['value'] = 0; texte.set('\n'.join(etape.dernieres[-6:])); repos(); return
        if etape: r.after(100, suit)

    def ferme():
        if etape: etape.arrete()
        r.destroy()

    parcourt.config(command=choisit); r.protocol('WM_DELETE_WINDOW', ferme)
    if etape: travaille()
    else: repos()
    r.mainloop()
    return 0 if pret[0] else 1


def main():
    disque, etape, parts = lit_disque(), None, set()
    if disque:  # comme RecompLauncher : tant que le nombre ne bouge pas, l'étape vérifie, et il n'y a rien à montrer
        etape = Etape(disque, os.path.exists(TEXTURES))
        while len(parts) < 2:
            x = etape.suite(attend=3600)
            if x is None or x[0] == 'fin': break
            if x[1] < 1: parts.add(x[1])
        if etape.code == 0: return 0
        if etape.code is not None: etape = None  # la même erreur reviendra dans la fenêtre, avec sa raison
    if not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        if etape: etape.arrete()
        print(dit('Pas d\'écran : construisez d\'abord avec --prepare --game=<image>.iso', 'No screen: first build with --prepare --game=<image>.iso'), file=sys.stderr)
        return 1
    return fenetre(disque, etape)


if __name__ == '__main__':
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(s, lambda *_: sys.exit(1))
    sys.exit(main())
