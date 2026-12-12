#!/usr/bin/env python3
"""A SAJAT VALLALASOM MAS AGENS TABLAJAN -- a CIMZETT szerint, nem a SZERZO szerint.

MIERT LETEZIK (merve 2026-12-06, a napi korben): a `lejart-idk.py` masodik rovata
(`SAJAT VALLALAS MAS TABLAJAN`) a legutolso kanonikus komment SZERZOJET szuri
(`szerzo == "sanyiba"`, lejart-idk.py:96). A rovat CIMKEJE viszont ennel erosebbet allit:
hogy a kartya RAM var. A ketto KULON tengely, es a napi korben ketto a hat sorbol
ellentmondott: a `2da2d61e` es a `hirlevel-megnyitas-kovetes-ses` legutolso kanonikus
kommentjet EN irtam, de a benne allo sor `VAR: boss`, illetve `VAR: boss/Zsolt`.

A SZERZOSEG PROXY, NEM AZ ALLITAS. Es a tevedes iranya a dragabb: egy idegen kartya,
amin en irtam az utolso sort, de a MASIK felre var, MUNKAKENT jelenik meg a sajat
koromben -- miközben a tenyleges varakozas a masik agensnel all. Forditva ugyanaz a
rovat VAK: ha egy MASIK agens irja ram a sort (`VAR: sanyiba`), a szerzo nem en vagyok,
tehat a sor SOSEM jon elo -- es epp az a sor, amit nem en vallaltam, hanem ramraktak.

A MINTAT NEM GEPELEM UJRA: a `var-kanonikus-cimzett.py` modult importalom, es annak
`VAR` / `hordozo_sor` / `cimzett` / `osztaly` fuggvenyeit hasznalom (napi indito SKILL.md:
"a mintat NE gepeld"). Igy a negy mert csapda (ket helyesiras, sor-eleji horgony,
tablazat-sor, szamos fej) itt is all, es egy javitas EGY helyen megy be.

AZ ERVENYES SOR: visszafele az ELSO komment, AMI HORDOZ sort (a komment-szal append-only,
tehat egy ujabb, sor NELKULI komment NEM ervenytelenit egy regebbit).
"""
import importlib.util
import pathlib
import sqlite3
import sys

ITT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("varolvaso", ITT / "kor-var-kanonikus-cimzett.py")
vo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vo)

DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"
EN = "sanyiba"


def ervenyes_var(kapcs, kid, leiras):
    """(cimzett_fej, honnan, szerzo) a LEGFRISSEBB HORDOZO `VAR:` sorbol, vagy (None,...)."""
    for tartalom, szerzo in kapcs.execute(
        "SELECT content, author FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC",
        (kid,),
    ):
        sorok = [x for x in vo.VAR.finditer(tartalom or "") if vo.hordozo_sor(x.group(1))]
        if sorok:
            return vo.cimzett(sorok[-1].group(1)), "komment", szerzo
    sorok = [x for x in vo.VAR.finditer(leiras or "") if vo.hordozo_sor(x.group(1))]
    if sorok:
        return vo.cimzett(sorok[-1].group(1)), "leiras", None
    return None, None, None


def main():
    # A reader onprobaja ELOSZOR: ha a mintak romlottak el, a szam ertelmetlen.
    hibak = vo.onproba_futtat()
    print(f"=== SZINTETIKUS ONPROBA (az importalt reader mintai): {len(vo.ONPROBA)} eset ===")
    if hibak:
        print("  BUKOTT -- a szam NEM ertelmezheto:")
        for h in hibak:
            print("   ", h)
        return 2
    print("  MIND OK")
    print()

    k = sqlite3.connect(DB, uri=True)
    idegen = k.execute(
        """SELECT id, COALESCE(assignee,''), status, priority, COALESCE(description,'')
           FROM kanban_cards
           WHERE archived_at IS NULL AND status <> 'done' AND COALESCE(assignee,'') <> ?
           ORDER BY updated_at""",
        (EN,),
    ).fetchall()

    ram_var = []        # a CIMZETT en vagyok -- EZ a sajat vallalas
    en_irtam_masra = [] # az utolso sort en irtam, de MAS a cimzett (a szerzo-szuro zaja)
    for kid, assignee, allapot, prio, leiras in idegen:
        fej, honnan, szerzo = ervenyes_var(k, kid, leiras)
        if not fej:
            continue
        oszt = vo.osztaly(fej)
        if oszt == "flotta:" + EN:
            ram_var.append((kid, assignee, allapot, prio, fej, honnan, szerzo))
        elif szerzo == EN:
            en_irtam_masra.append((kid, assignee, oszt, fej, honnan))

    print(f"=== RAM VAR (a CIMZETT en vagyok) -- {len(ram_var)} / {len(idegen)} idegen kartyabol ===")
    for kid, assignee, allapot, prio, fej, honnan, szerzo in ram_var:
        print(f"  {kid} | assignee={assignee} | {allapot}|{prio} | VAR: {fej} | {honnan} | a sort irta: {szerzo}")
    if not ram_var:
        print("  (egy sincs)")
    print()
    print(f"=== A SZERZO-SZURO ZAJA: en irtam az utolso sort, de MAS a cimzett -- {len(en_irtam_masra)} ===")
    for kid, assignee, oszt, fej, honnan in en_irtam_masra:
        print(f"  {kid} | assignee={assignee} | VAR: {fej}  -> osztaly {oszt} | {honnan}")
    if not en_irtam_masra:
        print("  (egy sincs)")
    print()
    print("A ket halmaz KULON tengely: a `lejart-idk.py` rovata a masodikat is sajat")
    print("vallalaskent hozza fel, az elsobol pedig azt NEM latja, amit MAS agens irt ram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
