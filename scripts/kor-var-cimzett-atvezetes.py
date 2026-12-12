#!/usr/bin/env python3
"""A boss 14694-es dontesenek atvezetese 12 kartyara: komment-fajlok ELOALLITASA es ELOMERESE.

MIERT SZKRIPT ES NEM 12 KEZI SZOVEG: a kartya-specifikus reszt (`mire var`) a MAR MEGLEVO,
ervenyes `VAR:` sor farkabol veszem at, nem gepelem ujra -- 12 kezi atiras 12 eselyt ad arra,
hogy egy sor szovege elcsusszon attol, ami a kartyan all. A dontesi logikat
(hordozo-e, ki a cimzett) a `var-kanonikus-cimzett.py`-bol hivom.

A SZKRIPT NEM KULD. Ket kimenete van: a komment-fajlok es egy ELOMERO tabla (hordozo-sorok
darabszama, a datum-olvaso erteke, a cimzett-olvaso erteke). Kuldeni csak azt szabad, aminek a
tablaja 1/1-et mutat.

AMIT A FARK-ATVETEL NEM TUD: egy sortoresnel elvagott sor farka CSONKA (a `store-reports`
soranal `... (a Drive-ag` a vege). A csonkan nyitott zarojeles reszt ezert LEVAGOM, es nem
probalom kitalalni a folytatast.
"""
import importlib.machinery
import importlib.util
import re
import sqlite3
import sys

AG = "/root/marveen/marveen/marveen/marveen/agents/sanyiba/"
DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"


def modul(nev, ut):
    b = importlib.machinery.SourceFileLoader(nev, ut)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(nev, b))
    b.exec_module(m)
    return m


V = modul("varcim", AG + "var-kanonikus-cimzett.py")
D = modul("kanon", AG + "kanonikus-sor-olvaso.py")

# A boss 14694-es dontese szerinti harom alak. Az ertek: (uj_var_sor_sablon, indoklas_kulcs)
#   'kiment'  -> egyetlen kartya, elsokezbol igazolt kikuldessel
#   'ujra'    -> 7164719b, a keres kint van valasz nelkul 84 napja
#   'nem'     -> a tobbi 10: a boss kimeno forgalmaban nincs kikuldes
TERV = {
    "kontakt-betoltes-friss-1669": "kiment",
    "7164719b": "ujra",
    "room-booker-emlekezteto-jelolo-per-foglalas": "nem",
    "d3794d21": "nem",
    "397f0b0b": "nem",
    "hang-szatellit-visszakerdezes": "nem",
    "store-reports-ignoralasi-mintak-elobb": "nem",
    "bar-rendelesi-rendszer-3-nezet": "nem",
    "bar-refill-reklamszoveg-jovahagyas": "nem",
    "b1ff8771": "nem",
    "termekfoto-telefonos-felvetel-pilot": "nem",
    "bevetel-ean-jelolo-nincs-ean-a-szamlan": "nem",
}

# Hamis illeszkedesek, amiket a boss NEVESITETT: a kartyara ra kell irni, kulonben egy kesobbi
# olvaso ugyanazt a Telegram-azonositot bizonyiteknak veszi.
HAMIS_ILLESZKEDES = {
    "bar-refill-reklamszoveg-jovahagyas":
        "a 6055-os uzenet (`telepitsem?`) egy MASIK kerdes volt (egy beviteli mezo telepitese), "
        "NEM a reklamszoveg jovahagyasa",
    "bar-rendelesi-rendszer-3-nezet":
        "az 5443-as uzenet a spec NYUGTAZASA volt, NEM a hasznalat-visszajelzes kerese",
    "room-booker-emlekezteto-jelolo-per-foglalas":
        "a 7059-es uzenet mas kerdes volt (idozona-javitas jovahagyasa), NEM az uj oszlop",
}

FEJ = (
    "sanyiba -- A CIMZETT JAVITASA: A KERDES NEM MENT KI (boss 14694, 2026-12-08)\n"
    "\n"
    "A kartyan eddig `VAR: Zsolt` allt, keres-azonosito NELKUL. A boss ma megmerte a SAJAT KIMENO\n"
    "Telegram-forgalmat (conversation_log, kereses a kartya-azonositora es a sor kulcsszavaira), es\n"
    "erre a kartyara NEM talalt kikuldest. A sor tehat azt allitotta, hogy Zsolt valaszara varunk,\n"
    "holott a kerdes meg ki sem ment -- nem elavult allitas volt, hanem hamis.\n"
)

