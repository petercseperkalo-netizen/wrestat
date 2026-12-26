#!/usr/bin/env python3
"""Kétszer szereplő olimpiai mérkőzések (1972–1984) kivétele. Peter jóváhagyta: 2026-12-26 („Igen, javítsd és élesítsd”).
A csoportból a döntő csoportba átvitt eredmény két sorban volt (pl. „round 4” és „final”), és a statisztika kétszer számolta.
A „final” sor törlődik, ha ugyanabban a súlycsoportban ugyanannak a párnak van azonos győztesű, pontszámú, győzelemtípusú és
idejű korábbi fordulós sora. A pont és idő nélküli ismétlődések maradnak, mert ott az azonosság nem igazolt.
Használat: fix_dupla_og_1972_84_2026-12-26.py DB"""
import collections
import datetime
import json
import sqlite3
import sys

EXPECTED = 96
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
pid = lambda a: persons.get(a, a)
pairs = collections.defaultdict(list)
for i, div, a, b, w, rnd, sa, sb, vt, dur in c.execute("""SELECT b.id,b.division_id,b.athlete_a,b.athlete_b,b.winner,b.round,b.score_a,b.score_b,b.victory_type,b.duration
        FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id
        WHERE e.level=1 AND e.year BETWEEN 1972 AND 1984 AND b.athlete_a IS NOT NULL AND b.athlete_b IS NOT NULL"""):
    a, b = pid(a), pid(b)
    score = (sa, sb) if a < b else (sb, sa)
    pairs[div, min(a, b), max(a, b)].append((i, rnd, (pid(w) if w else None, score, vt, dur)))
drop = []
for rows in pairs.values():
    finals = [r for r in rows if r[1] == "final"]
    twins = [r for r in rows if r[1] != "final" and finals and r[2] == finals[0][2]]
    if len(finals) == 1 and twins and (finals[0][2][1] != (None, None) or finals[0][2][3]):
        drop.append((finals[0][0], twins[0][0]))
assert len(drop) == EXPECTED, len(drop)
cur = c.execute("SELECT * FROM bout LIMIT 0")
cols = [x[0] for x in cur.description]
before = c.execute("SELECT count(*) FROM bout").fetchone()[0]
for bout, twin in drop:
    row = dict(zip(cols, c.execute("SELECT * FROM bout WHERE id=?", (bout,)).fetchone()))
    old = json.dumps({k: v for k, v in row.items() if v is not None}, ensure_ascii=False)
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'bout',?,'*',?,?,?)",
              (at, bout, old, f"törölve: a {twin} számú mérkőzés átvitt másolata [Peter jóváhagyta 2026-12-26]", row["source_id"]))
    c.execute("DELETE FROM bout WHERE id=?", (bout,))
assert c.execute("SELECT count(*) FROM bout").fetchone()[0] == before - EXPECTED
assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
c.commit()
print("törölve", len(drop))
