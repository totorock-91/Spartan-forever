"""L'installation des programmes, et la version que le jeu annonce."""
import os
import shutil
import subprocess

import pytest
from conftest import JEU

pytestmark = pytest.mark.skipif(os.name == 'nt', reason="l'installation se fait sous Linux")


def lance(*mots, **options):
    return subprocess.run([str(m) for m in mots], capture_output=True, encoding='utf-8', **options)


@pytest.fixture
def jeu(tmp_path):
    """le dossier du jeu dans son propre dépôt Git, comme chez le joueur"""
    ici = tmp_path / 'projet' / 'Spartan PC'
    (ici / 'outils').mkdir(parents=True)
    shutil.copy(os.path.join(JEU, 'VERSION'), ici)
    shutil.copy(os.path.join(JEU, 'Spartan.sh'), ici)
    for f in ('noter-version.sh', 'installer.sh', 'langue.sh'):
        shutil.copy(os.path.join(JEU, 'outils', f), ici / 'outils' / f)
    (ici / 'partie').mkdir()
    (ici / 'partie' / 'spartan.ps2').write_text('ma partie')
    (ici.parent / '.gitignore').write_text('linux/\nwindows/\nversion.txt\nancienne-version/\npartie/\ntextures*/\nboutons-xbox/\n')
    git = ['git', '-C', ici.parent, '-c', 'user.name=test', '-c', 'user.email=test@example.invalid']
    lance('git', 'init', '-q', '-b', 'main', ici.parent, check=True)
    lance(*git, 'add', '.', check=True)
    lance(*git, 'commit', '-q', '-m', 'jeu', check=True)
    return ici


@pytest.fixture
def travail(tmp_path, jeu):
    """travail(contenu) : le dossier de travail après une construction"""
    def fabrique(contenu):
        t = tmp_path / 'travail'
        for f in ('linux/ps2run', 'windows/ps2run.exe'):
            (t / 'resultat' / f).parent.mkdir(parents=True, exist_ok=True)
            (t / 'resultat' / f).write_text(f'{contenu} {f}')
            (t / 'resultat' / f).chmod(0o755)
        r = lance(jeu / 'outils' / 'noter-version.sh', t / 'resultat', 'kit123')
        assert r.returncode == 0, r.stderr
        return t
    return fabrique


def test_installation_et_version(jeu, travail):
    t = travail('neuf')
    r = lance(jeu / 'outils' / 'installer.sh', t)
    assert r.returncode == 0, r.stderr
    assert (jeu / 'linux' / 'ps2run').read_text() == 'neuf linux/ps2run' and os.access(jeu / 'linux' / 'ps2run', os.X_OK)
    commit = lance('git', '-C', jeu, 'rev-parse', 'HEAD').stdout.strip()
    v = lance(jeu / 'Spartan.sh', '--version')
    assert v.returncode == 0
    assert v.stdout.startswith('Spartan-forever ') and f'commit {commit}\n' in v.stdout and 'kit kit123' in v.stdout and 'est bien celui-là' in v.stdout
    assert (jeu / 'partie' / 'spartan.ps2').read_text() == 'ma partie' and not (jeu / 'ancienne-version').exists()


def test_fichiers_changes_depuis_le_commit(jeu, travail):
    (jeu / 'VERSION').write_text('9.9.9\n')
    assert 'avec des changements' in (travail('neuf') / 'resultat' / 'version.txt').read_text()


def test_ancienne_version_gardee(jeu, travail):
    lance(jeu / 'outils' / 'installer.sh', travail('un'))
    lance(jeu / 'outils' / 'installer.sh', travail('deux'))
    assert (jeu / 'ancienne-version' / 'linux' / 'ps2run').read_text() == 'un linux/ps2run'
    lance(jeu / 'outils' / 'installer.sh', travail('deux'))    # la même, installée deux fois : la plus ancienne reste
    assert (jeu / 'ancienne-version' / 'windows' / 'ps2run.exe').read_text() == 'un windows/ps2run.exe'
    assert (jeu / 'linux' / 'ps2run').read_text() == 'deux linux/ps2run'


def test_programmes_d_avant_version_txt(jeu, travail):
    """la version livrée avant ce script : elle est gardée aussi"""
    (jeu / 'linux').mkdir()
    (jeu / 'linux' / 'ps2run').write_text('livré à la main')
    assert lance(jeu / 'Spartan.sh', '--version').returncode == 1
    assert lance(jeu / 'outils' / 'installer.sh', travail('neuf')).returncode == 0
    assert (jeu / 'ancienne-version' / 'linux' / 'ps2run').read_text() == 'livré à la main'


