#!/usr/bin/env python3
"""A LEJART kanonikus soru kartyaim TELJES id-i, egy sorban -- a hol-merheto-felszinre.py bemenete.

MIERT KULON SZKRIPT: a kanonikus-sor-olvaso.py kimenete `substr(id,1,24)`-re vagott, es egy
csonkolt azonositot SOHA nem egeszitunk ki (CLAUDE.md: a ket azonosito-fajta, hex es slug,
kivulrol egyforma). A MINTAT nem gepelem ujra: ezt a modult importalom, es az o KANON-jat
hasznalom (napi indito SKILL.md: "a mintat NE gepeld").

>>> 2026-11-30: KET VAK FOLT, MINDKETTO MERVE, ES MINDKETTO EGY SAJAT ELMARADT LEPESBOL JOTT. <<<
A railway-json-elavulas kartyara 11-26-an azt vallaltam, hogy HETFON (11-30) reggel megmerem a
harom IaC-PR allapotat es szolok a bossnak. A reggeli kor ezt nem hozta elo, es eloszor a kor
TULTERHELTSEGERE fogtam -- tevesen. A dontobiro meres:

    komment 5346 kanonikus erteke .... '2026-11-30'   (= MA)
    a regi predikatum (v < MA) ....... False          -> a kartya NEM volt a listan
    kontroll '2026-11-29' < MA ....... True           -> a mero MUKODIK, csak a MAI nap esik ki

(1) A HATAR: a `v < MA` szigoru, tehat a MAI napra eso sor eloszor HOLNAP latszik -- vagyis
    pontosan azon a napon nem, amelyikre a datumot valasztottam. A dontes-datum nalunk tipikusan
    "az utolso nap, amikor a jelzesnek meg erteke van", tehat a hatar EPP az erteket vagja le.
    Ezert a MAI nap SAJAT rovatot kap (a stdout valtozatlan marad, lasd lent).

(2) A HATOKOR: a szuro `assignee='sanyiba'`, tehat egy SAJAT VALLALASOM, ami MAS tablajan all,
    szerkezetileg lathatatlan. Merve ugyanaznap: 308 nem-sajat, nem-done kartyabol 6-on az
    UTOLSO kanonikus sort EN irtam -- kozuluk ketto 2026-12-01-re all (8c07a692, a JUTA
    UJRAOLVASAS-meres, es 2da2d61e), negy pedig 09-09 es 10-02 kozott LEJART, tehat 60-80 napja
    nem latta senki. A zaj tehat 6 sor, a haszon ket holnapi es negy regi vallalas.
    (Ugyanaz a csalad, mint az `a-hatarido-nem-a-kerdes-hordozoja` lapon: egy masik agens
    tablaja nem a sajat nyilvantartasod, meg akkor sem, ha a sort en irtam ra.)

A STDOUT SZANDEKOSAN VALTOZATLAN (sajat, LEJART kartyak id-i, egy sorban): a fogyasztoja a
hol-merheto-felszinre.py, es egy bemeneti szerzodes csendes megvaltoztatasa rosszabb, mint a
vak folt. Az uj ket rovat a STDERR-re megy, nevesitve -- ugyanoda, ahova a `# N lejart` sor.
"""
import importlib.util
import pathlib
import sqlite3
import sys
from datetime import date

ITT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("kanon", ITT / "kor-kanonikus-sor-olvaso.py")
kanon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kanon)

DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"
MA = date.today().isoformat()


def utolso_kanonikus(kapcs, kid, leiras):
    """A kartya LEGUTOLSO kanonikus erteke es annak SZERZOJE (a komment-szal append-only)."""
    for tartalom, szerzo in kapcs.execute(
        "SELECT content, author FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC",
        (kid,),
    ):
        v = kanon.ertek(tartalom)
        if v:
            return v, szerzo
    return kanon.ertek(leiras), None


