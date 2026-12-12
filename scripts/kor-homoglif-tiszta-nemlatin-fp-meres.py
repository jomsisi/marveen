#!/usr/bin/env python3
"""HAMIS POZITIV MERES: mibe kerul a TISZTAN nem-latin szo jelolese (homoglif-kapu bovites).

A KARTYA: `homoglif-kapu-teljesen-ciril-szo-atmegy` (lucky 13930 lelete, 2026-11-28).
A RES VALODI, elsokezbol visszamerve: egy harombetus, CSUPA CIRILL szo (U+0430 U+0433 U+0430), magyar szemnek olvashato
a mai `mixed_script_words()`-on 0 talalat, mig ugyanaz a szo LATIN g-vel (U+0430 g U+0430, vagyis KEVERT) 1 talalat.

>>> AMIT A KAPU SAJAT FORRASA KIMOND, ES AMIERT EZ A MERES NEM FORMASAG <<<
`scripts/hooks/outgoing-copy-gate.py:5016-5019` (GATEHOMOGLIF816):
    "SZANDEKOSAN NEM magyar-kapuzott ... az FP-vedelem MAGA a VEGYES-szo szabaly --
     egy legitim idegen idezet szavai TISZTA nem-latin betusek, sosem vegyesek."
Vagyis a "tisztan nem-latin szo nem lelet" nem kimaradas, hanem a szabaly EGYETLEN
hamis-pozitiv vedelme. A bovites ezt a tartoelemet veszi ki -- tehat egy UJ FP-vedelem
nelkul a kapu nem szukebb lesz, hanem mas: epp az a nyelv-kapu valik szuksegesse, amit a
forras szandekosan elhagyott. Es ugyanezt mondja a `scripts/lib/mixed_script.py` fejlece:
a "barmely cirill vagy gorog betu" szabaly MAR LETEZETT, es a 2026-09-24-i #1541 review
VETETTE EL, mert ket jogos szoveget utasitott el (orosz mondat, magany gorog jel).
A bovites tehat nem uj otlet, hanem egy MERT dontes visszafordítasa -- a meresnek ezt a
dontest kell felulirnia, nem egy res letezeset bizonyitania (a res letezese nem kerdes).

A NEGY ALAK, amit merek (mind a TISZTAN nem-latin szavakra, a mai kevert-szabaly MELLE):
  R1 NAIV ...... minden tisztan nem-latin szo lelet (a kartyan allo alak)
  R2 ROVID ..... R1, de csak ha a szo <= 4 betu (a rovid token az, ami latin szonak latszik)
  R3 CONFUSABLE  R1, de csak ha MINDEN betuje a MERT confusable-halmazban van
                 (`src/homoglyph.ts` TRIGGER_CHARS: a 2026-08-16 es 09-04 sopresekben
                 TENYLEGESEN megtalalt 16 cirill betu -- nem altalam kitalalt lista)
  R4 R2+R3 ..... a ketto egyszerre

A POZITIV KONTROLL EGYUTT FUT A MERESSEL, es NEM a 9264-es eset: azt a MAI szabaly MAR
elkapja (a `rata` + U+0432 U+0430 KEVERT szo, 1 talalat), tehat a bovitesrol semmit nem bizonyit --
egy kontroll, amit a REGI kod is atvisz, nem a javitast meri. A helyes kontroll lucky
A/B/C esete: a csupa cirill szonak JELOLNIE kell, az ASCII-nak nem.
"""
import io
import pathlib
import re
import sqlite3
import sys
import unicodedata

ITT = pathlib.Path(__file__).resolve().parent
GYOKER = pathlib.Path("/root/marveen/marveen/marveen/marveen")
sys.path.insert(0, str(GYOKER / "scripts" / "lib"))
from mixed_script import UWORD, char_script, mixed_script_words  # noqa: E402

DB = "file:" + str(GYOKER / "store" / "claudeclaw.db") + "?mode=ro"

