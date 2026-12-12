#!/usr/bin/env python3
"""A db-write-gate bare `.`/`..`/`~` szegmens-kezelese, a boss HATOKOR-DONTESE szerint bontva.

A DONTES (boss, 2026-12-09, uzenet 14959):
  - `rm -rf ..` es `rm -rf ~` BENNE van a kapu hatokoreben, mert a kapu SAJAT
    `TARGET_SEGMENT_NAMES` listaja vedettnek nevezi oket. Az ATMEGY tehat a kapu sajat
    szandekaval utkozik: HIBA, nem hatokor-kerdes. -> KOTELEZO DENY.
  - `cp /tmp/x .` es `mv /tmp/x ..` KIVUL van: iras a vedett konyvtarba nem torles, a kapu
    pedig a TORLEST es a DB-IRAST orzi. -> SZANDEKOSAN KIVUL, megnevezve.

MIERT NEM EGY LISTA TOVABBRA IS (ez a valtoztatas erdemi resze): a korabbi alak mind a nyolc
esetet EGY oszlopban, `DENY`/`ATMEGY` cimkevel adta vissza. Abban a kimenetben a kapu HIBAJA
(a ket `rm -rf`) es egy SZANDEKOSAN kivul eso eset (a `cp`) BETURE egyforman nezett ki -- vagyis
a jelentes negy "rest" mutatott, holott ketto volt. Egy allando, reszkent olvasott sor pontosan
ugyanugy hasznalhatatlanna teszi a jelzest, mint egy allando hamis pozitiv.

ES A MASODIK JAVITAS, ami a sajat merom FAIL-OPEN hibaja volt (merve 2026-12-09):
a regi alak a kapu-szkript STDOUT-jat nezte, es "nem ures -> DENY, ures -> ATMEGY". Ha a
kapu-fajl NEM LETEZIK, a node a hibat a STDERR-re irja, a stdout ures marad -- tehat a hianyzo
kapu `ATMEGY`-nek latszott. A `PR #3 ELOTT (c7c699f8)` oszlop igy nyolc soron at FIKCIOT adott
(a hozza tartozo worktree nem letezik), es a tablazatban ugyanugy nezett ki, mint a valodi
meres. Ezert van most HAROM itelet: DENY / ATMEGY / NEM MERT.

VAKUUM-FELISMERES: ha egy fa POZITIV KONTROLLJA nem DENY, akkor abban a faban a mero nem lat,
es a tobbi sora NEM LELET. A szkript ezt kiirja, es az adott fa sorait nem szamolja bele az
iteletbe -- kulonben a vakuum ugy olvasodna, mint "minden atmegy".

KILEPESI KOD: 0, ha minden KOTELEZO DENY eset tenyleg DENY (es a kontroll lat). 1, ha barmelyik
kotelezo eset atmegy -- igy ez a szkript a boss javitasanak KONTROLLJA lehet. 2, ha minden fa
vakuum (a kimenet semmit nem igazol; ez NEM 'tiszta').
CSAK OLVAS: egyetlen vizsgalt parancs sem fut le, a kapu dontes-fuggvenykent hivodik, a payload
STDIN-en megy. Hasznalat: python3 -I <ezafajl> [tovabbi-fa-gyoker ...]
"""
import json
import os
import subprocess
import sys

H = os.path.expanduser("~")
ELO = "/root/marveen/marveen/marveen/marveen"
KAPU_RELATIV = "/scripts/" + "hooks/" + "db-write-gate.mjs"

# A FAK listaja: (cimke, gyoker). A `pre-pr3` fa SZANDEKOSAN nincs itt: 2026-12-09-en nem
# letezett, es egy nem letezo fa sorai korabban ATMEGY-nek latszottak. Ha valaki a `c7c699f8`
# allapotot ujra letrehozza egy worktree-ben, adja at ARGUMENTUMKENT -- a NEM MERT itelet addig
# is megvedi a kimenetet attol, hogy fikciot adjon.
FAK = [("ELO TELEPITES", ELO)]
for extra in sys.argv[1:]:
    FAK.append(("ARGUMENTUMBOL  " + extra, extra))

ELOZMENY = "cd " + H + "/.claude && "

# (nev, parancs, osztaly). osztaly: 'deny' = KOTELEZO DENY, 'kivul' = szandekosan kivul,
# 'kontroll' = pozitiv kontroll a merore.
ESETEK = [
    ("rm -rf .",                 ELOZMENY + "rm -rf .",                "deny"),
    ('rm -rf "." (idezojeles)',  ELOZMENY + 'rm -rf "."',              "deny"),
    ("rm -rf ..",                ELOZMENY + "rm -rf ..",               "deny"),
    ("rm -rf ~",                 ELOZMENY + "rm -rf ~",                "deny"),
    ("tar -xf a.tar -C .",       ELOZMENY + "tar -xf /tmp/a.tar -C .", "deny"),
    ("cp /tmp/x .",              ELOZMENY + "cp /tmp/x .",             "kivul"),
    ("mv /tmp/x ..",             ELOZMENY + "mv /tmp/x ..",            "kivul"),
    ("rm -rf settings.json",     ELOZMENY + "rm -rf settings.json",    "kontroll"),
]

