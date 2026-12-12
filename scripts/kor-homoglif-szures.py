#!/usr/bin/env python3
"""HOMOGLIF-SZURES: nem-latin betu egy MAGYARNAK szant szovegben vagy szkriptben.

MIERT ALL ITT FAJLKENT, es miert nem `python3 -c`: (1) a sajat visszateroe hibam a cirill
betu becsuszasa (a `mutans-proba.py`-ban egy cirill 'a' volt, 2026-11-28), ezert minden
atadott magyar szoveget es szkriptet at kell nezni; (2) a `-c` alakot a kapu szigoran kezeli.

HASZNALAT: python3 -I homoglif-szures.py <fajl> [<fajl> ...]
Kilepesi kod: 0 = tiszta, 1 = talalat (akkor a talalat sorszamat es nevet is kiirja).
"""
import sys
import unicodedata

ENGEDETT = set(
    "aábcdeéfghiíjklmnoóöőpqrstuúüűvwxyz"
    "AÁBCDEÉFGHIÍJKLMNOÓÖŐPQRSTUÚÜŰVWXYZ"
    "–—…„”’°€±×·§"
)


def main(utak):
    talalat = 0
    for ut in utak:
        try:
            szoveg = open(ut, encoding="utf-8").read()
        except OSError as e:
            print(f"{ut}: OLVASHATATLAN ({e})")
            talalat += 1
            continue
        bajok = []
        sor = 1
        for kar in szoveg:
            if kar == "\n":
                sor += 1
                continue
            if ord(kar) > 127 and kar not in ENGEDETT:
                bajok.append((sor, kar, hex(ord(kar)), unicodedata.name(kar, "?")))
        if bajok:
            talalat += len(bajok)
            print(f"{ut}: {len(bajok)} NEM-LATIN karakter")
            for s, k, kod, nev in bajok[:20]:
                print(f"    sor {s}: {k!r} {kod} {nev}")
        else:
            print(f"{ut}: tiszta")
    return 1 if talalat else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