# A MERT confusable-halmaz, a forrasbol atvett kodpontokkal (src/homoglyph.ts TRIGGER_CHARS).
# Azert kodponttal, hogy ez a fajl maga NE legyen homoglif-hordozo.
TRIGGER_CP = [0x0430, 0x0431, 0x0435, 0x0438, 0x0458, 0x043A, 0x043B, 0x043C,
              0x043D, 0x043E, 0x043F, 0x0440, 0x0441, 0x0442, 0x0443, 0x0445]
CONFUSABLE = {chr(cp) for cp in TRIGGER_CP}
CONFUSABLE |= {c.upper() for c in CONFUSABLE}
# A gorog oldal mert halmaza nalunk NINCS -- ezt kimondom, nem potolom talalgatassal.
# A `a`/`o`/`p`-re hasonlito gorog betuk (alfa, omikron, ro) ismertek, de hogy a MI
# szovegeinkben melyik fordult elo karkent, arrol nincs sopres. Ezert R3 a gorogre
# SZERKEZETILEG vak, es ezt a kimenet kiirja.


def tisztan_nem_latin(szo: str):
    """(True, scriptek) ha a szoban NINCS latin betu, de van nem-neutral script."""
    scriptek = {char_script(c) for c in szo} - {"NEUTRAL"}
    if not scriptek or "LATIN" in scriptek:
        return False, scriptek
    return True, scriptek


def talalatok(szoveg: str):
    """R1..R4 szavai egy szovegre."""
    r1, r2, r3, r4 = [], [], [], []
    for szo in UWORD.findall(szoveg):
        tiszta, scriptek = tisztan_nem_latin(szo)
        if not tiszta:
            continue
        r1.append((szo, scriptek))
        rovid = len(szo) <= 4
        conf = all(c in CONFUSABLE for c in szo)
        if rovid:
            r2.append((szo, scriptek))
        if conf:
            r3.append((szo, scriptek))
        if rovid and conf:
            r4.append((szo, scriptek))
    return r1, r2, r3, r4


def futam_talalatok(szoveg: str):
    """R5a / R5b / R6 -- KONTEXTUS-szabalyok, nem szo-lokalisak.

    A kartya szovege azt keri, hogy a "LATIN SZOVEGBEN ALLO" teljesen cirill/gorog
    szo legyen lelet. Az R1..R4 mind szo-lokalis, tehat egyik sem ezt meri: az R1 a
    sajat onprobam szerint a D) orosz mondatot (2 talalat) es az E) magany gorog
    alfat (1) IS jelzi -- pont azt a ket esetet, amit a #1541 szandekosan felmentett.

    A FUTAM a kulonbozteto: egy orosz mondat SOK egymast koveto nem-latin szo, egy
    szennyezett token EGY. Alakok:
      R5a  futam <= 1  ES van legalabb egy LATIN szomszed (szigoru kontextus)
      R5b  futam <= 1, szomszed-feltetel NELKUL (a puszta szo is lelet)
      R6   R5a ES minden betuje a MERT cirill confusable-halmazban (R5a & R3)
    """
    szavak = UWORD.findall(szoveg)
    tiszta = []
    for szo in szavak:
        t, scriptek = tisztan_nem_latin(szo)
        tiszta.append((t, scriptek))

    def latin_szo(i):
        if i < 0 or i >= len(szavak):
            return False
        return not tiszta[i][0]

    r5a, r5b, r6, r7 = [], [], [], []
    i = 0
    while i < len(szavak):
        if not tiszta[i][0]:
            i += 1
            continue
        j = i
        while j < len(szavak) and tiszta[j][0]:
            j += 1
        futam = j - i                      # ennyi egymast koveto nem-latin szo
        if futam <= 1:
            szo, scriptek = szavak[i], tiszta[i][1]
            r5b.append((szo, scriptek))
            if latin_szo(i - 1) or latin_szo(j):
                r5a.append((szo, scriptek))
                if all(c in CONFUSABLE for c in szo):
                    r6.append((szo, scriptek))
                if len(szo) >= 2:
                    r7.append((szo, scriptek))
        i = j
    return r5a, r5b, r6, r7


