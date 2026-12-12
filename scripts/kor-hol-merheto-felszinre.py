#!/usr/bin/env python3
"""A LEJART kanonikus sor melle allo `HOL MERHETO` sor FELSZINRE HOZASA (napi indito, 2b pont).

MIERT: egy lejart sor megszamolasa nem ellenorzes. 2026-10-12-en tiz lejart "VAR: boss" kartyam
allt, es KETTONEL a munka MAR BENT VOLT a fo agban -- mindkettot EGY parancs mondta meg, amit a
kartya maga irt fel, es amit senki nem futtatott. A lejart lista HARMADA hamis volt.

A SOR-ELEJE HORGONY KOTELEZO (merve 2026-11-25 a teljes kanban_comments tablan): a horgony nelkuli
`instr`/`LIKE` 1798 kulcsszavas kommentbol 223-on (12,4%) teved -- 83-on csak PROZAI emlites all
(hamis hordozo), 140-en egy prozai emlites ELOBB jon, mint a valodi sor (rossz szoveget mutat).
ES AZ EKEZETES ALAK VALODI: 687 ekezet nelkuli mellett 49 ekezetes komment (6,7%).

A FUTTATASI DONTES NEM EZ A SZKRIPT: a kommentbol vett parancsot vakon NEM futtatunk (a komment-szal
sok iro altal irt, append-only szoveg). Ez a szkript csak FELSZINRE HOZ.
"""
import re
import sqlite3
import sys

DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"

# SOR-ELEJI horgony, mindket helyesiras, re.I -- ugyanaz az elv, mint a kanonikus sornal.
MERO = re.compile(r"^[ \t>*-]*HOL M[EÉ]RHET[OŐ]", re.M | re.I)

# A STRING-SZAMOLO MERO FELISMERESE -- a boss kerese (13779), a 2026-11-27-i sajat kar nyoman.
#
# MIERT: egy `HOL MERHETO` sor, ami `grep -c`-vel egy KOD-STRINGET szamol, hamis negativot ad
# abban a pillanatban, amikor a javitas egy MAGYARAZO KOMMENTTEL egyutt erkezik, ami IDEZI a regi
# alakot -- es nalunk ez nem kivetel, hanem szokas (minden javitas melle odakerul a "mi volt a
# regi alak" indoklas). Az `e832a513` kartyan ez 8 napig egy KESZ munkat tartott "meg nem
# elesnek": a talalat a fajl 227. soraban egy kommentben allt.
#
# EZERT A SZKRIPT NEM CSAK FELSZINRE HOZ, HANEM JELZI A SERULEKENY ALAKOT. A szures szovege EGY
# helyen all (ezt kell a `grep -c` ELE tenni), hogy ne gepeljuk ujra minden kartyan.
# >>> ES A SZURO ALAKJA A FAJL NYELVETOL FUGG. A 2026-12-11-IG ITT ALLO EGYETLEN ALAK JS/TS-RE
# SZABOTT, ES A KET MAI TALALAT EGYIKE SEM JS (merve ugyanaznap, a napi korben). <<<
#
# A detektor HELYESEN ismeri fel az osztalyt (string-szamolo mero, amit egy IDEZO komment hamissa
# tesz), de a kiirt remedium rossz fajtara szolt:
#   room-booker-docs-ag-merge-var  -> replit.md   (markdown proza, nincs `//` komment)
#   bar-nezet-valtozas-...         -> src/views/*.html  (HTML-komment: `<!-- ... -->`)
# MERVE 2026-12-11, a bar nezeteken: 17 HTML-komment all a harom fajlban (kijelzo 13, beallitasok 2,
# pult 2), es a KONTROLL megmutatta, hogy a JS-alak atengedi oket:
#   printf '  <!-- regen itt location.reload allt -->\n' | grep -vE '^\s*(//|\*|/\*)' | grep -c 'location.reload'
#   -> 1        (vagyis a szuro NEM szur: a hamis talalat atmegy)
# Tehat egy JS-re szabott szuro egy HTML-fajlon MEGNYUGTATO nullat ad a szuro MUKODESEROL, miközben
# a vizsgalt hibamodot egyaltalan nem fedi. Ugyanaz az alak, mint amiert ez a detektor letezik.
#
# A NYELV SZERINTI ALAK (a kiirasban mind a harom megjelenik, hogy ne gepeljuk ujra):
KOMMENT_SZURES = r"""grep -vE '^\s*(//|\*|/\*)'"""
KOMMENT_SZURES_HTML = (
    r"""python3 -I -c 'import re,sys;sys.stdout.write("""
    r"""re.sub(r"<!--.*?-->", "", open(sys.argv[1],encoding="utf-8").read(), flags=re.S))' <fajl>"""
)
KOMMENT_SZURES_MD = (
    "markdown-nal nincs kod-komment: a hamis hordozo egy IDEZO MONDAT vagy kodblokk, "
    "tehat a mero menjen a VISELKEDESRE (pl. `git merge-base --is-ancestor <ag> origin/main`), "
    "ne string-szamolasra"
)
GREP_SZAMOLO = re.compile(r"grep\s+-[a-zA-Z]*c\b")
# Komment-szuro JELENLETE: `grep -v`, `--invert-match`, vagy egy sed-es torles.
KOMMENT_SZURO_JELEN = re.compile(r"grep\s+-[a-zA-Z]*v|--invert-match|sed\s+[^|]*\bd\b")


