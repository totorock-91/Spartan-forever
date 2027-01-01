#!/usr/bin/env python3
"""Relit sur le disque les petits programmes graphiques du jeu (VU0 et VU1), pour que la construction les traduise à l'avance.

  python3 programmes-vu.py "<image du disque>.iso" <dossier de sortie>

Écrit <sortie>/vu0/*.bin et <sortie>/vu1/*.bin. Sans eux le jeu marche, mais le programme les interprète : moins de 30 images par
seconde dans une scène 3D, au lieu des 60 nécessaires.

Le jeu envoie ces programmes aux deux processeurs vectoriels de la PS2 par des paquets « MPG » rangés dans son programme principal. Les
rejouer dans l'ordre redonne la mémoire de chaque processeur. Le kit attend une copie de cette mémoire par point d'entrée, nommée
<clé du programme>_<adresse>.bin. Ces noms ont été relevés en jouant ; ils ne contiennent rien du jeu."""
import hashlib, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures'))
from disque import walk
from langue import dit

PROGRAMME = 'SLES_533.93'
DEBUT = 0x30398c    # le premier paquet, dans le programme du jeu
VU0, VU1 = 4096, 16384

# clé et adresse des programmes de chaque mémoire, et l'empreinte de cette mémoire
NOMS_VU0 = '''
    096D1B30AD3FFACA_0000 0EDD061A8918A42B_02A8 1C98743812357305_0E48 2CD9E64F3D0E7F76_0F00 2FC06A33806359AA_01A8 456DC3C89844E5A9_0518
    5B0AB6633A824DCF_0A68 67BF54B90F4C9D0D_00B8 6C7EA67CE2C8513A_0468 6E043A48208AEA6F_0130 7DCEACD37DE3D79F_0358 81BEB24772657941_0DB8
    8BBB4E6B94148F48_0C48 920345E027B1A5EE_0AE8 97AF31A59B05C763_0928 A4AA16B77F3145A9_01F8 AE58F849232E4DC5_04E8 AE9EEFEEEE6B962A_01D0
    BDE4A4C5108528E4_0068 C14B8FB84FBA54BE_03E0 CCDC45F529715238_0B98 CF5C6164D016B31B_0A40 D96DE1D179CEC323_0AA8 E60FACAD66D7B638_04A8
    EE17054334DE6BBE_0D90 F9434196594F3D1B_0D00 FC7AD8E560F9463C_0E70'''.split()
NOMS_VU1_A = ['D592FFD8D48F4DAF_31A0']
NOMS_VU1_B = '''
    055A0825441AF9AB_12E0 0E6256DC0AB379E2_2670 252C1C06599FB7F1_0390 3605F113A469F0A6_2910 57195B6884BEF35F_0000 62BC3C77485DA42C_0C28
    6B61D591E9F964F3_10C0 6F7EC181A5790AB8_1D40 7B60DA7087DA2FB7_00A0 7BD899FEFEDFE6D0_1380 8EB744A0F59CA257_1608 92C16B8D0D90D13C_1088
    935DFFA0A3C0C8F9_1980 A5E7B474353BBA3F_10E8 B83EDEC0472D2634_1098 C948BC5D057A39E3_1110 D8933C46D483D240_0370 DDCD1508161695AB_31A0'''.split()


def rejoue(octets, position, nombre, memoire):
    """envoie <nombre> paquets MPG dans la mémoire, à partir de <position> ; rend la position qui suit le dernier"""
    for _ in range(nombre):
        while octets[position + 3] & 0x7f != 0x4a:    # entre deux paquets : du remplissage et d'autres commandes, d'un mot chacune
            position += 4
        mot, = struct.unpack_from('<I', octets, position)
        adresse, taille = (mot & 0xffff) * 8, ((mot >> 16 & 0xff) or 256) * 8
        if adresse + taille > len(memoire): raise ValueError(f'paquet hors de la mémoire du processeur, à {position:#x}')
        memoire[adresse:adresse + taille] = octets[position + 4:position + 4 + taille]
        position += 4 + taille
    return position


def memoires(octets):
    """les trois mémoires dont le jeu se sert : (dossier, contenu, noms, empreinte attendue)"""
    vu0, vu1 = bytearray(VU0), bytearray(VU1)
    suite = rejoue(octets, 0, 2, vu0); suite = rejoue(octets, suite, 7, vu1)
    a = bytearray(vu1); suite = rejoue(octets, suite, 6, a)    # le jeu change ensuite quelques instructions sur place, de deux façons
    b = bytearray(a); rejoue(octets, suite, 6, b)
    return [('vu0', vu0, NOMS_VU0, 'cd4cc4f2293c1341a39f8d42a2f45147'), ('vu1', b, NOMS_VU1_B, 'e1e92a1658bcf134be6f7ed27d90f53f'),
            ('vu1', a, NOMS_VU1_A, 'b21076aad0ba69c9cb45f5a254bf77b6')]


def ecris(trouvees, sortie):
    """un fichier par programme, toujours créés dans le même ordre et aux mêmes dates : le traducteur s'en sert pour ranger son code, et un
    programme refait sur le même type de disque dur se compare ainsi octet par octet à celui qui est installé"""
    date = 1_000_000_000
    for dossier, memoire, noms, _ in trouvees:
        os.makedirs(os.path.join(sortie, dossier), exist_ok=True)
        for nom in noms:
            chemin = os.path.join(sortie, dossier, nom + '.bin')
            if os.path.exists(chemin): os.remove(chemin)
            with open(chemin, 'wb') as f: f.write(memoire)
            date += 1; os.utime(chemin, (date, date))


def main():
    if len(sys.argv) != 3 or not os.path.isfile(sys.argv[1]): sys.exit(__doc__)
    iso, sortie = sys.argv[1:]
    try: position = next((p for nom, p, _ in walk(iso) if nom == PROGRAMME), None)
    except (ValueError, IndexError, struct.error): position = None    # pas une image de disque, ou une copie interrompue
    if position is None: sys.exit(dit(f"{PROGRAMME} introuvable : ce n'est pas le disque européen SLES-53393, ou l'image est incomplète.",
                                      f'{PROGRAMME} not found: this is not the European disc SLES-53393, or the image is incomplete.'))
    with open(iso, 'rb') as f: f.seek(position + DEBUT); octets = f.read(0x4500)
    try: trouvees = memoires(octets)
    except (IndexError, ValueError, struct.error): trouvees = []
    if not trouvees or any(hashlib.md5(m).hexdigest() != e for _, m, _, e in trouvees):
        sys.exit(dit("Les programmes graphiques ne sont pas ceux attendus : le disque est d'une autre édition, ou modifié. Rien n'est écrit.",
                     'The graphics programs are not the expected ones: the disc is another edition, or it was changed. Nothing is written.'))
    ecris(trouvees, sortie)
    print(sum(len(noms) for _, _, noms, _ in trouvees), dit('programmes graphiques relus sur le disque', 'graphics programs read from the disc'))


if __name__ == '__main__': main()
