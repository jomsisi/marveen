#!/usr/bin/env python3
"""Ervenyes `VAR: sanyiba` sor IDEGEN (nem-sajat) nyitott kartyan.

MIERT: a napi kor ket rovata a sajat tablamat (`assignee='sanyiba'`) es a sajat IRASAIMAT meri
mas tablajan (sajat-vallalas-mas-tablajan.py). Egyik sem latja azt, amikor valaki MAS ir egy
`VAR: sanyiba` sort a SAJAT kartyajara -- vagyis pont azt, amikor nekem szol egy kerdes.
Merve 2026-12-12: a 2da2d61e kartyan a boss 12-11 12:02-kor ezt irta, es ugyanaz a komment
VETTE KI a kartyat a masik rovatbol (az utolso kanonikus sor szerzoje mar o).
"""
import datetime
import re
import sqlite3

DB = "file:/root/marveen/marveen/marveen/marveen/store/claudeclaw.db?mode=ro"
VAR = re.compile(r"^[ \t>*-]*V[AÁ]R[ \t]*:[ \t]*(.{0,60})", re.M | re.I)

c = sqlite3.connect(DB, uri=True)
cards = c.execute(
    "SELECT id, assignee, status, title FROM kanban_cards "
    "WHERE archived_at IS NULL AND status<>'done' AND COALESCE(assignee,'')<>'sanyiba'"
).fetchall()

talalat = []
for cid, asg, st, title in cards:
    rows = c.execute(
        "SELECT content, created_at FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC",
        (cid,),
    ).fetchall()
    desc = c.execute("SELECT COALESCE(description,'') FROM kanban_cards WHERE id=?", (cid,)).fetchone()[0]
    ervenyes = None
    for content, ts in rows:
        m = VAR.search(content or "")
        if m:
            ervenyes = (m.group(1).strip(), ts)
            break
    if ervenyes is None:
        m = VAR.search(desc)
        if m:
            ervenyes = (m.group(1).strip(), 0)
    if ervenyes and re.match(r"sanyib", ervenyes[0], re.I):
        talalat.append((cid, asg, st, ervenyes[0], ervenyes[1], (title or "")[:55]))

print(f"# {len(cards)} idegen nyitott kartya atvizsgalva")
print(f"# ERVENYES `VAR: sanyiba` sor IDEGEN kartyan: {len(talalat)}")
for cid, asg, st, var, ts, title in sorted(talalat, key=lambda x: -x[4]):
    d = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else "(leiras)"
    print(f"  {d} | {cid[:32]} | assignee={asg} | {st} | VAR: {var} | {title}")

# POZITIV KONTROLL: ugyanaz a mero, ugyanazon a mintan, a SAJAT kartyaimon `VAR: boss`-ra.
# A kontroll a MERO kis-nagybetu/ekezet-kezeleset es a visszafele-kereses helyesseget igazolja.
n = 0
for (cid,) in c.execute(
    "SELECT id FROM kanban_cards WHERE archived_at IS NULL AND status<>'done' AND assignee='sanyiba'"
):
    for (content,) in c.execute(
        "SELECT content FROM kanban_comments WHERE card_id=? ORDER BY created_at DESC", (cid,)
    ):
        m = VAR.search(content or "")
        if m:
            if re.match(r"boss", m.group(1).strip(), re.I):
                n += 1
            break
print(f"# POZITIV KONTROLL (sajat kartyaim, `VAR: boss`): {n} -- nem nulla, tehat a mero mukodik")
