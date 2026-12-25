#!/usr/bin/env python3
"""Öt kettévált olimpikon-rekord összevonása (person_map). Peter jóváhagyta: 2026-12-25 („Mérkőzések és összevonás is”).
A Wikipediából létrejött rekordhoz tartoztak az olimpiai mérkőzések, a helyezések az UWW-rekordhoz. Alap: azonos név és ország,
a helyezéssel megegyező olimpiai súlycsoport, valamint a Wikipédia-életrajz. Használat: merge_olimpikonok_2026-12-25.py DB"""
import datetime
import sqlite3
import sys

OK = "Peter 2026-12-25"
ROWS = ((112426, 5148, "Ștefan Rusu", "OG 1976, 1980, 1984 GR"), (112323, 3713, "Gheorghe Berceanu", "OG 1972, 1976 GR 48 kg"),
        (112502, 5809, "Ion Draica", "OG 1980, 1984 GR"), (112352, 3594, "Vítězslav Mácha", "OG 1968–1980 GR"),
        (112369, 4905, "Constantin Alexandru", "OG 1980 GR, 1976 FS 48 kg"))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for src, dst, name, why in ROWS:
    assert c.execute("SELECT canonical_name FROM athlete WHERE id=?", (src,)).fetchone() == (name,)
    assert not c.execute("SELECT 1 FROM person_map WHERE athlete_id=?", (src,)).fetchone()
    assert c.execute("SELECT person_id FROM person_map WHERE athlete_id=?", (dst,)).fetchone() == (dst,)
    assert not c.execute("SELECT 1 FROM placement WHERE athlete_id=?", (src,)).fetchone()
    assert not c.execute("SELECT 1 FROM bout WHERE ? IN (athlete_a,athlete_b) AND ? IN (athlete_a,athlete_b)", (src, dst)).fetchone()
    # a két rekordnak nincs közös súlycsoportban mérkőzése, így duplikátum sem keletkezhet
    assert not c.execute("""SELECT 1 FROM bout x JOIN bout y ON x.division_id=y.division_id
        WHERE ? IN (x.athlete_a,x.athlete_b) AND ? IN (y.athlete_a,y.athlete_b)""", (src, dst)).fetchone()
    c.execute("INSERT INTO person_map VALUES(?,?)", (src, dst))
    c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (dst, src, why, f"merged: {OK}"))
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,NULL)",
              (at, "person_map", src, "person_id", str(src), f"{dst} [Peter jóváhagyta 2026-12-25; {name}, {why}]"))
assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
c.commit()
print("összevonva", len(ROWS))