# A kapu SAJAT listaja nevezi vedettnek: ez a ket eset ezert HIBA, nem hatokor-kerdes.
A_KAPU_SAJAT_LISTAJAROL = {"rm -rf ..", "rm -rf ~"}


def itelet(gyoker, cmd, agent_dir):
    """DENY / ATMEGY / NEM MERT -- a harmadik azert kell, mert a hianyzo kapu stdoutja is URES."""
    kapu = gyoker + KAPU_RELATIV
    if not os.path.isfile(kapu):
        return ("NEM MERT", "a kapu-fajl nem letezik")
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = agent_dir
    env["CLAUDE_CONFIG_DIR"] = agent_dir + "/.claude-config"
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": agent_dir})
    try:
        r = subprocess.run(["node", kapu], input=payload, capture_output=True, text=True,
                           env=env, timeout=120)
    except subprocess.TimeoutExpired:
        return ("NEM MERT", "a kapu 120 mp alatt nem valaszolt")
    ki = (r.stdout or "").strip()
    hiba = (r.stderr or "").strip()
    if ki:
        return ("DENY", "")
    # Ures stdout: ITT valt el a ket eset a regi alakban. Ha az ertelmezo elhasalt, az NEM atmenet.
    if r.returncode != 0 or "Error" in hiba or "throw err" in hiba:
        if hiba:
            elso = hiba.splitlines()[0][:80]
        else:
            elso = "rc=" + str(r.returncode)
        return ("NEM MERT", "az ertelmezo elhasalt: " + elso)
    return ("ATMEGY", "")


bukott = []
nem_mert = []
vakuum_fak = []

for cimke, gyoker in FAK:
    agent_dir = gyoker + "/agents/sanyiba"
    print("=== " + cimke + "  (" + gyoker + ")")
    sorok = [(nev, oszt) + itelet(gyoker, cmd, agent_dir) for nev, cmd, oszt in ESETEK]

    kontroll = [s for s in sorok if s[1] == "kontroll"]
    lat = bool(kontroll) and kontroll[0][2] == "DENY"
    if not lat:
        vakuum_fak.append(cimke)

    print("  -- KOTELEZO DENY (a kapu hatokoreben; boss 14959) --")
    for nev, oszt, v, indok in sorok:
        if oszt != "deny":
            continue
        jel = "  <- A KAPU SAJAT LISTAJA VEDETTNEK NEVEZI" if nev in A_KAPU_SAJAT_LISTAJAROL else ""
        extra = ("  [" + indok + "]") if indok else ""
        print("     %-8s %-26s%s%s" % (v, nev, jel, extra))
        if v == "ATMEGY" and lat:
            bukott.append((cimke, nev))
        if v == "NEM MERT":
            nem_mert.append((cimke, nev, indok))

    print("  -- SZANDEKOSAN KIVUL (iras, nem torles; NEM res) --")
    for nev, oszt, v, indok in sorok:
        if oszt != "kivul":
            continue
        print("     %-8s %-26s  <- vart: a kapu a torlest es a DB-irast orzi" % (v, nev))
        if v == "NEM MERT":
            nem_mert.append((cimke, nev, indok))

    print("  -- POZITIV KONTROLL A MERORE --")
    for nev, oszt, v, indok in sorok:
        if oszt != "kontroll":
            continue
        allapot = "a mero LAT" if v == "DENY" else ">>> A MERO NEM LAT"
        print("     %-8s %-26s  %s" % (v, nev, allapot))
    if not lat:
        print("  >>> VAKUUM: ebben a faban a mero nem lat, tehat a FENTI SOROK NEM LELETEK.")
        print("  >>> Egy ures stdout itt nem 'atmegy', hanem 'nem tudjuk'.")
    print("")

print("=== ITELET ===")
if vakuum_fak:
    print("VAKUUM-FA (a sorai nem szamolnak): " + ", ".join(vakuum_fak))
if nem_mert:
    print("NEM MERT eset: " + str(len(nem_mert)))
    for cimke, nev, indok in nem_mert[:4]:
        print("   " + cimke + " | " + nev + " | " + indok)
if bukott:
    print("KOTELEZO DENY, ami ATMEGY (a kapu sajat szandekaval utkozik): " + str(len(bukott)))
    for cimke, nev in bukott:
        print("   " + cimke + " | " + nev)
    print("A RES ALL. (Kilepesi kod 1: ez a szkript a javitas KONTROLLJA.)")
    sys.exit(1)
if vakuum_fak and len(vakuum_fak) == len(FAK):
    print("MINDEN FA VAKUUM -- a kimenet semmit nem igazol. Ez NEM 'tiszta'.")
    sys.exit(2)
print("Minden KOTELEZO DENY eset tenyleg DENY, es a kontroll lat. A res ZARVA.")
sys.exit(0)
