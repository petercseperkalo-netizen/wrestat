#!/usr/bin/env python3
"""A „Lvente Levai” (104205) rekord összevonása Lévai Leventével (62336). Peter jóváhagyta: 2026-12-24.
Alap: azonos ország (HUN), 2022-ben mindkettő U17, 65 kg kötöttfogás; a keresztnév egy betű elírás. Használat: fix_levai_2026-12-24.py DB"""
import sqlite3, sys, datetime
c = sqlite3.connect(sys.argv[1]); at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); D, S = 62336, 104205
assert c.execute("SELECT canonical_name FROM athlete WHERE id=?", (S,)).fetchone() == ("Lvente Levai",)
assert not c.execute("SELECT 1 FROM person_map WHERE athlete_id=?", (S,)).fetchone()
assert not c.execute("SELECT 1 FROM bout WHERE (athlete_a=? AND athlete_b=?) OR (athlete_a=? AND athlete_b=?)", (D, S, S, D)).fetchone()
c.execute("INSERT INTO person_map VALUES(?,?)", (S, D))
c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (D, S, "elírt keresztnév, 2022-ben mindkettő U17 65 kg kötöttfogás, HUN", "merged: Peter 2026-12-24"))
c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,NULL)", (at, "person_map", S, "person_id", str(S), f"{D} [Peter jóváhagyta 2026-12-24; Lévai Levente kettévált rekordja, 2022 U17 65 kg]"))
c.commit(); print("kész", c.execute("SELECT * FROM person_map WHERE person_id=?", (D,)).fetchall(), c.execute("PRAGMA integrity_check").fetchone())
