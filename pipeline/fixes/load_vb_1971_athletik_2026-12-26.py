#!/usr/bin/env python3
"""Az 1971-es szófiai vb teljes mérkőzéslistája az Athletik című német szaklap 1971/10. számából (archive.org, scan_20260819).
Peter 2026-12-26 17:15 és 18:22: a talált régi vb-mérkőzések jöjjenek, duplázás nélkül, az azonosító logikával.
Új mérkőzés csak ott, ahol a pár az adott súlycsoportban még nem volt meg; a meglévők megkapják a fordulót és a hibapontot.
A lap csak családnevet ír: azonosítás a súlycsoport listája, a mérkőzések (ellenfél és győztes) és az egyetlen, azonos országból, közeli évből
és súlyból való névrokon alapján; aki így nem azonosítható, külön rekordot kap a lapban álló névvel (indoklás: json „why”).
Használat: load_vb_1971_athletik_2026-12-26.py DB"""
import datetime
import json
import os
import sqlite3
import sys

L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vb_1971_athletik_2026-12-26.json")))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
name = dict(c.execute("SELECT id,canonical_name FROM athlete"))
one = lambda q, *a: c.execute(q, a).fetchone()[0]
assert not c.execute("SELECT 1 FROM source WHERE kind='athletik'").fetchone(), "már betöltve"
S = one("SELECT max(id)+1 FROM source")
c.execute("INSERT INTO source(id,kind,url,fetched,confirmed) VALUES(?,'athletik','https://archive.org/details/scan_20260819','2026-12-26',0)", (S,))


def log(tbl, row, field, old, new):
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,?)", (at, tbl, row, field, str(old), new, S))


# 1. két rekordon szereplő versenyzők (azonos név és ország, közeli év és súly)
for dst, src in L["merge"]:
    assert persons.get(dst, dst) == dst and persons.get(src, src) == src
    ids = [a for a, p in persons.items() if p == src] or [src]
    c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (dst, dst))
    persons[dst] = dst
    for a in ids:
        persons[a] = dst
        c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (a, dst))
    c.execute("DELETE FROM identity_review WHERE athlete_a IN (?,?) AND athlete_b IN (?,?)", (dst, src, dst, src))
    c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (dst, src, "azonos név és ország, közeli év és súly", "merged: Peter 2026-12-26 szabálya"))
    if not c.execute("SELECT 1 FROM athlete_birth WHERE athlete_id=?", (dst,)).fetchone():
        c.execute("UPDATE athlete_birth SET athlete_id=? WHERE athlete_id=?", (dst, src))
    log("person_map", src, "person_id", src, f"{dst} [{name[src]} = {name[dst]}]")
# 2. az 1970-es és 1971-es vb 52 kg-ja Aminula Nasrulajevé (a lap és a német Wikipédia szerint), nem a 68 kg-os Naszruláé
for (d,) in c.execute("""SELECT d.id FROM division d JOIN event e ON e.id=d.event_id JOIN placement p ON p.division_id=d.id
        WHERE p.athlete_id=4264 AND e.level=2 AND e.year IN (1970,1971) AND d.weight_kg=52""").fetchall():
    assert not c.execute("SELECT 1 FROM placement WHERE division_id=? AND athlete_id=3860", (d,)).fetchone()
    c.execute("UPDATE placement SET athlete_id=3860 WHERE division_id=? AND athlete_id=4264", (d,))
    for col in ("athlete_a", "athlete_b", "winner"):
        c.execute(f"UPDATE bout SET {col}=3860 WHERE division_id=? AND {col}=4264", (d,))
    log("placement", d, "athlete_id", 4264, "3860 [52 kg: Aminula Nasrulaev]")
# 3. új versenyzők
new = {}
for i, z in enumerate(L["new"], one("SELECT max(id)+1 FROM athlete")):
    new[z["id"]] = i
    c.execute("INSERT INTO athlete(id,display_name,name_key,family_name,is_team,canonical_name,name_source) VALUES(?,?,?,?,0,?,'athletik')", (i, z["name"], z["name"].lower(), z["name"], z["name"]))
    c.execute("INSERT INTO athlete_nation VALUES(?,?,?,?)", (i, z["nat"], "1971-08-27", "1971-09-05"))
# 4. mérkőzések
b = one("SELECT max(id) FROM bout")
for d, r, pa, pb, w, x, y, an, bn, ac, bc in L["bouts"]:
    b += 1
    pa, pb = new.get(pa, pa), new.get(pb, pb)
    assert pa != pb and persons.get(pa, pa) == pa and persons.get(pb, pb) == pb
    vt = None if w else "2DSQ" if x == y == 4 else "TIE"
    c.execute("""INSERT INTO bout(id,division_id,round,athlete_a,athlete_b,winner,winner_side,victory_type,victory_raw,a_bad,b_bad,result_raw,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,'medium')""", (b, d, f"round {r}", pa, pb, {"a": pa, "b": pb}.get(w), w, vt, None if vt is None else {"TIE": "Draw", "2DSQ": "D2"}[vt], x, y, f"Athletik 1971/10: {x:g}:{y:g}", S, an, bn, ac, bc))
for i, r, x, y in L["enrich"]:
    assert c.execute("UPDATE bout SET round=?,a_bad=?,b_bad=?,source_id=?,result_raw=result_raw||'; Athletik 1971/10' WHERE id=? AND round IS NULL AND a_bad IS NULL", (r, x, y, S, i)).rowcount == 1
    log("bout", i, "round, hibapont", None, f"{r}, {x:g}:{y:g}")
divs = {r[0] for r in L["bouts"]}
for d in divs:
    log("division", d, "bouts_status", one("SELECT bouts_status FROM division WHERE id=?", d), "full")
    c.execute("UPDATE division SET bouts_status='full' WHERE id=?", (d,))
assert one("PRAGMA integrity_check") == "ok"
c.commit()
print(f"új mérkőzés {len(L['bouts'])}, kiegészített {len(L['enrich'])}, új versenyző {len(new)}, összevonás {len(L['merge'])}, súlycsoport {len(divs)}")
