#!/usr/bin/env python3
"""A kommentnek szant szoveg ELOMERESE mindketto sajat olvasoval, KULDES ELOTT.

MIERT: 2026-12-07-en a sajat kommentem KET hordozo sort vitt (egy idezett kanonikus blokk
behuzva), es a ket olvaso KULONBOZO erteket adott ugyanarra a szovegre. A kuldes utan ez mar
javitas, nem elozes. A ket olvasot a nevukkel egyutt irom ki: ha BARMELYIKEN ketto all, allj meg.
"""
import importlib.machinery
import importlib.util
import re
import sys

AG = "/root/marveen/marveen/marveen/marveen/agents/sanyiba/"


def modul(nev, ut):
    betolto = importlib.machinery.SourceFileLoader(nev, ut)
    spec = importlib.util.spec_from_loader(nev, betolto)
    m = importlib.util.module_from_spec(spec)
    betolto.exec_module(m)
    return m


olvaso = modul("kanon", AG + "kanonikus-sor-olvaso.py")
cimzett = modul("varcim", AG + "var-kanonikus-cimzett.py")

szoveg = open(sys.argv[1], encoding="utf-8").read()

# Hordozo-sorok DARABSZAMA mindket kulcsszora, sor-eleji horgonnyal, mindket helyesirassal.
VISSZA = re.compile(r"^[ \t>*-]*VISSZAT[EÉ]R[EÉ]S[ \t]*:", re.M | re.I)
VAR = re.compile(r"^[ \t>*-]*V[AÁ]R[ \t]*:", re.M | re.I)
MERO = re.compile(r"^[ \t>*-]*HOL M[EÉ]RHET[OŐ]", re.M | re.I)

print("VISSZATERES hordozo sor:", len(VISSZA.findall(szoveg)))
print("VAR hordozo sor .......:", len(VAR.findall(szoveg)))
print("HOL MERHETO sor .......:", len(MERO.findall(szoveg)))
print("datum-olvaso erteke ...:", olvaso.ertek(szoveg))
print("cimzett-olvaso erteke .:", cimzett.cimzett(VAR.sub("", szoveg, count=0)) if False else "-")

# A cimzett-olvasot ugy hivom, ahogy o maga: a VAR: utani maradek a bemenete.
for sor in szoveg.splitlines():
    m = VAR.match(sor)
    if m:
        maradek = sor[m.end():].strip()
        print("  VAR-sor cimzettje ...:", cimzett.cimzett(maradek), "| hordozo?", cimzett.hordozo_sor(maradek))
