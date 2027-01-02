"""Spartan.cmd et Spartan.exe sur un vrai Windows (dans la CI), avec un faux programme qui note comment il a été lancé."""
import os
import shutil
import subprocess
import time

import pytest
from bureau import lance as lance_cache
from conftest import AUTRE_DISQUE, DISQUE_EUROPEEN, JEU

pytestmark = pytest.mark.skipif(os.name != 'nt', reason='lanceur de Windows')

FAUX_PROGRAMME = '''
using System; using System.IO; using System.Collections;
class P { static int Main(string[] mots) {
  string ici = AppDomain.CurrentDomain.BaseDirectory;
  using (var f = new StreamWriter(ici + "lance.tmp")) {
    foreach (string m in mots) f.WriteLine("mot " + m);
    foreach (DictionaryEntry e in Environment.GetEnvironmentVariables()) if (((string)e.Key).StartsWith("PS2_")) f.WriteLine(e.Key + "=" + e.Value);
  }
  File.Move(ici + "lance.tmp", ici + "lance.txt");
  if (Array.IndexOf(mots, "--lent") >= 0) { System.Threading.Thread.Sleep(1000); File.WriteAllText(ici + "fini.txt", ""); }
  return Array.IndexOf(mots, "--panne") >= 0 ? 7 : 0;
} }
'''


@pytest.fixture(scope='session')
def programme(tmp_path_factory):
    d = tmp_path_factory.mktemp('programme')
    (d / 'p.cs').write_text(FAUX_PROGRAMME)
    csc = os.path.join(os.environ['WINDIR'], 'Microsoft.NET', 'Framework64', 'v4.0.30319', 'csc.exe')
    subprocess.run([csc, '/nologo', '/target:winexe', f'/out:{d / "ps2run.exe"}', str(d / 'p.cs')], check=True)
    return d / 'ps2run.exe'


@pytest.fixture
def jeu(tmp_path, programme):
    ici = tmp_path / "l'été & moi" / 'Spartan PC'
    for d in ('windows', 'textures', 'boutons-xbox', 'outils'):
        (ici / d).mkdir(parents=True)
    shutil.copy(os.path.join(JEU, 'Spartan.cmd'), ici)
    shutil.copy(os.path.join(JEU, 'VERSION'), ici)
    shutil.copy(os.path.join(JEU, 'outils', 'keys-depart.ini'), ici / 'outils')
    shutil.copy(programme, ici / 'windows')
    (ici.parent / 'Spartan.iso').write_bytes(DISQUE_EUROPEEN)

    class Jeu:
        dossier = ici
        note = ici / 'windows' / 'lance.txt'

        @staticmethod
        def mots():
            return [x[4:] for x in Jeu.note.read_text(encoding='utf-8').splitlines() if x.startswith('mot ')] if Jeu.note.exists() else []

        @staticmethod
        def lance(*mots, **env):
            # avec la dernière, que certains outils posent, cmd ne cherche plus dans le dossier courant
            propre = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PS2_', 'BOUTONS', 'NODEFAULTCURRENTDIRECTORY'))}
            Jeu.note.unlink(missing_ok=True)
            r = subprocess.run(['cmd', '/d', '/c', 'Spartan.cmd', *mots], cwd=ici, env={**propre, **env}, capture_output=True, encoding='oem',
                               stdin=subprocess.DEVNULL, timeout=60)
            for _ in range(100):    # « start » rend la main avant que le programme ait fini
                if r.returncode or Jeu.note.exists() or '--version' in mots:
                    break
                time.sleep(.1)
            r.lignes = Jeu.note.read_text(encoding='utf-8').splitlines() if Jeu.note.exists() else []
            r.mots = Jeu.mots()
            return r
    return Jeu


def test_installation_neuve(jeu):
    r = jeu.lance('--fullscreen')
    assert r.returncode == 0, r.stdout + r.stderr
    assert os.path.samefile(r.mots[r.mots.index('--disc') + 1], jeu.dossier.parent / 'Spartan.iso')
    assert r.mots[r.mots.index('--memcard') + 1] == str(jeu.dossier / 'partie' / 'spartan.ps2')
    assert r.mots[-1] == '--fullscreen'
    assert 'PS2_GS_FIXES=mipmap=0,trilinearFiltering=2,anisotropy=16' in r.lignes and 'PS2_GS_API=d3d11' in r.lignes
    assert f'PS2_TEX_PACK={jeu.dossier}\\textures' in r.lignes and f'PS2_TEX_BUTTONS={jeu.dossier}\\boutons-xbox' in r.lignes
    assert {'renderer = pcsx2', 'widescreen = on', 'mouse_stick = camera'} <= set((jeu.dossier / 'partie' / 'keys.ini').read_text().splitlines())