def serulekeny(sor: str) -> bool:
    """String-szamolo mero komment-szures NELKUL -> a sajat javitasan bukik el."""
    return bool(GREP_SZAMOLO.search(sor)) and not KOMMENT_SZURO_JELEN.search(sor)


def main(idk):
    # >>> URES BEMENET -> NEM-NULLA KILEPESI KOD. MERVE 2026-12-07, SAJAT KAR, A NAPI KORBEN. <<<
    # Ez a szkript ARGUMENTUMBOL olvas (`sys.argv`), nem STDIN-rol. Aznap `< lejart.txt`-tel
    # hivtam, tehat NULLA azonositot kapott -- es a lenti kosar-osszeg kontroll
    # (`talalt + len(nelkul) == len(idk)`) URES bemeneten is IGAZ, mert 0 + 0 == 0.
    # A kimenet igy ez volt:  "--- HOL MERHETO sora VAN: 0 | NINCS: 0 | kert: 0 ---"
    #                         "kosar-osszeg EGYEZIK: True"
    # ami BETURE ugy nez ki, mint egy tiszta kor. A kontroll atment, es semmit nem igazolt.
    # EGY KONTROLL, AMI URES BEMENETEN IS ATMEGY, NEM KONTROLL -- ezert itt a nulla HIBA,
    # nem eredmeny. (Ugyanaznap ugyanez az alak elsult a postalada-kontrollomon is: ott az
    # ablakban egyaltalan nem jott uzenet, tehat a "pozitiv kontroll" ures halmazon futott.)
    if not idk:
        print(
            "URES BEMENET: nulla kert azonosito. A kosar-osszeg kontroll ilyenkor VAKUUM "
            "(0+0==0), tehat a 'tiszta' kimenet semmit nem igazolna -- ezert allok meg.",
            file=sys.stderr,
        )
        print(
            "A HELYES HIVAS (argumentum, nem STDIN):\n"
            "  xargs -a <a lejart-idk fajlja> python3 -I hol-merheto-felszinre.py",
            file=sys.stderr,
        )
        return 3
    kapcs = sqlite3.connect(DB, uri=True)
    talalt, nelkul = 0, []
    for kid in idk:
        kommentek = kapcs.execute(
            "SELECT content, datetime(created_at,'unixepoch','localtime') "
            "FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC",
            (kid,),
        ).fetchall()
        leiras = kapcs.execute(
            "SELECT COALESCE(description,'') FROM kanban_cards WHERE id=?", (kid,)
        ).fetchone()
        sor = None
        honnan = None
        for tartalom, mikor in kommentek:
            m = MERO.search(tartalom or "")
            if m:
                sor = tartalom[m.start() : m.start() + 320].replace("\n", " ")
                honnan = f"komment {mikor}"
                break
        if not sor and leiras:
            m = MERO.search(leiras[0])
            if m:
                sor = leiras[0][m.start() : m.start() + 320].replace("\n", " ")
                honnan = "leiras"
        if sor:
            talalt += 1
            print(f"\n=== {kid} ({honnan}) ===\n{sor}")
            if serulekeny(sor):
                print(
                    "    >>> FIGYELEM: ez a mero KOD-STRINGET szamol komment-szures NELKUL.\n"
                    f"    >>> JS/TS fajlra, a `grep -c` ELE:  {KOMMENT_SZURES}\n"
                    f"    >>> HTML-re (a JS-alak ATENGEDI a `<!-- -->`-t, merve 2026-12-11):\n"
                    f"    >>>   {KOMMENT_SZURES_HTML}\n"
                    f"    >>> MARKDOWN/proza: {KOMMENT_SZURES_MD}\n"
                    "    >>> Indok: a javitas melle irt magyarazo komment IDEZI a regi alakot,\n"
                    "    >>> tehat a mero pont a javitas pillanataban valik hamissa (e832a513: 8 nap)."
                )
        else:
            nelkul.append(kid)

    print(f"\n--- HOL MERHETO sora VAN: {talalt} | NINCS: {len(nelkul)} | kert: {len(idk)} ---")
    print(f"kosar-osszeg EGYEZIK: {talalt + len(nelkul) == len(idk)}")
    if nelkul:
        print("NINCS merojuk (a kanonikus sor csak datumot hordoz, bizonyitekot nem):")
        for kid in nelkul:
            print(f"  {kid}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