def test_construction_inachevee_refusee(jeu, travail):
    t = travail('neuf')
    (t / 'resultat' / 'linux' / 'ps2run').write_text('coupé')
    r = lance(jeu / 'outils' / 'installer.sh', t)
    assert r.returncode == 1 and 'relancez construire.sh' in r.stderr and not (jeu / 'linux').exists()
    (t / 'resultat' / 'version.txt').unlink()
    assert lance(jeu / 'outils' / 'installer.sh', t).returncode == 1


def test_programme_change_apres_coup(jeu, travail):
    lance(jeu / 'outils' / 'installer.sh', travail('neuf'))
    (jeu / 'linux' / 'ps2run').write_text('autre')
    r = lance(jeu / 'Spartan.sh', '--version')
    assert r.returncode == 1 and "n'est pas celui" in r.stdout


def test_jeu_ouvert(jeu, travail):
    (jeu / 'linux').mkdir()
    shutil.copy(shutil.which('bash'), jeu / 'linux' / 'ps2run')    # « sleep » d'Ubuntu refuse de changer de nom
    p = subprocess.Popen([jeu / 'linux' / 'ps2run', '-c', 'read attend'], stdin=subprocess.PIPE)
    try:
        r = lance(jeu / 'outils' / 'installer.sh', travail('neuf'))
    finally:
        p.kill()
        p.wait()
    assert r.returncode == 1 and 'Le jeu est ouvert' in r.stderr


def test_boutons_apres_les_programmes(jeu, travail):
    """les programmes d'abord, les textures plus tard : le dossier des boutons existe déjà, vide"""
    t = travail('un')
    (jeu / 'boutons-xbox').mkdir()
    (t / 'boutons-xbox').mkdir()    # vide : un calcul arrêté avant la fin
    assert lance(jeu / 'outils' / 'installer.sh', t).returncode == 0
    (t / 'boutons-xbox' / 'a.dds').write_text('bouton')
    r = lance(jeu / 'outils' / 'installer.sh', t)
    assert r.returncode == 0 and 'boutons-xbox : copié' in r.stdout, r.stderr
    assert (jeu / 'boutons-xbox' / 'a.dds').read_text() == 'bouton'


def test_restes_de_la_2_0_0(jeu, travail):
    """son lanceur posait les boutons Xbox dans textures/, et gardait une copie du disque : sans ménage, la manette PlayStation aurait des boutons Xbox"""
    for d in ('textures', 'boutons-xbox'):
        (jeu / d).mkdir()
    for f in ('boutons-xbox/a.dds', 'textures/a.dds', 'boutons-xbox/b.dds'):
        (jeu / f).write_text('bouton')
    (jeu / 'textures' / 'b.dds').write_text('retouché')
    for f in ('Jeu (touches Xbox).iso', 'Seul (touches Xbox).iso'):
        (jeu / 'boutons-xbox' / f).write_text('copie')
    (jeu.parent / 'Jeu.iso').write_text('disque')
    r = lance(jeu / 'outils' / 'installer.sh', travail('neuf'))
    assert r.returncode == 0 and r.stdout.count('elle ne sert plus') == 1, r.stderr
    assert sorted(f.name for f in (jeu / 'textures').iterdir()) == ['b.dds']
    assert sorted(f.name for f in (jeu / 'boutons-xbox').iterdir()) == ['Seul (touches Xbox).iso', 'a.dds', 'b.dds']    # sans son original, une copie reste


def test_noms_qui_partagent_une_image(jeu, travail):
    """la moitié du pack : copiés un par un, ils prendraient deux fois plus de place"""
    t = travail('neuf')
    (t / 'textures').mkdir()
    (t / 'textures' / 'a.dds').write_text('image')
    os.link(t / 'textures' / 'a.dds', t / 'textures' / 'b.dds')
    assert lance(jeu / 'outils' / 'installer.sh', t).returncode == 0
    assert os.path.samefile(jeu / 'textures' / 'a.dds', jeu / 'textures' / 'b.dds')


def test_textures_du_joueur_gardees(jeu, travail):
    t = travail('neuf')
    for f in ('textures/a.png', 'png/a.png', 'boutons-xbox/a.dds'):
        (t / f).parent.mkdir()
        (t / f).write_text('calculé')
    (jeu / 'textures').mkdir()
    (jeu / 'textures' / 'a.png').write_text('retouché')
    assert lance(jeu / 'outils' / 'installer.sh', t).returncode == 0
    assert (jeu / 'textures' / 'a.png').read_text() == 'retouché'
    assert (jeu / 'textures-png' / 'a.png').read_text() == 'calculé' and (jeu / 'boutons-xbox' / 'a.dds').exists()