def test_boutons_choisis_par_le_joueur(jeu):
    """le programme reconnaît la manette ; BOUTONS passe avant elle"""
    assert 'PS2_BUTTONS=PlayStation' in jeu.lance(BOUTONS='PlayStation').lignes
    assert not [x for x in jeu.lance().lignes if x.startswith('PS2_BUTTONS')]


def test_reglages_du_joueur_jamais_remplaces(jeu):
    (jeu.dossier / 'partie').mkdir()
    (jeu.dossier / 'partie' / 'keys.ini').write_text('scale = 8\n')
    jeu.lance()
    assert (jeu.dossier / 'partie' / 'keys.ini').read_text() == 'scale = 8\n'


def test_programme_manquant(jeu):
    (jeu.dossier / 'windows' / 'ps2run.exe').unlink()
    r = jeu.lance()
    assert r.returncode == 1 and "Le jeu n'est pas encore construit" in r.stdout


def test_dans_la_langue_du_systeme(jeu):
    (jeu.dossier / 'windows' / 'ps2run.exe').unlink()
    assert jeu.lance(LANGUE='en').stdout.startswith('The game is not built yet')
    systeme = subprocess.run(['powershell.exe', '-NoProfile', '-Command', "(Get-ItemProperty 'HKCU:\\Control Panel\\International').LocaleName"],
                             check=True, capture_output=True, encoding='oem').stdout
    attendu = "Le jeu n'est pas encore construit" if systeme.startswith('fr') else 'The game is not built yet'
    assert jeu.lance(LANGUE='').stdout.startswith(attendu)    # une variable vide n'existe pas pour Windows


def test_disque_introuvable(jeu):
    (jeu.dossier.parent / 'Spartan.iso').unlink()
    r = jeu.lance()
    assert r.returncode == 1 and 'Image du disque introuvable' in r.stdout


def test_autres_disques_a_cote(jeu):
    """le premier fichier .iso venu n'est pas forcément le jeu"""
    (jeu.dossier / 'Autre (jeu) & cie.iso').write_bytes(AUTRE_DISQUE)
    r = jeu.lance()
    assert os.path.samefile(r.mots[r.mots.index('--disc') + 1], jeu.dossier.parent / 'Spartan.iso')


def test_la_taille_suffit(jeu):
    """le vrai disque se reconnaît sans lancer PowerShell, et passe avant une image d'une autre taille"""
    with open(jeu.dossier.parent / 'Vrai.iso', 'wb') as f:
        f.truncate(2199420928)
    r = jeu.lance(PATH=os.path.join(os.environ['WINDIR'], 'System32'))    # PowerShell n'est pas dans ce dossier
    (jeu.dossier.parent / 'Vrai.iso').unlink()
    assert r.mots[r.mots.index('--disc') + 1].endswith('Vrai.iso')


def test_seulement_un_autre_disque(jeu):
    (jeu.dossier.parent / 'Spartan.iso').write_bytes(AUTRE_DISQUE)
    r = jeu.lance()
    assert r.returncode == 1 and "Spartan.iso\" n'est pas l'image du jeu europeen, SLES-53393" in r.stdout and not r.mots


def test_version(jeu):
    (jeu.dossier / 'version.txt').write_text('commit abc\n')
    r = jeu.lance('--version')
    assert r.returncode == 0 and r.stdout.startswith('Spartan-forever ') and 'commit abc' in r.stdout and not r.mots


@pytest.fixture
def recomplauncher(jeu, tmp_path):
    """le jeu comme RecompLauncher le range : ce qui est construit dans son dossier, et le disque resté chez le joueur"""
    donnees, disque = jeu.dossier.parent / 'recompdata', tmp_path / 'mon disque & moi.iso'
    donnees.mkdir()
    for d in ('windows', 'textures'): (jeu.dossier / d).rename(donnees / d)
    (jeu.dossier.parent / 'Spartan.iso').rename(disque)
    jeu.note, jeu.donnees, jeu.disque, jeu.env = donnees / 'windows' / 'lance.txt', donnees, str(disque), {'RECOMPLAUNCHER': '1', 'RECOMPLAUNCHER_DATA': str(donnees)}
    return jeu


