#!/usr/bin/env python3
"""KONTROLL a `serulekeny()` detektorra (hol-merheto-felszinre.py).

MIERT KELL: egy detektor, ami sosem tuzel, megkulonbozhetetlen egy elromlottol. A napi korben a
detektor hallgatott mind a harom vizsgalt kartyan -- ez lehet helyes hallgatas ES lehet romlas.
Ez a kontroll a VALODI regi szovegen probalja ki (az `e832a513` 2026-11-18-i meroje), plusz ket
negativ kontrollon.
"""
import importlib.util
import sys

UT = "/root/marveen/marveen/marveen/marveen/agents/sanyiba/hol-merheto-felszinre.py"
spec = importlib.util.spec_from_file_location("hm", UT)
hm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hm)

# A VALODI regi mero-szoveg, szo szerint a kartya 2026-11-18-i kommentjebol.
REGI = [
    "HOL MÉRHETŐ: `grep -c \"r.ok ? await r.text() : ''\" /root/dev/arosszehasonlito/src/scrapers/hansa.ts` -- ha 0, a javítás bent van.",
    "HOL MÉRHETŐ: `grep -c \"r.ok ? await r.text() : ''\" src/scrapers/hansa.ts` -- ha 0, a javítás bent van.",
]
# A MAI, javitott alak: ugyanaz a grep -c, DE komment-szuressel.
JAVITOTT = "HOL MÉRHETŐ: `git show origin/main:src/scrapers/hansa.ts | grep -vE '^\\s*(//|\\*|/\\*)' | grep -c \"minta\"` -- 0 = bent van."
# Egy mero, amiben egyaltalan nincs grep -c (viselkedes-meres).
TESZT_MERO = "HOL MÉRHETŐ: `npx vitest run test/hansa-kosar-olvasas-kapu.test.ts` -- 33/33 zold."

hibak = 0
print("POZITIV KONTROLL -- a VALODI regi mero-szovegek (TUZELNIE kell):")
for s in REGI:
    t = hm.serulekeny(s)
    if not t:
        hibak += 1
    print(f"  tuzel={t}  {'OK' if t else 'HIBA: a detektor NEM tuzelt'}")

print("\nNEGATIV KONTROLL 1 -- ugyanaz a grep -c, DE komment-szuressel (HALLGATNIA kell):")
t = hm.serulekeny(JAVITOTT)
if t:
    hibak += 1
print(f"  tuzel={t}  {'OK' if not t else 'HIBA: hamis pozitiv'}")

print("\nNEGATIV KONTROLL 2 -- viselkedes-meres, nincs is grep -c (HALLGATNIA kell):")
t = hm.serulekeny(TESZT_MERO)
if t:
    hibak += 1
print(f"  tuzel={t}  {'OK' if not t else 'HIBA: hamis pozitiv'}")

print(f"\nHIBA: {hibak}")
sys.exit(1 if hibak else 0)
