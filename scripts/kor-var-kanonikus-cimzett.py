#!/usr/bin/env python3
"""Az ERVENYES kanonikus `VAR:` sor CIMZETTJE a sajat nyitott kartyaimon (boss keres, 14439).

MIERT NEM ELEG A "minden elofordulas" ALAK: a 14438-ban 31-et jelentettem, de azt a lekerdezes
UGY szamolta, hogy BARMELYIK komment tartalmaz-e `VAR: Zsolt` sort. A komment-szal APPEND-ONLY,
tehat egy regi sort egy ujabb FELULIRHAT -- es akkor a regi elofordulas ott marad a tablaban.
A 31 ezert FELSO KORLAT volt, es ezt a 14438-ban ki is mondtam.

AZ ERVENYES SOR DEFINICIOJA (a napi indito 2b. pontjabol, ami 244 nyitott kartyan MERVE lett):
visszafele a legfrissebb kommenttol az ELSO komment, AMI HORDOZ sort -- egy ujabb komment, amiben
NINCS kanonikus sor, NEM ervenytelenit egy regebbit ("a nincs benne HALLGATAS, nem tagadas").
ES A HORDOZO NEM CSAK A KOMMENT: a LEIRAS is az (merve 2026-10-27, ket hamis talalattal), de a
leiras a LEGREGEBBI reteg, tehat csak akkor dont, ha egyetlen komment sem hordoz sort.

HAROM CSAPDA, MIND MERVE, MIND BEEPITVE:
  - A MINTA SOR-ELEJI legyen: egy prozai emlites (`... a \"VAR: Zsolt\"-os sor ...`) kulonben
    hordozonak minosul. (1798 kulcsszavas kommentbol 223-on teved a horgony nelkuli alak.)
  - A MINTA FOGADJA EL MINDKET HELYESIRAST (`V[AÁ]R`, re.I): 30 napra merve a `VAR` 540 kontra
    `VÁR` 105 -- aki csak az egyiket keresi, a tobbseget vagy a kisebbseget nem latja.
  - A `NINCS` ERVENYES ALAK: `VAR: NINCS` azt jelenti, hogy mar nem var senkire. Ha a minta csak
    nevre illeszkedik, a `NINCS`-es komment "nem hordozonak" minosul, a kereso TOVABBLEP
    visszafele, es egy REGEBBI, mar ervenytelen cimzettet olvas ervenyesnek.
  - (NEGYEDIK, 2026-12-04-en sult el) A SOR-ELEJI horgony sem eleg, ha a PROZAI emlites MAGA all a
    sor elejen: `VÁR: 105 kontra VAR: 540 (az ekezet nelkuli 84%)` -- egy MERESI TABLAZAT sora,
    amit en magam irtam a kanonikus sorokrol. Az olvaso ezen MEGALLT, tehat a kartya VALODI sorat
    atlepte, es nem hibazott, hanem hiheto erteket adott. Szuro: a fej nem SZAMMAL kezdodik, es
    nem all a sorban MEG EGY `VAR:`.

AZ AGENS ARGUMENTUMBOL JON (boss keres, 14449/2). Elozoleg modul-konstans volt, es ezert a boss
MASOLATOT keszitett a sajat kartyaihoz -- vagyis a fajl maga kenyszeritette ki azt a ket peldanyt,
amitol a 14448-ban ovtam. Egy fajl, ket hivo.

ES KETFELE KONTROLL KELL, mert ket FUGGETLEN dolog tud elromlani (14449/1: a boss futasan a
kartya-kontrollok nem futottak le, mert az en harom kartyamra voltak hegyezve):
  (a) SZINTETIKUS onproba -- a READER-t (regex + osztalyozo) meri, kartya nelkul, tehat MINDEN
      agensnel lefut. Ha ez bukik, a szam ertelmetlen: a szkript 2-es kodddal all meg.
  (b) KARTYA-KONTROLL (`--kontroll <id>=<vart>`) -- azt meri, hogy a reader a HELYES ADATRA nez.
      Ezt nem lehet automatikusan szarmaztatni: a vart erteknek FUGGETLEN forrasbol kell jonnie,
      kulonben a referencia ugyanazon a kodon jon at, mint a mert dolog (sajat lap: a proba
      hatokore ES a referenciaja ket kulon tengely).
  Ha nem adsz kartya-kontrollt, a kimenet EZT KIMONDJA -- nem hallgat rola.
"""
import re
import sqlite3
import sys
import unicodedata

DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"


def argumentumok(argv):
    """<agens> [--kontroll <kartya-id>=<vart-osztaly>] ..."""
    agens = "sanyiba"
    kontrollok = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--kontroll":
            i += 1
            if i >= len(argv) or "=" not in argv[i]:
                raise SystemExit("hasznalat: --kontroll <kartya-id>=<vart-osztaly>")
            kid, _, vart = argv[i].partition("=")
            kontrollok.append((kid, vart))
        elif a in ("-h", "--help"):
            raise SystemExit(__doc__)
        elif a.startswith("-"):
            raise SystemExit(f"ismeretlen kapcsolo: {a}")
        else:
            agens = a
        i += 1
    return agens, kontrollok

# A flotta tagjai: ezek NEM "flottan kivuli" cimzettek.
FLOTTA = {"boss", "bulla", "iroda", "lucky", "marci", "michel", "safar", "sanyiba"}

# Sor-eleji `VAR:` hordozo. A csoport a sor MARADEKA (a cimzett + a magyarazat).
VAR = re.compile(r"^[ \t>*\-]*V[AÁ]R[ \t]*:[ \t]*(.+)$", re.M | re.I)

# A keres-azonosito, amit a 14438/14439 ota a sor hordozhat.
KERES_ID = re.compile(r"k[eé]rd[eé]s\s+kiment|telegram\s*#?\d{3,}", re.I)