HATAR = (
    "\nA KERESES HATARA, ahogy a boss kimondta: kulcsszavas LIKE a kimeno szovegen, tehat egy\n"
    "ATFOGALMAZOTT kerdes kimaradhat. A `VAR: boss` ezert a biztonsagos alak, es a bukas iranya\n"
    "szandekos: ha kiderul, hogy megis kiment, a sor egy nappal tovabb mondja, hogy a boss a\n"
    "gazda -- forditva (hamis `VAR: Zsolt`) maga az ALLITAS lenne hamis.\n"
)

KISERO = (
    "\nEz 12 kartya kozul az egyik: a 13 ervenyes `VAR: Zsolt` sorbol 11-en nem volt azonosito\n"
    "(mereem: 14692), es a boss egyetlen kartyan talalt elsokezbol igazolt kikuldest. A sor\n"
    "`VAR: Zsolt`-ra csak akkor ter vissza, amikor a boss kikuldte es visszaadta az azonositot.\n"
)


def fark(sor: str) -> str:
    """A `VAR:` sor farka: a cimzett-fej utani resz, csonka zarojeles veggel levagva."""
    t = sor.strip()
    if " -- " in t:
        t = t.split(" -- ", 1)[1].strip()
    # Csonkan nyitott zarojeles reszt levagjuk (sortoresnel elvagott sor).
    if t.count("(") > t.count(")"):
        t = t[: t.rfind("(")].strip().rstrip(",;")
    return t


def komment(kid: str, ag: str, farok: str) -> str:
    if ag == "kiment":
        return (
            "sanyiba -- A KIKULDES IGAZOLVA, AZ AZONOSITO FELIRVA (boss 14694, 2026-12-08)\n"
            "\n"
            "A boss megmerte a sajat kimeno Telegram-forgalmat (conversation_log), es EZ AZ EGYETLEN\n"
            "kartya a 12 kozul, amelyen a kikuldes elsokezbol igazolt: **Telegram 5854, 2026-10-29\n"
            "07:58 UTC** (`Dontes kell: a hirlevel feliratkozoi lista frissitese`, 1 669 uj\n"
            "feliratkozo, 24 778 vs 23 461). Valasz nincs rogzitve, tehat a kerdes **40 napja** kint\n"
            "van.\n"
            "\nAMIT EZ A SORON JAVIT: a 12-04-i kikotes szerint a `VAR: Zsolt` sor a keres\n"
            "azonositojat is hordozza, mert a sor az ELKULDES SZANDEKAT rogziti, nem a tenyet. Itt a\n"
            "teny megvan, csak az azonosito nem volt rajta -- vagyis a sor IGAZ volt, de nem\n"
            "ellenorizheto. Most mar az.\n"
            "\nA 40 nap maga a lelet: nem az azonosito hianyzott, hanem a valasz. A boss a 12-11-i\n"
            "kikuldesben ujrakerdezi, es ott dolgozik azon, hogy a 11 nyitott kerdes kozul MELYIK\n"
            "erdemel Zsolt idejet -- egy szamra szukitve, nem tizenegyet egyszerre.\n"
            + KISERO +
            f"\nVAR: Zsolt -- {farok} (kerdes kiment: Telegram 5854, 2026-10-29)\n"
            "VISSZATERES: 2026-12-11\n"
        )
    if ag == "ujra":
        return (
            "sanyiba -- A KERES KINT VAN VALASZ NELKUL 84 NAPJA: UJRAKERDEZES, NEM UJ KERDES\n"
            "(boss 14694, 2026-12-08)\n"
            "\n"
            "A soron allo azonosito ERVENYES: **Telegram 3641, 2026-09-15**, a boss sajat kimeno\n"
            "forgalmabol igazolva. Tehat itt nem az volt a baj, amit a mai korben a tobbi kartyan\n"
            "talaltam (hogy a sor kikuldest allit, ami nem tortent meg) -- a kikuldes megtortent,\n"
            "**es azota 84 nap telt el valasz nelkul.**\n"
            "\nAMIERT A SOR IGY IS FELREVISZ, es ez a mai lecke: egy azonositoval ellatott\n"
            "`VAR: Zsolt` sor ELLENORIZHETO, de attol nem lesz FRISS. A 12-04-i kikotes azt zarja be,\n"
            "hogy a kikuldes SZANDEKAT tenynek olvassuk; azt nem, hogy egy 84 napos kiment kerdes\n"
            "ugyanugy `varunk ra`-nak latszik, mint egy harom napos. A kartya a kiirt kora nelkul\n"
            "rendezettnek latszott.\n"
            "\nA boss dontese: ma NEM kuldi ujra. A 12-11-i kikuldesben eldonti, hogy a 11 nyitott\n"
            "kerdes kozul MELYIK erdemel Zsolt idejet -- egy szamra szukitve. A cimzett tehat addig\n"
            "o, nem Zsolt: a kovetkezo lepes (ujrakerdezes vagy elengedes) az ove.\n"
            + KISERO +
            f"\nVAR: boss -- ujrakerdezes Zsolthoz: {farok}; az eredeti kerdes (Telegram 3641)\n"
            "2026-09-15 ota valasz nelkul all\n"
            "VISSZATERES: 2026-12-11\n"
        )
    szoveg = FEJ
    if kid in HAMIS_ILLESZKEDES:
        szoveg += (
            "\nEGY HAMIS ILLESZKEDEST A BOSS NEVESITETT, es ezert kerul a kartyara: "
            + HAMIS_ILLESZKEDES[kid]
            + ".\nEnelkul egy kesobbi olvaso ezt az azonositot bizonyiteknak vehetne a kikuldesre --\n"
            "egy MEGLEVO, de MAS kerdesre mutato azonosito rosszabb, mint a hianyzo: elolvashato,\n"
            "ertelmesnek latszik, es mashova visz.\n"
        )
    szoveg += HATAR + KISERO
    szoveg += f"\nVAR: boss -- a kerdes kikuldese Zsolthoz: {farok}\nVISSZATERES: 2026-12-11\n"
    return szoveg