def futam_onproba():
    """A KONTEXTUS-merot meri. Minden eset a #1541 vagy a kartya kikotesebol jon."""
    esetek = [
        # (nev, szoveg, R5a, R5b, R6)
        ("A) puszta cirill szo, kontextus NELKUL", "\u0430\u0433\u0430", 0, 1, 0),
        ("A') ugyanaz MAGYAR mondatban", "Ez egy \u0430\u0433\u0430 szo itt", 1, 1, 0),  # R6=0 MERT LELET (2026-12-12): a GHE (U+0433) NINCS a mert confusable-halmazban, tehat az R6 SZERKEZETILEG VAK lucky sajat esetere
        ("B) kevert (a MAI szabaly fogja)", "\u0430ga", 0, 0, 0),
        ("C) ASCII", "aga", 0, 0, 0),
        ("D) orosz mondat (#1541 felmentette)", "\u041f\u0440\u0438\u0432\u0435\u0442 \u043c\u0438\u0440", 0, 0, 0),
        ("E) magany gorog alfa (#1541 felmentette)", "\u03b1", 0, 1, 0),
        ("E') gorog alfa LATIN szovegben (technikai jeloles)", "a \u03b1 value", 1, 1, 0),
        ("F) egyetlen orosz szo magyar mondatban", "A \u043c\u0438\u0440 szo", 1, 1, 1),
    ]
    hibak = []
    for nev, sz, v5a, v5b, v6 in esetek:
        a, b, c, _d = futam_talalatok(sz)
        for cimke, kapott, vart in (("R5a", len(a), v5a), ("R5b", len(b), v5b), ("R6", len(c), v6)):
            if kapott != vart:
                hibak.append(f"{nev}: {cimke} {kapott} a vart {vart} helyett")
    return hibak


def onproba():
    """A MEROT meri, korpusz nelkul. Lucky A/B/C esete + a ket vegpont."""
    esetek = [
        # (nev, szoveg, vart R1-darab, vart R4-darab)
        ("A) csupa cirill 'aga'", "\u0430\u0433\u0430", 1, 0),
        ("B) kevert cirill+latin", "\u0430ga", 0, 0),      # ezt a MAI szabaly fogja, nem R1
        ("C) ASCII", "aga", 0, 0),
        ("D) orosz mondat", "\u041f\u0440\u0438\u0432\u0435\u0442 \u043c\u0438\u0440", 2, 1),
        ("E) magany gorog alfa", "\u03b1", 1, 0),
        ("F) csupa confusable, rovid", "\u043e\u0440\u0430", 1, 1),
    ]
    hibak = []
    for nev, sz, v1, v4 in esetek:
        r1, _r2, _r3, r4 = talalatok(sz)
        if len(r1) != v1:
            hibak.append(f"{nev}: R1 {len(r1)} a vart {v1} helyett")
        if len(r4) != v4:
            hibak.append(f"{nev}: R4 {len(r4)} a vart {v4} helyett")
    # ES A KEVERT-SZABALY POZITIV KONTROLLJA: a B) esetet a MAI szabaly fogja
    if len(mixed_script_words("\u0430ga")) != 1:
        hibak.append("B) a MAI kevert-szabaly nem fogja -- a reader romlott el")
    if len(mixed_script_words("\u0430\u0433\u0430")) != 0:
        hibak.append("A) a MAI kevert-szabaly fogja -- akkor nincs res")
    return hibak


def korpusz():
    """(nev, szoveg) parok. A kapu KIMENO szoveget lat, tehat ez a valodi forgalom."""
    k = sqlite3.connect(DB, uri=True)
    for tabla, mezo in (("agent_messages", "content"),
                        ("kanban_comments", "content"),
                        ("daily_logs", "content"),
                        ("kanban_cards", "COALESCE(description,'')")):
        n = 0
        for (sz,) in k.execute(f"SELECT {mezo} FROM {tabla}"):
            n += 1
            yield tabla, sz or ""
        print(f"  korpusz {tabla}: {n} sor", file=sys.stderr)