def ekezet_nelkul(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def cimzett(sor_maradek: str) -> str:
    """A `VAR:` utani resz ELSO szava/neve, a magyarazo `--` elott."""
    fej = re.split(r"\s+--\s+|\s+—\s+|\(", sor_maradek, maxsplit=1)[0].strip()
    fej = fej.rstrip(".,;:")
    return fej


# EGY NEGYEDIK CSAPDA, amit a 2026-12-04-i elso futas HOZOTT KI, es a leirt harom nem fedett:
# a SOR-ELEJI horgony NEM eleg, ha a prozai emlites MAGA all a sor elejen. A
# `bar-altalanos-esemenyplogram-beallitasok` kartyan ez a sor allt (egy MERESI TABLAZAT sora,
# amit en magam irtam a kanonikus sorok helyesirasarol):
#     VÁR:         105   kontra   VAR:         540      (az ekezet nelkuli 84%)
# Az olvasom ezt HORDOZONAK vette, tehat a kartya VALODI sorat ATLEPTE -- es a kimenet nem hibazott,
# hanem egy hiheto cimzettet adott (`kontra`). A napi indito szovege ezt elore is kimondja:
# "Egy komment, ami az olvasot MAGYARAZZA, maga is elsul rajta."
# A SZURO: egy kanonikus `VAR:` sor cimzettet nevez meg, tehat (1) nem SZAMMAL kezdodik, es
# (2) nem all benne MEG EGY `VAR:` (az tablazat-sor, nem kanonikus sor).
MASODIK_VAR = re.compile(r"V[AÁ]R[ \t]*:", re.I)


def hordozo_sor(sor_maradek: str) -> bool:
    fej = cimzett(sor_maradek)
    if not fej:
        return False
    if re.match(r"\d", fej):
        return False
    if MASODIK_VAR.search(sor_maradek):
        return False
    return True


def osztaly(fej: str) -> str:
    n = ekezet_nelkul(fej)
    if n.startswith("nincs"):
        return "NINCS"
    # az elso szo alapjan dontunk, de a "Zsolt es a boss" alakot is elkapjuk
    szavak = re.findall(r"[a-z]+", n)
    if not szavak:
        return "ERTELMEZHETETLEN"
    if "zsolt" in szavak:
        return "Zsolt"
    for sz in szavak:
        if sz in FLOTTA:
            return "flotta:" + sz
    return "mas:" + szavak[0]



# --- (a) SZINTETIKUS ONPROBA: a READER-t meri, kartya nelkul ---------------------------------
# Minden eset egy MERT csapdabol szarmazik, nem kitalalt. A "hordozo?" oszlop azt mondja, hogy a
# sor kanonikus sornak szamit-e; a "varos osztaly" pedig a cimzett osztalyozasat.
ONPROBA = [
    # (szoveg,                                             hordozo?, vart osztaly)
    ("VÁR: Zsolt -- dontes a betetdijrol",                  True,  "Zsolt"),
    ("VAR: Zsolt -- ekezet nelkuli alak (a 30 napos 84%)",  True,  "Zsolt"),
    ("vár: zsolt -- kisbetus alak",                         True,  "Zsolt"),
    ("  >  VÁR: boss -- idezett/listazott sor",             True,  "flotta:boss"),
    ("VÁR: NINCS -- nyilvantartas, sosem zarul",            True,  "NINCS"),
    # a NEGYEDIK csapda: meresi tablazat sora, sor elejen a kulcsszoval
    ("VÁR: 105 kontra VAR: 540 (az ekezet nelkuli 84%)",    False, None),
    ("VÁR: 12 nap -- szammal kezdodo fej",                  False, None),
    # prozai emlites, NEM a sor elejen -> nem hordozo
    ("a kartyan egy VÁR: Zsolt sor all, de ez proza",       False, None),
]


def onproba_futtat():
    hiba = []
    for szoveg, hordozo_e, vart in ONPROBA:
        talalatok = [x for x in VAR.finditer(szoveg) if hordozo_sor(x.group(1))]
        tenyleg = bool(talalatok)
        if tenyleg != hordozo_e:
            hiba.append(f"hordozo-dontes: {szoveg[:52]!r} -> {tenyleg}, vart {hordozo_e}")
            continue
        if hordozo_e:
            kapott = osztaly(cimzett(talalatok[-1].group(1)))
            if kapott != vart:
                hiba.append(f"osztaly: {szoveg[:52]!r} -> {kapott!r}, vart {vart!r}")
    return hiba


def main(argv) -> int:
    agens, kartya_kontrollok = argumentumok(argv)

    # Az onproba ELOSZOR fut: ha a reader romlott el, a szam ertelmetlen.
    hibak = onproba_futtat()
    print(f"=== (a) SZINTETIKUS ONPROBA: {len(ONPROBA)} eset ===")
    if hibak:
        print("  BUKOTT, tehat a READER romlott el -- a szam NEM ertelmezheto:")
        for h in hibak:
            print("   ", h)
        return 2
    print("  MIND OK (ket helyesiras, kisbetu, idezett sor, NINCS, tablazat-sor, szamos fej, proza)")
    print()
    print(f"agens: {agens}")

    k = sqlite3.connect(DB, uri=True)
    kartyak = k.execute(
        """SELECT id, status, priority, COALESCE(description, ''),
                  ROUND((strftime('%s','now') - updated_at) / 86400.0, 1)
           FROM kanban_cards
           WHERE assignee = ? AND archived_at IS NULL AND status <> 'done'
           ORDER BY updated_at""",
        (agens,),
    ).fetchall()

    naiv_zsolt = set()   # a 14438-as alak: BARMELYIK kommentben van `VAR: Zsolt`
    ervenyes = {}        # kartya -> (osztaly, fej, honnan, van_keres_id)

    for kid, allapot, prio, leiras, napos in kartyak:
        kommentek = k.execute(
            "SELECT content FROM kanban_comments WHERE card_id = ? ORDER BY created_at DESC",
            (kid,),
        ).fetchall()

        # A NAIV alak, hogy a ket szam KULONBSEGE is kijojjon
        for (tartalom,) in kommentek:
            for m in VAR.finditer(tartalom):
                if hordozo_sor(m.group(1)) and osztaly(cimzett(m.group(1))) == "Zsolt":
                    naiv_zsolt.add(kid)
                    break

        # Az ERVENYES alak: visszafele az ELSO HORDOZO
        talalt = None
        for (tartalom,) in kommentek:
            m = [x for x in VAR.finditer(tartalom) if hordozo_sor(x.group(1))]
            if m:
                sor = m[-1].group(1)          # egy kommentben a LEGUTOLSO sor az ervenyes
                talalt = (sor, "komment")
                break
        if talalt is None:
            m = [x for x in VAR.finditer(leiras) if hordozo_sor(x.group(1))]
            if m:
                talalt = (m[-1].group(1), "leiras")

        if talalt is None:
            ervenyes[kid] = ("HORDOZO NELKUL", "", "-", False, allapot, prio, napos)
        else:
            sor, honnan = talalt
            fej = cimzett(sor)
            ervenyes[kid] = (osztaly(fej), fej, honnan, bool(KERES_ID.search(sor)), allapot, prio, napos)

    # --- KIMENET ---
    print(f"sajat nyitott kartya: {len(kartyak)}")
    print()
    print("=== AZ ERVENYES KANONIKUS `VAR:` SOR CIMZETTJE SZERINT ===")
    szamlalo = {}
    for kid, (o, *_rest) in ervenyes.items():
        kulcs = o if (o in ("Zsolt", "NINCS", "HORDOZO NELKUL") or o.startswith("flotta:")) else o
        szamlalo[kulcs] = szamlalo.get(kulcs, 0) + 1
    for kulcs in sorted(szamlalo, key=lambda x: -szamlalo[x]):
        print(f"  {kulcs:24s} {szamlalo[kulcs]:3d}")

    zsolt = {kid: v for kid, v in ervenyes.items() if v[0] == "Zsolt"}
    print()
    print(f"=== A KERT SZAM: ERVENYES `VAR: Zsolt` -> {len(zsolt)} kartya ===")
    print(f"    minden elofordulas (FELSO KORLAT, a felulirt sorokkal): {len(naiv_zsolt)}")
    tul = sorted(naiv_zsolt - set(zsolt))
    print(f"    tehat {len(tul)} kartyan a `VAR: Zsolt` sor MAR FELULIRVA (vagy nem az ervenyes)")
    print()
    print("    kartya                                        prio    napos  keres-id  cimzett-fej")
    for kid, v in sorted(zsolt.items(), key=lambda x: -x[1][6]):
        o, fej, honnan, van_id, allapot, prio, napos = v
        print(f"    {kid[:44]:44s} {prio:7s} {napos:6.1f}  {'IGEN' if van_id else 'nincs':8s}  {fej[:40]} [{honnan}]")

    van = sum(1 for v in zsolt.values() if v[3])
    print()
    print(f"    ebbol KERES-AZONOSITOT hordoz: {van} | NEM hordoz: {len(zsolt) - van}")

    print()
    print("=== (b) KARTYA-KONTROLL: a reader a HELYES ADATRA nez-e ===")
    if not kartya_kontrollok:
        print("  NEM FUTOTT: nem adtal `--kontroll <id>=<vart>` part.")
        print("  A fenti szam ezert azt mondja, amit a reader LAT, de nem igazolja, hogy a")
        print("  helyes adatra nez. A vart erteknek FUGGETLEN forrasbol kell jonnie (egy kartya,")
        print("  aminek az allapotat MASHONNAN tudod), kulonben a kontroll korkoros.")
    else:
        futott = 0
        for proba, varunk in kartya_kontrollok:
            v = ervenyes.get(proba)
            if v is None:
                print(f"  ? {proba}: NINCS {agens} nyitott halmazaban -- EZ A KONTROLL NEM FUTOTT")
                continue
            futott += 1
            jo = "OK  " if v[0] == varunk else "HIBA"
            print(f"  {jo} {proba}: ervenyes cimzett = {v[0]!r} (vart: {varunk!r}), honnan: {v[2]}")
        print(f"  futott: {futott} / kert: {len(kartya_kontrollok)}"
              + ("   <- a nem futott kontroll nem 'rendben', hanem HIANYZO kontroll" if futott < len(kartya_kontrollok) else ""))

    k.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