VISSZA = re.compile(r"^[ \t>*-]*VISSZAT[EÉ]R[EÉ]S[ \t]*:", re.M | re.I)
MERO = re.compile(r"^[ \t>*-]*HOL M[EÉ]RHET[OŐ]", re.M | re.I)

k = sqlite3.connect(DB, uri=True)
sorszam = 0
hiba = 0
print(f"{'fajl':26s} {'kartya':46s} {'VAR':4s} {'VISSZ':6s} {'MERO':5s} {'datum':11s} cimzett")
for kid, ag in TERV.items():
    kommentek = [c for (c,) in k.execute(
        "SELECT content FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC", (kid,)
    ).fetchall()]
    leiras = (k.execute("SELECT COALESCE(description,'') FROM kanban_cards WHERE id=?",
                        (kid,)).fetchone() or [""])[0]
    talalt = None
    for tartalom in kommentek + [leiras]:
        m = [x for x in V.VAR.finditer(tartalom) if V.hordozo_sor(x.group(1))]
        if m:
            talalt = m[-1].group(1)
            break
    if talalt is None:
        print(f"!! {kid}: NINCS ervenyes VAR sor -- kihagyva, kezzel kell megnezni")
        hiba += 1
        continue

    szoveg = komment(kid, ag, fark(talalt))
    sorszam += 1
    fajl = f"api-komment-{sorszam:02d}.txt"
    with open(AG + fajl, "w", encoding="utf-8") as f:
        f.write(szoveg)

    nv = len([x for x in V.VAR.finditer(szoveg) if V.hordozo_sor(x.group(1))])
    nvissza = len(VISSZA.findall(szoveg))
    nmero = len(MERO.findall(szoveg))
    datum = D.ertek(szoveg)
    varsor = [x for x in V.VAR.finditer(szoveg) if V.hordozo_sor(x.group(1))]
    cim = V.cimzett(varsor[-1].group(1)) if varsor else "-"
    jo = (nv == 1 and nvissza == 1 and datum == "2026-12-11")
    if not jo:
        hiba += 1
    print(f"{fajl:26s} {kid:46s} {nv:<4d} {nvissza:<6d} {nmero:<5d} {str(datum):11s} "
          f"{cim}{'' if jo else '   <-- NEM KULDHETO'}")

print(f"\nkesz: {sorszam} komment-fajl | hiba: {hiba}")
sys.exit(1 if hiba else 0)
