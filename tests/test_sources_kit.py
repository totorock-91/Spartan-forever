"""Les sources du kit : toujours la bonne version et les bonnes corrections, même dans un ancien dossier de travail."""
import os
import subprocess

import pytest
from conftest import OUTILS

pytestmark = pytest.mark.skipif(os.name == 'nt', reason='la construction se fait sous Linux')
ENV = {**os.environ, 'GIT_AUTHOR_NAME': 'test', 'GIT_AUTHOR_EMAIL': 'test@example.invalid', 'GIT_COMMITTER_NAME': 'test',
       'GIT_COMMITTER_EMAIL': 'test@example.invalid', 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}


def git(dossier, *mots):
    return subprocess.run(['git', '-C', str(dossier), *mots], check=True, capture_output=True, encoding='utf-8', env=ENV).stdout


@pytest.fixture
def kit(tmp_path):
    """un petit kit de deux versions, et de quoi le préparer"""
    depot = tmp_path / 'depot'
    depot.mkdir()
    git(depot, 'init', '-q', '-b', 'main')
    versions = []
    for n in (1, 2):
        (depot / 'a.txt').write_text(f'un\ndeux\ntrois {n}\n')
        (depot / 'b.txt').write_text('b\n')
        git(depot, 'add', '.')
        git(depot, 'commit', '-q', '-m', f'version {n}')
        versions.append(git(depot, 'rev-parse', 'HEAD').strip())
    corrections = tmp_path / 'corrections'
    corrections.mkdir()

    def correction(nom, fichier, avant, apres, ensuite=''):
        n = 2 if ensuite else 1
        contexte = f' {ensuite}\n' if ensuite else ''    # la ligne qui suit, comme dans une vraie correction
        (corrections / f'{nom}.patch').write_text(f'--- a/{fichier}\n+++ b/{fichier}\n@@ -1,{n} +1,{n} @@\n-{avant}\n+{apres}\n{contexte}')

    def prepare(version, dossier='sources', source=depot):
        return subprocess.run([os.path.join(OUTILS, 'sources-kit.sh'), str(tmp_path / dossier), str(source), version, str(corrections)],
                              capture_output=True, encoding='utf-8', env=ENV)

    class Kit:
        pass
    k = Kit()
    k.versions, k.corrections, k.correction, k.prepare, k.depot = versions, corrections, correction, prepare, depot
    k.lit = lambda nom, dossier='sources': (tmp_path / dossier / nom).read_text()
    k.dossier = tmp_path / 'sources'
    correction('b', 'b.txt', 'b', 'b corrigé')
    return k


def test_premiere_preparation(kit):
    r = kit.prepare(kit.versions[0])
    assert r.returncode == 0, r.stderr
    assert (kit.lit('a.txt'), kit.lit('b.txt')) == ('un\ndeux\ntrois 1\n', 'b corrigé\n')


def test_chemins_relatifs(kit):
    r = subprocess.run([os.path.join(OUTILS, 'sources-kit.sh'), 'sources', 'depot', kit.versions[0], 'corrections'],
                       capture_output=True, encoding='utf-8', env=ENV, cwd=kit.depot.parent)
    assert r.returncode == 0, r.stderr
    assert kit.lit('b.txt') == 'b corrigé\n'


def test_rien_ne_bouge_si_rien_n_a_change(kit):
    kit.prepare(kit.versions[0])
    avant = (kit.dossier / 'b.txt').stat().st_mtime_ns
    assert kit.prepare(kit.versions[0]).returncode == 0
    assert (kit.dossier / 'b.txt').stat().st_mtime_ns == avant    # sinon tout serait compilé de nouveau


def test_correction_modifiee(kit):
    kit.prepare(kit.versions[0])
    kit.correction('b', 'b.txt', 'b', 'b mieux corrigé')
    r = kit.prepare(kit.versions[0])
    assert r.returncode == 0, r.stderr
    assert kit.lit('b.txt') == 'b mieux corrigé\n'


def test_correction_retiree(kit):
    kit.prepare(kit.versions[0])
    (kit.corrections / 'b.patch').unlink()
    kit.correction('a', 'a.txt', 'un', 'UN', 'deux')
    assert kit.prepare(kit.versions[0]).returncode == 0
    assert kit.lit('b.txt') == 'b\n'


def test_nouvelle_version_du_kit(kit):
    kit.correction('a', 'a.txt', 'un', 'UN', 'deux')
    kit.prepare(kit.versions[0])
    r = kit.prepare(kit.versions[1])
    assert r.returncode == 0, r.stderr
    assert (kit.lit('a.txt'), kit.lit('b.txt')) == ('UN\ndeux\ntrois 2\n', 'b corrigé\n')


def test_version_publiee_apres_la_copie(kit):
    """la copie pour Windows vient de celle pour Linux : elle doit aussi y trouver une version arrivée plus tard"""
    kit.prepare(kit.versions[0])
    assert kit.prepare(kit.versions[0], 'windows', kit.dossier).stderr == ''    # pas de long conseil de Git au milieu de la construction
    (kit.depot / 'a.txt').write_text('un\ndeux\ntrois 3\n')
    git(kit.depot, 'commit', '-q', '-am', 'version 3')
    v3 = git(kit.depot, 'rev-parse', 'HEAD').strip()
    for r in (kit.prepare(v3), kit.prepare(v3, 'windows', kit.dossier)):
        assert r.returncode == 0, r.stderr
    assert kit.lit('a.txt', 'windows') == 'un\ndeux\ntrois 3\n'


def test_correction_qui_ne_s_applique_pas(kit):
    """l'échec se voit, et la préparation suivante ne se croit pas terminée"""
    kit.correction('b', 'b.txt', 'autre chose', 'x')
    assert kit.prepare(kit.versions[0]).returncode != 0
    assert kit.prepare(kit.versions[0]).returncode != 0
    kit.correction('b', 'b.txt', 'b', 'b corrigé')
    assert kit.prepare(kit.versions[0]).returncode == 0