def test_depuis_recomplauncher(recomplauncher):
    """tout ce qui s'écrit va dans son dossier : ses mises à jour remplacent le reste"""
    jeu = recomplauncher
    r = jeu.lance('--disc', jeu.disque, '--fps', **jeu.env)
    assert r.returncode == 0 and {r.mots[i + 1] for i, m in enumerate(r.mots) if m == '--disc'} == {jeu.disque} and r.mots[-1] == '--fps', r.stdout + r.stderr
    assert r.mots[r.mots.index('--game-dir') + 1] == str(jeu.donnees / 'partie') and r.mots[r.mots.index('--memcard') + 1] == str(jeu.donnees / 'partie' / 'spartan.ps2')
    assert f'PS2_TEX_PACK={jeu.donnees}\\textures' in r.lignes and f'PS2_TEX_BUTTONS={jeu.donnees}\\boutons-xbox' in r.lignes
    assert (jeu.donnees / 'partie' / 'keys.ini').exists() and not (jeu.dossier / 'partie').exists() and '--fullscreen' not in r.mots
    assert '--fullscreen' in jeu.lance('--disc', jeu.disque, **jeu.env, RECOMPLAUNCHER_MODE='bigpicture').mots


def test_recomplauncher_dit_lui_meme_pourquoi(recomplauncher):
    """un code par raison, expliqué dans recomplauncher.json, et rien qui attende une touche"""
    jeu = recomplauncher
    assert jeu.lance('--disc', str(jeu.donnees / 'rien.iso'), **jeu.env).returncode == 21
    (jeu.donnees / 'windows' / 'ps2run.exe').unlink()
    assert jeu.lance('--disc', jeu.disque, **jeu.env).returncode == 20


@pytest.fixture(scope='session')
def lanceur(tmp_path_factory):
    """Spartan.exe, compilé comme dans construire.ps1, sans l'icône"""
    cxx = os.environ.get('CXX') or shutil.which('g++')
    if not cxx:
        assert 'CI' not in os.environ, 'g++ manque : Spartan.exe ne serait plus essayé'
        pytest.skip('CXX ne donne pas de compilateur (<dossier de travail>/kit/tools/portable/llvm-mingw/bin/clang++.exe)')
    exe = tmp_path_factory.mktemp('lanceur') / 'Spartan.exe'
    subprocess.run([cxx, '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror', '-municode', '-mwindows', '-static', os.path.join(JEU, 'outils', 'lanceur.cpp'),
                    '-o', str(exe)], check=True)
    return exe


@pytest.fixture
def double_clic(jeu, lanceur, monkeypatch):
    """double_clic(options) : Spartan.exe sur un bureau que personne ne voit ; rend son code de sortie et les messages qu'il a affichés"""
    shutil.copy(lanceur, jeu.dossier)
    for nom in [k for k in os.environ if k.upper().startswith(('PS2_', 'BOUTONS'))]:
        monkeypatch.delenv(nom)
    return lambda *mots: lance_cache(jeu.dossier / 'Spartan.exe', *mots)


def test_exe_lance_le_jeu_et_attend_sa_fin(jeu, double_clic):
    assert double_clic('--fullscreen', '--lent') == [0, []]
    assert (jeu.dossier / 'windows' / 'fini.txt').exists()    # Steam ne voit le jeu ouvert que tant que Spartan.exe l'est
    mots = jeu.mots()
    assert os.path.samefile(mots[mots.index('--disc') + 1], jeu.dossier.parent / 'Spartan.iso') and mots[-2:] == ['--fullscreen', '--lent']


def test_exe_montre_les_messages_de_spartan_cmd(jeu, double_clic):
    """sans attendre une touche dans une fenêtre que personne ne voit, et avec les accents du chemin"""
    (jeu.dossier / 'windows' / 'ps2run.exe').unlink()
    code, messages = double_clic()
    assert code == 1 and len(messages) == 1 and messages[0].startswith(f'Le jeu n\'est pas encore construit : il manque "{jeu.dossier}\\windows\\ps2run.exe"')


def test_exe_dit_que_le_jeu_s_est_arrete_sur_une_erreur(double_clic):
    assert double_clic('--panne') == [7, ["Le jeu s'est arrêté sur une erreur (7). Le dernier fichier de partie\\logs dit pourquoi."]]


def test_exe_parle_aussi_anglais(double_clic, monkeypatch):
    monkeypatch.setenv('LANGUE', 'en')
    assert double_clic('--panne') == [7, ['The game stopped on an error (7). The newest file in partie\\logs says why.']]


def test_exe_version(jeu, double_clic):
    (jeu.dossier / 'version.txt').write_text('commit abc\n')
    code, messages = double_clic('--version')
    assert code == 0 and len(messages) == 1 and 'commit abc' in messages[0] and not jeu.mots()
