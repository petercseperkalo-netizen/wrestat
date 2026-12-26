#!/usr/bin/env python3
"""Körmérkőzéses veterán vb-súlycsoportok (2014–2026) hiányzó helyezései. Peter jóváhagyta: 2026-12-26 („Igen, betöltés és élesítés”).
Ahol csak körmérkőzés volt, az UWW nem adott helyezést. A sorrend a győzelmek száma a hivatalos mérkőzésekből; csak teljes,
holtverseny nélküli körmérkőzés kerül be. Aki egy mérkőzését sem vívta meg (ki nem állás vagy kizárás), nem kap helyezést.
Forrás: 22 (uww_arena_derived). Próba ismert sorrendeken: 2556 körmérkőzésből 2516-ban nincs ellentmondás.
Használat: load_veteran_kormerkozes_2026-12-26.py DB"""
import collections
import datetime
import sqlite3
import sys

SOURCE, EXPECTED_DIVISIONS, EXPECTED_PLACEMENTS = 22, 153, 562
PARTIAL = {41351, 41756, 42102}  # itt Nedbalek Ferenc helyezése már bent van (fix_nedbalek_2026-12-26.py)
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
pid = lambda a: persons.get(a, a)
bouts = collections.defaultdict(list)
for div, *b in c.execute("""SELECT b.division_id,b.athlete_a,b.athlete_b,b.winner,b.a_nation,b.b_nation,b.victory_type
        FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id
        WHERE e.duplicate_of IS NULL AND d.is_team=0 AND e.age_group='veteran' AND e.level=2
        AND e.style IN ('Greco-Roman','Freestyle','Female wrestling')"""):
    bouts[div].append(b)
divisions = added = 0
for div, rows in sorted(bouts.items()):
    have = {pid(a): r for a, r in c.execute("SELECT athlete_id,rank FROM placement WHERE division_id=?", (div,))}
    if (have and div not in PARTIAL) or not all(a and b and w for a, b, w, *_ in rows):
        continue
    wins, nation, types, pairs = collections.Counter(), {}, collections.defaultdict(set), collections.Counter()
    for a, b, w, na, nb, victory in rows:
        a, b = pid(a), pid(b)
        for x, n in ((a, na), (b, nb)):
            wins[x] += pid(w) == x
            nation[x] = n
            types[x].add(victory)
        pairs[frozenset((a, b))] += 1
    k = len(wins)
    if k < 2 or len(pairs) != k * (k - 1) // 2 or max(pairs.values()) > 1 or len(set(wins.values())) < k:
        continue
    divisions += 1
    new = 0
    for rank, (athlete, n) in enumerate(wins.most_common(), 1):
        if athlete in have:
            assert have[athlete] == rank, div
        elif n or not types[athlete] <= {"VFO", "DSQ"}:
            c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,1)", (div, athlete, rank, nation[athlete], SOURCE))
            new += 1
    added += new
    c.execute("UPDATE division SET n_ranked=(SELECT count(*) FROM placement WHERE division_id=?) WHERE id=?", (div, div))
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'division',?,'placement',?,?,?)",
              (at, div, str(len(have)), f"+{new} helyezés a teljes körmérkőzés győzelmeiből [Peter jóváhagyta 2026-12-26]", SOURCE))
assert (divisions, added) == (EXPECTED_DIVISIONS, EXPECTED_PLACEMENTS), (divisions, added)
assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
c.commit()
print("súlycsoport", divisions, "helyezés", added)