def main():
    kapcs = sqlite3.connect(DB, uri=True)
    kartyak = kapcs.execute(
        "SELECT id, COALESCE(description,'') FROM kanban_cards "
        "WHERE assignee='sanyiba' AND archived_at IS NULL AND status <> 'done' ORDER BY updated_at",
    ).fetchall()
    lejart, ma_esedekes = [], []
    for kid, leiras in kartyak:
        v, _ = utolso_kanonikus(kapcs, kid, leiras)
        if not v or v == "NINCS":
            continue
        if v < MA:
            lejart.append(kid)
        elif v == MA:
            ma_esedekes.append(kid)

    # A SZERZODES: stdout = sajat LEJART id-k, egy sorban (a hol-merheto-felszinre.py bemenete).
    print(" ".join(lejart))
    print(f"# {len(lejart)} lejart kartya, MA={MA}", file=sys.stderr)

    # (1) A MAI NAP SAJAT ROVATA -- a `v < MA` hatar epp ezt vagta le.
    print(
        f"# MA ESEDEKES ({len(ma_esedekes)}): {' '.join(ma_esedekes) if ma_esedekes else '-'}",
        file=sys.stderr,
    )

    # (2) EN IRTAM AZ UTOLSO KANONIKUS SORT MAS TABLAJAN -- az `assignee='sanyiba'` szuron kivul.
    #
    # >>> A CIMKE 2026-12-06-IG `SAJAT VALLALAS MAS TABLAJAN` VOLT, ES AZ ENNEL EROSEBBET
    #     ALLITOTT, MINT AMIT A SZURO MER. MERVE AZNAP, A NAPI KORBEN. <<<
    # A szuro a legutolso kanonikus komment SZERZOJET nezi (`szerzo == "sanyiba"`). A SZERZOSEG
    # PROXY, NEM AZ ALLITAS: az aznapi hat talalatbol EGYETLEN kartya sem RAM vart -- mind a
    # hatnak `VAR: boss` vagy `VAR: boss/Zsolt` volt az ervenyes sora, csak a kommentet en irtam.
    # Es a tevedes a MASIK iranyban is all: harom kartyan ALLT `VAR: sanyiba` ervenyes sor, es
    # ezekbol a rovat NULLAT hozott fel -- kettonel azert, mert a sor a LEIRASBAN all (ott nincs
    # szerzo), egynel azert, mert a legutolso kanonikus KOMMENT nem az a komment, amelyik a
    # `VAR:` sort hordozza (a datum-sor es a cimzett-sor KET kulon horgony).
    # A CIMZETT SZERINTI meres kulon all: `agents/sanyiba/sajat-vallalas-mas-tablajan.py`.
    # EZ A ROVAT MEGMARAD, mert van sajat haszna (hol hagytam nyomot mas tablajan), de a
    # cimkeje mostantol azt mondja, amit mer.
    idegen = kapcs.execute(
        "SELECT id, substr(title,1,55), COALESCE(assignee,'?') FROM kanban_cards "
        "WHERE archived_at IS NULL AND status <> 'done' AND COALESCE(assignee,'') <> 'sanyiba'",
    ).fetchall()
    sajat_masen = []
    for kid, cim, asg in idegen:
        v, szerzo = utolso_kanonikus(kapcs, kid, "")
        if v and v != "NINCS" and szerzo == "sanyiba":
            sajat_masen.append((v, kid, asg, cim))
    print(
        f"# EN IRTAM AZ UTOLSO KANONIKUS SORT MAS TABLAJAN ({len(sajat_masen)} / {len(idegen)} "
        "idegen kartyabol) -- EZ NEM 'ram var': a cimzettet a "
        "sajat-vallalas-mas-tablajan.py meri:",
        file=sys.stderr,
    )
    for v, kid, asg, cim in sorted(sajat_masen):
        jel = "LEJART" if v < MA else ("MA    " if v == MA else "jovo  ")
        print(f"#   {jel} {v} | {kid} | assignee={asg} | {cim}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
