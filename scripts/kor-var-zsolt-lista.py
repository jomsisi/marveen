#!/usr/bin/env python3
"""A `VAR: Zsolt` kartyak LISTAJA a bossnak: azonosito + a sor SZOVEGE + mit latok a kikuldesrol.

MIERT KULON SZKRIPT: a `var-kanonikus-cimzett.py` csak a cimzett-FEJET tarolja (`cimzett(sor)`),
a teljes sort nem -- a boss viszont a sor szovegere kerdezett. A DONTO logikat (hordozo-e,
ki a cimzett, van-e keres-id) NEM irom ujra: ugyanabbol a modulbol hivom, kulonben ket olvaso
csuszna szet (`ket-forras-szetcsuszas`).

AMIT A `kikuldes` OSZLOP MER, es amit NEM: en Zsolttal nem levelezek, tehat TOLEM semmi nem ment
ki -- a kerdes mindig az, hogy a BOSS kuldott-e. Ezert a szkript azt meri, amit a kartya SZOVEGE
rogzit: (1) van-e BARHOL a szalban keres-azonosito, (2) van-e inter-agent uzenet-azonosito, amin
atadtam a bossnak. A (2) nem bizonyitja a kikuldest, csak a KERESO KULCSOT adja meg a bossnak.
A kikuldes tenyet se a kartya, se en nem tudom megmerni.
"""
import importlib.machinery
import importlib.util
import re
import sqlite3

AG = "/root/marveen/marveen/marveen/marveen/agents/sanyiba/"
DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"


def modul(nev, ut):
    b = importlib.machinery.SourceFileLoader(nev, ut)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(nev, b))
    b.exec_module(m)
    return m


V = modul("varcim", AG + "var-kanonikus-cimzett.py")
D = modul("kanon", AG + "kanonikus-sor-olvaso.py")

UZENET_ID = re.compile(r"\b(?:uzenet|üzenet|msg_id:?|boss)\D{0,12}(1[0-9]{4})\b", re.I)

k = sqlite3.connect(DB, uri=True)
kartyak = k.execute(
    """SELECT id, status, priority, COALESCE(description,''),
              ROUND((strftime('%s','now')-updated_at)/86400.0,1)
       FROM kanban_cards WHERE assignee='sanyiba' AND archived_at IS NULL AND status<>'done'
       ORDER BY updated_at"""
).fetchall()

sorok = []
for kid, allapot, prio, leiras, napos in kartyak:
    kommentek = [c for (c,) in k.execute(
        "SELECT content FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC", (kid,)
    ).fetchall()]

    # Az ERVENYES `VAR:` sor: visszafele az ELSO HORDOZO komment, azon belul a LEGUTOLSO sor.
    talalt = None
    for tartalom in kommentek:
        m = [x for x in V.VAR.finditer(tartalom) if V.hordozo_sor(x.group(1))]
        if m:
            talalt = (m[-1].group(1), "komment")
            break
    if talalt is None:
        m = [x for x in V.VAR.finditer(leiras) if V.hordozo_sor(x.group(1))]
        if m:
            talalt = (m[-1].group(1), "leiras")
    if talalt is None or V.osztaly(V.cimzett(talalt[0])) != "Zsolt":
        continue

    sor, honnan = talalt
    van_keres_id = bool(V.KERES_ID.search(sor))

    # VISSZATERES: visszafele az elso komment, ami datumot HORDOZ (ugyanaz a szemantika)
    datum = None
    for tartalom in kommentek + [leiras]:
        e = D.ertek(tartalom)
        if e:
            datum = e
            break

    # Atadas-nyom a szalban (NEM a kikuldes bizonyiteka, hanem kereso kulcs a bossnak)
    atadas = sorted({m.group(1) for t in kommentek for m in UZENET_ID.finditer(t)}, reverse=True)[:3]
    barhol_keres_id = any(V.KERES_ID.search(t) for t in kommentek)

    sorok.append((napos, kid, prio, allapot, datum, sor.strip(), van_keres_id,
                  barhol_keres_id, atadas, honnan))

sorok.sort(reverse=True)
print(f"ervenyes `VAR: Zsolt` kartya: {len(sorok)}")
print(f"ebbol a SOR hordoz keres-azonositot: {sum(1 for s in sorok if s[6])}")
print(f"a SZALBAN van valahol keres-azonosito, de a SOR-ban nem: "
      f"{sum(1 for s in sorok if s[7] and not s[6])}")
print()
for napos, kid, prio, allapot, datum, sor, van, barhol, atadas, honnan in sorok:
    print(f"--- {kid}  [{allapot}|{prio}]  {napos} napos  (a sor {honnan}ban)")
    print(f"    VISSZATERES: {datum or 'NINCS DATUM'}   keres-id a SORBAN: "
          f"{'IGEN' if van else 'nincs'}   a SZALBAN: {'IGEN' if barhol else 'nincs'}")
    print(f"    VAR:{sor}")
    print(f"    atadas-nyom (kereso kulcs, NEM bizonyitek): "
          f"{', '.join(atadas) if atadas else '-'}")