def main():
    hibak = onproba()
    print(f"=== ONPROBA (a MEROT meri, korpusz nelkul): 6 eset ===")
    if hibak:
        print("  BUKOTT -- a szamok NEM ertelmezhetok:")
        for h in hibak:
            print("   ", h)
        return 2
    print("  MIND OK (lucky A/B/C + orosz mondat + magany gorog + rovid confusable)")
    fhibak = futam_onproba()
    print("=== KONTEXTUS-ONPROBA (R5a/R5b/R6, 8 eset) ===")
    if fhibak:
        print("  BUKOTT -- a kontextus-szamok NEM ertelmezhetok:")
        for h in fhibak:
            print("   ", h)
        return 2
    print("  MIND OK (a #1541 ket felmentese + a kartya A) kontrollja kontextussal)")
    print()

    osszes = {"R1": [], "R2": [], "R3": [], "R4": [], "R5a": [], "R5b": [], "R6": [], "R7": []}
    tablankent = {}
    sorok = 0
    for tabla, sz in korpusz():
        sorok += 1
        r1, r2, r3, r4 = talalatok(sz)
        r5a, r5b, r6, r7 = futam_talalatok(sz)
        for nev, r in (("R1", r1), ("R2", r2), ("R3", r3), ("R4", r4),
                       ("R5a", r5a), ("R5b", r5b), ("R6", r6), ("R7", r7)):
            osszes[nev].extend(r)
            tablankent.setdefault(tabla, {}).setdefault(nev, 0)
            tablankent[tabla][nev] += len(r)

    print(f"=== HAMIS POZITIV, {sorok} korpusz-sorra ===")
    print(f"{'alak':6s} {'talalat':>9s} {'kulonbozo szo':>14s}")
    for nev in ("R1", "R2", "R3", "R4", "R5a", "R5b", "R6", "R7"):
        kulonbozo = {sz for sz, _ in osszes[nev]}
        print(f"{nev:6s} {len(osszes[nev]):9d} {len(kulonbozo):14d}")
    print()
    print("=== TABLANKENT ===")
    for tabla, d in tablankent.items():
        print(f"  {tabla:18s} " + "  ".join(f"{n}={d.get(n,0)}" for n in ("R1", "R5a", "R6", "R7")))
    print()
    print("=== R1 SCRIPT SZERINTI BONTAS (mi a hamis pozitiv ANYAGA) ===")
    szkript_db = {}
    for sz, scriptek in osszes["R1"]:
        for s in scriptek:
            szkript_db[s] = szkript_db.get(s, 0) + 1
    for s, n in sorted(szkript_db.items(), key=lambda x: -x[1]):
        print(f"  {s:16s} {n}")
    print()
    for nev in ("R5a", "R7"):
        gyak = {}
        for sz, _ in osszes[nev]:
            gyak[sz] = gyak.get(sz, 0) + 1
        top = sorted(gyak.items(), key=lambda x: -x[1])[:12]
        print(f"=== {nev} LEGGYAKORIBB SZAVAI (kodponttal, hogy ez a kimenet ne legyen hordozo) ===")
        for sz, n in top:
            kp = " ".join(f"U+{ord(c):04X}" for c in sz)
            nevek = ", ".join(unicodedata.name(c, "?") for c in sz)
            print(f"  {n:6d}x  [{kp}]  {nevek}")
        if not top:
            print("  (egy sincs)")
        print()
    print("A GOROG OLDAL R3-ban SZERKEZETILEG VAK: mert confusable-halmaz nalunk csak a")
    print("CIRILLRE van (src/homoglyph.ts TRIGGER_CHARS, a 08-16/09-04-i sopresekbol). Egy")
    print("gorog listat NEM talalok ki -- ha a gorog is kell, az kulon sopres.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
