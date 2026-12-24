#!/usr/bin/env python3
"""Georg Gerstäcker (111465 → 703) és Adolf Kurz (111470 → 235) kettévált rekordjának összevonása. Peter jóváhagyta: 2026-12-24.
Alap: mindkét rekordban ugyanaz az Eb-helyezés szerepel (1921, Gerstäckernél 1924 is), és 1912-ben az olimpián azonos súlycsoportban indultak.
Az 1912-es olimpiai mérkőzéseik a Wikipediából létrejött rekordhoz tartoztak. Használat: fix_gerstaecker_kurz_2026-12-24.py DB"""
import sqlite3, sys, datetime
c = sqlite3.connect(sys.argv[1]); at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for S, D, name, why in ((111465, 703, "Georg Gerstäcker", "azonos 1921-es és 1924-es Eb-helyezés, 1912 OG 60 kg"), (111470, 235, "Adolf Kurz", "azonos 1921-es Eb-helyezés, 1912 OG 75 kg")):
    assert c.execute("SELECT canonical_name FROM athlete WHERE id=?", (S,)).fetchone() == (name,)
    assert not c.execute("SELECT 1 FROM person_map WHERE athlete_id=?", (S,)).fetchone()
    assert c.execute("SELECT person_id FROM person_map WHERE athlete_id=?", (D,)).fetchone() == (D,)
    assert not c.execute("SELECT 1 FROM bout WHERE ? IN (athlete_a,athlete_b) AND ? IN (athlete_a,athlete_b)", (S, D)).fetchone()
    c.execute("INSERT INTO person_map VALUES(?,?)", (S, D)); c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (D, S, why, "merged: Peter 2026-12-24"))
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,NULL)", (at, "person_map", S, "person_id", str(S), f"{D} [Peter jóváhagyta 2026-12-24; {name}, {why}]"))
c.commit(); print("kész", c.execute("PRAGMA integrity_check").fetchone())
