#!/usr/bin/env python3
"""A SAJAT NYITOTT KARTYAIM KANONIKUS SORA -- a napi indito kor 2/2b pontjahoz.

MIERT SZKRIPT, ES MIERT NEM GEPELEM BE MINDEN KORBEN: a napi indito SKILL.md kimondja, hogy a
mintat NE gepeljem (2026-11-02, sajat kar: ekezetesen gepeltem be egy ad-hoc szkriptbe, es a
sajat 50 kartyamon a szuk olvaso MINDKET iranyban tevedett -- 37 "nem hordoz sort" valojaban 0,
es 8 "lejart" valojaban 2). A minta itt all egy helyen, es innen fut.

A NEGY KIKOTES, MINDEGYIK MERT (a napi indito SKILL.md-bol):
 1. SOR-ELEJI horgony: egy prozai EMLITES nem hordozo (12,4% teved horgony nelkul);
 2. a `NINCS` ERVENYES ertek: ha csak datumot keresunk, a NINCS-es komment "nem hordozo" lesz,
    az olvaso tovabblep visszafele, es egy REGEBBI datumot olvas ervenyesnek -> a NINCS lejart
    hataridove valik;
 3. MINDKET HELYESIRAS (`VISSZAT[EÉ]R[EÉ]S`, re.I): 30 napra merve 81% ekezet NELKUL ir;
 4. a hordozo nem csak a KOMMENT: a LEIRAS is az (2026-10-27: ket HAMIS "sor nelkul" talalat,
    mindketto `VISSZATERES: NINCS`-et hordozott a leirasban, allando hordozokent).

VISSZAFELE AZ ELSO KOMMENT, AMI HORDOZ SORT -- nem a legutolso komment (a komment-szal
append-only, tehat egy ujabb, sort nem tartalmazo komment NEM ervenytelenit egy regebbit).
"""
import re
import sqlite3
import sys
from datetime import date

DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"
AGENS = "sanyiba"

KANON = re.compile(
    r"^[ \t>*-]*(VISSZAT[EÉ]R[EÉ]S|ELHALASZTVA)[ \t]*:?[ \t]*(\d{4}-\d{2}-\d{2}|NINCS)",
    re.M | re.I,
)

MA = date.today().isoformat()


def ertek(szoveg):
    """A sor-eleji kanonikus ertek. TOBB DATUM eseten a LEGKORABBI, nem az ELSO.

    MIERT VALTOZOTT (2026-12-07, sajat kar + lucky visszamerese): ez a fuggveny korabban az
    ELSO sor-eleji talalatot adta (`KANON.search`). Ha egy komment KETTOT visz -- mert egy
    kanonikus blokkot behuzva IDEZTEM, es a behuzast a minta atengedi --, akkor a pozicio
    dontott, es ha a KESOBBI datum allt elobb, a kartya NEM latszott lejartnak. Merve aznap:
    5955 kommentbol 24 visz egynel tobb, EGYMASTOL KULONBOZO datumot.
    A `min` mindig a SZIGORUBB iranyba esik: a kartya elobb latszik lejartnak, nem kesobb --
    tehat a hiba zajt csinal, nem csendet. (lucky olvasoja 2c mar igy mukodott; az ELSO-s alak
    az enyem volt, es a ket konvencio ugyanazon a szovegen MAST adott.)

    A VEDELEM ELSO VONALA NEM EZ, HANEM AZ IRAS: idezetnel a sor ne a kulcsszoval kezdodjon
    (`|` vagy `(` prefix), mert a `min` a KORABBI-elso esetet NEM javitja, csak a KESOBBI-elsot.
    Ez itt melysegi vedelem, nem megoldas.

    A `NINCS` kezelese valtozatlan (kikotes 2): ha az ELSO talalat NINCS, az nyer. Ha datum is
    es NINCS is all a szovegben, a datumok dontenek -- egy leirt datum azt jelenti, hogy
    visszateres VAN varva.
    """
    talalatok = [m.group(2).upper() for m in KANON.finditer(szoveg or "")]
    if not talalatok:
        return None
    if talalatok[0] == "NINCS":
        return "NINCS"
    datumok = [x for x in talalatok if x != "NINCS"]
    return min(datumok) if datumok else "NINCS"


def main():
    kapcs = sqlite3.connect(DB, uri=True)
    kartyak = kapcs.execute(
        "SELECT id, status, priority, COALESCE(description,''), "
        "  ROUND((strftime('%s','now')-updated_at)/86400.0,1), substr(title,1,60) "
        "FROM kanban_cards WHERE assignee=? AND archived_at IS NULL AND status <> 'done' "
        "ORDER BY updated_at",
        (AGENS,),
    ).fetchall()

    lejart, nincs_sor, nincs_ertek, rendben = [], [], 0, 0
    for kid, allapot, prio, leiras, napos, cim in kartyak:
        kommentek = kapcs.execute(
            "SELECT content FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC",
            (kid,),
        ).fetchall()
        # visszafele az ELSO komment, ami hordoz sort; ha egyik sem, a LEIRAS
        v = None
        honnan = None
        for (tartalom,) in kommentek:
            v = ertek(tartalom)
            if v:
                honnan = "komment"
                break
        if not v:
            v = ertek(leiras)
            honnan = "leiras" if v else None

        if not v:
            nincs_sor.append((kid, allapot, prio, napos, cim))
            continue
        if v == "NINCS":
            nincs_ertek += 1
            continue
        if v < MA:
            lejart.append((kid, allapot, prio, v, napos, cim, honnan))
        else:
            rendben += 1

    print(f"MA: {MA} | nyitott kartya: {len(kartyak)}")
    print(f"  kanonikus sor RENDBEN (jovobeli datum): {rendben}")
    print(f"  VISSZATERES: NINCS (allando hordozo):   {nincs_ertek}")
    print(f"  LEJART:                                  {len(lejart)}")
    print(f"  NINCS kanonikus sor (se komment, se leiras): {len(nincs_sor)}")
    # KOSAR-KONTROLL: a negy kosar osszege = a nyitott kartyak szama
    ossz = rendben + nincs_ertek + len(lejart) + len(nincs_sor)
    print(f"  kosar-osszeg: {ossz} | EGYEZIK: {ossz == len(kartyak)}")

    if lejart:
        print("\nLEJART (id | allapot | prio | visszateres | napos | honnan | cim):")
        for kid, allapot, prio, v, napos, cim, honnan in sorted(lejart, key=lambda r: r[3]):
            print(f"  {kid[:24]:24} | {allapot:11} | {prio:6} | {v} | {napos:6} | {honnan:8} | {cim}")
    if nincs_sor:
        print("\nNINCS KANONIKUS SOR (id | allapot | prio | napos | cim):")
        for kid, allapot, prio, napos, cim in nincs_sor:
            print(f"  {kid[:24]:24} | {allapot:11} | {prio:6} | {napos:6} | {cim}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
