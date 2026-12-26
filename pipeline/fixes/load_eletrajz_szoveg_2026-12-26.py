#!/usr/bin/env python3
"""Felnőtt vb- és Eb-mérkőzések a német Wikipédia versenyzői életrajzainak folyó szövegéből.
Peter 2026-12-26 17:15: „nagy körültekintéssel, de menjen”. Mindkét fél a súlycsoport már meglévő listáján szerepel, új versenyző nem jön létre.
A gépi kiolvasás a már ismert mérkőzéseken 98%-ban ugyanazt a győztest adta; az új sorokat egyenként is átolvastuk (168-ból 152 maradt).
Nem megerősített, részleges lista. Csak hozzáfűz. Használat: load_eletrajz_szoveg_2026-12-26.py DB"""
import datetime
import json
import os
import sqlite3
import sys

L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "eletrajz_szoveg_2026-12-26.json")))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
one = lambda q, *a: c.execute(q, a).fetchone()[0]
S = one("SELECT id FROM source WHERE kind='dewiki'")
b = one("SELECT max(id) FROM bout")


def nation(a, d):
    r = (c.execute("SELECT nation FROM placement WHERE athlete_id=? AND division_id=?", (a, d)).fetchone()
         or c.execute("SELECT CASE WHEN athlete_a=? THEN a_nation ELSE b_nation END FROM bout WHERE division_id=? AND ? IN (athlete_a,athlete_b)", (a, d, a)).fetchone())
    return r and r[0] or ""


for d, own, opp, side, an, bn, bios, text in L:
    assert own != opp and persons.get(own, own) == own and persons.get(opp, opp) == opp, (own, opp)
    assert one("SELECT count(*) FROM bout WHERE division_id=? AND ((athlete_a=? AND athlete_b=?) OR (athlete_a=? AND athlete_b=?))", d, own, opp, opp, own) == 0, (d, own, opp)
    b += 1
    c.execute("""INSERT INTO bout(id,division_id,athlete_a,athlete_b,winner,winner_side,victory_type,victory_raw,result_raw,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,'medium')""", (b, d, own, opp, {"a": own, "b": opp}.get(side), side, *((None, None) if side else ("TIE", "Draw")),
        ("" if side else "Tie; ") + "de.wikipedia: " + ", ".join(bios), S, an, bn, nation(own, d), nation(opp, d)))
divs = {r[0] for r in L}
for d in divs:
    o = one("SELECT bouts_status FROM division WHERE id=?", d)
    assert o != "full", d
    if o != "partial":
        c.execute("UPDATE division SET bouts_status='partial' WHERE id=?", (d,))
        c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'division',?,'bouts_status',?,'partial [német Wikipédia, folyó szöveg, 2026-12-26]',?)", (at, d, o, S))
assert one("PRAGMA integrity_check") == "ok"
c.commit()
print(f"mérkőzés {len(L)}, súlycsoport {len(divs)}")
