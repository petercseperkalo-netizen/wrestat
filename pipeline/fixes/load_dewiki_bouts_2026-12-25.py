#!/usr/bin/env python3
"""Felnőtt olimpiai, vb- és Eb-mérkőzések a német Wikipédia versenyző-életrajzaiból, olyan súlycsoportokba, ahol eddig nem volt mérkőzés.
Peter 2026-12-25: „ok, biztos és valószínű” (reports/felnott_merkozesek_nevegyeztetes_2026-12-25.xlsx első két lapja); a másik két csoport kimarad.
Nem megerősített; pont és forduló a forrásban nincs. A mérkőzéslista nem teljes, ezért division.bouts_status = 'partial'.
Csak hozzáfűz. Használat: load_dewiki_bouts_2026-12-25.py DB dewiki_bouts_2026-12-25.json"""
import sqlite3, sys, json, datetime
db, src = sys.argv[1:3]
c = sqlite3.connect(db); R = json.load(open(src))["rows"]
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
one = lambda q, *a: c.execute(q, a).fetchone()
assert not one("SELECT 1 FROM source WHERE kind='dewiki'"), "már betöltve"
old = one("SELECT count(*), max(id) FROM bout")
S = one("SELECT max(id)+1 FROM source")[0]
c.execute("INSERT INTO source(id,kind,url,fetched,confirmed) VALUES(?,'dewiki','https://de.wikipedia.org','2026-12-24',0)", (S,))
divs = {}
for r in R: divs[r[1]] = divs.get(r[1], 0) + 1
for d in divs:
    assert not one("SELECT 1 FROM bout WHERE division_id=?", d), d
    assert one("SELECT e.age_group,d.is_team,e.duplicate_of FROM division d JOIN event e ON e.id=d.event_id WHERE d.id=?", d) == ("senior", 0, None), d
i = old[1]
for lvl, d, a, an, ac, b, bn, bc, side, bio in sorted(R, key=lambda r: (r[1], r[2], r[5])):
    for p in (a, b): assert one("SELECT 1 FROM athlete WHERE id=?", p) and one("SELECT person_id FROM person_map WHERE athlete_id=?", p) in (None, (p,)), p
    assert a != b
    i += 1
    c.execute("""INSERT INTO bout(id,division_id,athlete_a,athlete_b,winner,winner_side,victory_type,victory_raw,result_raw,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,?)""", (i, d, a, b, {"a": a, "b": b}.get(side), side, *((None, None) if side else ("TIE", "Draw")),
        ("" if side else "Tie; ") + "de.wikipedia: " + ", ".join(bio), S, an, bn, ac, bc, "high" if lvl == 1 else "medium"))
for d, n in divs.items():
    o = one("SELECT bouts_status FROM division WHERE id=?", d)[0]
    c.execute("UPDATE division SET bouts_status='partial' WHERE id=?", (d,))
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'division',?,'bouts_status',?,?,?)", (at, d, o, f"partial [{n} mérkőzés a német Wikipédiából; Peter jóváhagyta 2026-12-25]", S))
assert one("SELECT count(*) FROM bout")[0] == old[0] + len(R)
assert one("PRAGMA integrity_check")[0] == "ok"
c.commit()
print("mérkőzés", len(R), "súlycsoport", len(divs), "forrás", S, "összesen", old[0] + len(R))
