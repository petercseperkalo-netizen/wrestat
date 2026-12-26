#!/usr/bin/env python3
"""Felnőtt vb- és Eb-mérkőzések a német Wikipédia versenyzői életrajzaiból, amelyek 12-25-én kimaradtak, mert az ellenfelet nem lehetett azonosítani.
Peter 2026-12-26 17:15 és 18:22: jöjjenek, duplázás nélkül, az azonosító logikával; az egynevű ellenfelek is (előtte keresés az adatbázisban).
Meglévő versenyzőhöz csak azonos vagy valószínű egyezés köt; aki nincs meg, új rekordot kap; ahol több jelölt van, a mérkőzés kimarad.
Nem megerősített, részleges lista. Csak hozzáfűz. Használat: load_wiki_merkozesek_2026-12-26.py DB"""
import datetime
import json
import os
import sqlite3
import sys

L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wiki_merkozesek_2026-12-26.json")))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
one = lambda q, *a: c.execute(q, a).fetchone()[0]
S = one("SELECT id FROM source WHERE kind='dewiki'")
new, nat = {}, {}
for i, z in enumerate(L["new"], one("SELECT max(id)+1 FROM athlete")):
    new[z["id"]] = i
    nat[i] = z["nat"]
    given, _, family = z["name"].rpartition(" ")
    c.execute("INSERT INTO athlete(id,display_name,name_key,family_name,given_name,is_team,canonical_name,name_source) VALUES(?,?,?,?,?,0,?,'dewiki')", (i, z["name"], z["name"].lower(), family, given or None, z["name"]))
    if z["nat"]:
        c.execute("INSERT INTO athlete_nation VALUES(?,?,?,?)", (i, z["nat"], f"{z['years'][0]}-01-01", f"{z['years'][1]}-12-31"))
nation = lambda a, d: nat.get(a) or (c.execute("SELECT nation FROM placement WHERE athlete_id=? AND division_id=?", (a, d)).fetchone() or c.execute(
    "SELECT nation FROM athlete_nation n WHERE athlete_id=? AND nation<>'' ORDER BY abs(substr(date_from,1,4)-(SELECT e.year FROM division d JOIN event e ON e.id=d.event_id WHERE d.id=?)) LIMIT 1", (a, d)).fetchone() or ("",))[0]
b = one("SELECT max(id) FROM bout")
divs = set()
for d, own, opp, side, an, bn, bios, why in L["bouts"]:
    opp = new.get(opp, opp)
    assert own != opp and persons.get(own, own) == own and persons.get(opp, opp) == opp, (own, opp)
    assert one("SELECT count(*) FROM bout WHERE division_id=? AND ((athlete_a=? AND athlete_b=?) OR (athlete_a=? AND athlete_b=?))", d, own, opp, opp, own) == 0
    b += 1
    c.execute("""INSERT INTO bout(id,division_id,athlete_a,athlete_b,winner,winner_side,victory_type,victory_raw,result_raw,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,'medium')""", (b, d, own, opp, {"a": own, "b": opp}.get(side), side, *((None, None) if side else ("TIE", "Draw")),
        ("" if side else "Tie; ") + "de.wikipedia: " + ", ".join(bios), S, an, bn, nation(own, d), nation(opp, d)))
    divs.add(d)
for d in divs:
    o = one("SELECT bouts_status FROM division WHERE id=?", d)
    assert o != "full", d
    if o != "partial":
        c.execute("UPDATE division SET bouts_status='partial' WHERE id=?", (d,))
        c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'division',?,'bouts_status',?,'partial [német Wikipédia, 2026-12-26]',?)", (at, d, o, S))
assert one("PRAGMA integrity_check") == "ok"
c.commit()
print(f"mérkőzés {len(L['bouts'])}, új versenyző {len(new)}, súlycsoport {len(divs)}")
