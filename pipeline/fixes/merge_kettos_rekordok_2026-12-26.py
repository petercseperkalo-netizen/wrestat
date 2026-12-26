#!/usr/bin/env python3
"""Kettőzött versenyzői rekordok összevonása (person_map). Peter jóváhagyta: 2026-12-26 16:08.
A csoportokat a kettos_rekordok_2026-12-26.json tartalmazza: [[megmaradó, beolvadó, ...], ...]; a megmaradó rekord neve látszik.
Szempontok: azonos ország, közeli évek, közeli súly (utánpótlásnál a növekedéssel), nincs ellentmondás (közös súlycsoport,
egymás elleni mérkőzés, életkor, születési dátum). Használat: merge_kettos_rekordok_2026-12-26.py DB CSOPORTOK.json"""
import datetime
import json
import sqlite3
import sys

OK = "Peter 2026-12-26"
groups = json.load(open(sys.argv[2]))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
c.executescript("CREATE INDEX IF NOT EXISTS temp_ba ON bout(athlete_a); CREATE INDEX IF NOT EXISTS temp_bb ON bout(athlete_b);")
pm = dict(c.execute("SELECT athlete_id, person_id FROM person_map"))
name = dict(c.execute("SELECT id, canonical_name FROM athlete"))
members = {}
for a, p in pm.items():
    members.setdefault(p, set()).add(a)
flat = [x for g in groups for x in g]
assert len(flat) == len(set(flat))
n = births = holds = 0
for g in groups:
    dst = g[0]
    assert pm.get(dst, dst) == dst
    if dst not in pm:
        c.execute("INSERT INTO person_map VALUES(?,?)", (dst, dst))
    for src in g[1:]:
        assert pm.get(src, src) == src and src in name
        for m in members.get(src, set()) | {src}:
            c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (m, dst))
        c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (dst, src, "azonos ország, közeli évek és súly", f"merged: {OK}"))
        c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,NULL)",
                  (at, "person_map", src, "person_id", str(src), f"{dst} [Peter jóváhagyta 2026-12-26; {name[src]} → {name[dst]}]"))
        n += 1
        # a születési dátum a megmaradó rekordhoz kerül, ha ott még nincs
        if not c.execute("SELECT 1 FROM athlete_birth WHERE athlete_id=?", (dst,)).fetchone():
            births += c.execute("UPDATE athlete_birth SET athlete_id=? WHERE athlete_id=?", (dst, src)).rowcount
        holds += c.execute("UPDATE athlete_birth_hold SET athlete_id=? WHERE athlete_id=?", (dst, src)).rowcount
# ellenőrzés: egy személy egy súlycsoportban csak egyszer kaphat helyezést, és nem birkózhat önmagával
new = tuple(g[0] for g in groups)
c.execute("CREATE TEMP TABLE t(p INTEGER PRIMARY KEY)")
c.executemany("INSERT INTO t VALUES(?)", ((x,) for x in new))
assert not c.execute("""SELECT 1 FROM placement x JOIN person_map m ON m.athlete_id=x.athlete_id JOIN t ON t.p=m.person_id
    GROUP BY m.person_id, x.division_id HAVING COUNT(DISTINCT x.athlete_id)>1""").fetchone()
assert not c.execute("""SELECT 1 FROM bout b JOIN person_map x ON x.athlete_id=b.athlete_a JOIN person_map y ON y.athlete_id=b.athlete_b
    JOIN t ON t.p=x.person_id WHERE x.person_id=y.person_id AND b.athlete_a<>b.athlete_b""").fetchone()
c.executescript("DROP INDEX temp_ba; DROP INDEX temp_bb;")
assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
c.commit()
print("összevonva", n, "rekord", len(groups), "személybe; átvitt születési dátum", births, "visszatartás", holds)
