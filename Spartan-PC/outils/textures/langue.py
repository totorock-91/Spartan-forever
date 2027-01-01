"""Les messages en français ou en anglais. Les scripts qui lancent ces outils posent LANGUE ; lancés à la main, ils suivent le système."""
import os

LANGUE = next((v for v in (os.environ.get(n, '') for n in ('LANGUE', 'LC_ALL', 'LC_MESSAGES', 'LANG')) if v), 'en')


def dit(francais, anglais): return francais if LANGUE.startswith('fr') else anglais
