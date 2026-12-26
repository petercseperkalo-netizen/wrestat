#!/usr/bin/env python3
"""Nedbalek Ferenc (88320) három hiányzó veterán vb-helyezése a versenyző saját pontosítása alapján (Peter továbbította, 2026-12-26).
Mindhárom súlycsoportban körmérkőzés volt, ezért az UWW helyezést nem adott; a nálunk lévő hivatalos mérkőzésekből ugyanez a
sorrend jön ki, ezt a script ellenőrzi. Forrás: 22 (uww_arena_derived). Használat: fix_nedbalek_2026-12-26.py DB"""
import collections
import datetime
import sqlite3
import sys

ATHLETE, SOURCE = 88320, 22
ROWS = ((41351, 1, "2016 Seinäjoki, C 130 kg"), (41756, 2, "2018 Perm, C 130 kg"), (42102, 2, "2021 Loutraki, D 130 kg"))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for div, rank, label in ROWS:
    assert not c.execute("SELECT 1 FROM placement WHERE division_id=?", (div,)).fetchone(), label
    bouts = c.execute("SELECT athlete_a,athlete_b,winner FROM bout WHERE division_id=?", (div,)).fetchall()
    wins = collections.Counter({a: 0 for b in bouts for a in b[:2]})
    wins.update(b[2] for b in bouts)
    assert len({frozenset(b[:2]) for b in bouts}) == len(bouts) == len(wins) * (len(wins) - 1) // 2, label  # teljes körmérkőzés
    assert len(set(wins.values())) == len(wins), label  # nincs holtverseny
    assert [a for a, _ in wins.most_common()].index(ATHLETE) + 1 == rank, label
    c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,'HUN',?,1)", (div, ATHLETE, rank, SOURCE))
    c.execute("UPDATE division SET n_ranked=1 WHERE id=?", (div,))
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'placement',?,'rank',NULL,?,?)",
              (at, div, f"{rank} [Nedbalek Ferenc, {label}; a versenyző közlése, Peter 2026-12-26, a mérkőzésekből ellenőrizve]", SOURCE))
assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
c.commit()
print("helyezés", len(ROWS))
