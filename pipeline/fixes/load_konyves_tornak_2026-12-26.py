#!/usr/bin/env python3
"""20 korábban visszatartott versenykönyv (Flatz Open 2014–2020, Austrian Juniors Open 2015–2019, Brandenburg Cup 2015–2019,
Adriatic Trophy és Croatia Open 2019, Klippan Lady Open 2015) egyéni birkózóversenyei: versenyek, helyezések, mérkőzések.
Peter 2026-12-26 17:15: menjenek be, az azonosító logikával ellenőrizve. Csak hozzáfűz; a súlycsoport meglévő helyezéseihez nem nyúl.
A terv (konyves_tornak_2026-12-26.json) végleges azonosítókat tartalmaz, ezért csak arra az adatbázisra fut, amelyhez készült.
Előállítás: projektmappa analysis/konyves_tornak_2026-12/ (uni.json = kiolvasott könyvek, gen.py), olvasók: scripts/fb_other/. Használat: load_konyves_tornak_2026-12-26.py DB"""
import datetime
import json
import os
import sqlite3
import sys

P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "konyves_tornak_2026-12-26.json")))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
one = lambda q, *a: c.execute(q, a).fetchone()[0]
for tbl, rows in (("source", P["src"]), ("event", P["events"]), ("division", P["divisions"]), ("athlete", P["athletes"]), ("placement", P["placements"]), ("bout", P["bouts"])):
    assert not rows or one(f"SELECT max(id) FROM {tbl}") + 1 == rows[0][0], f"{tbl}: az adatbázis nem az, amelyhez a terv készült"


def put(tbl, cols, rows):
    c.executemany(f"INSERT INTO {tbl}({cols}) VALUES({','.join('?' * len(cols.split(',')))})", rows)


put("source", "id,kind,url,confirmed", [(i, k, "https://cdn.uww.org", 1) for i, k in P["src"]])
put("event", "id,uww_wkid,name,level,date,year,city,country,style,age_raw,age_group,style_group", P["events"])
put("division", "id,event_id,weight_label,weight_kg,n_ranked,n_entries,is_team,bouts_status", P["divisions"])
put("athlete", "id,display_name,name_key,family_name,given_name,canonical_name,is_team,name_source", [(*r[:6], 0, "uww_book") for r in P["athletes"]])
c.executemany("INSERT INTO athlete_nation VALUES(?,?,?,?)", [(r[0], r[6], f"{r[7]}-01-01", f"{r[7]}-12-31") for r in P["athletes"] if r[6]])
c.executemany("INSERT INTO placement VALUES(?,?,?,?,?,?,?)", P["placements"])
put("bout", "id,division_id,round,athlete_a,athlete_b,winner,score_a,score_b,cp_a,cp_b,victory_type,duration,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence,duration_s,winner_side,victory_raw", P["bouts"])
new = {r[0] for r in P["divisions"]}
S = P["bouts"][0][12]
for d in {r[1] for r in P["placements"]} - new:
    c.execute("UPDATE division SET n_ranked=(SELECT count(*) FROM placement WHERE division_id=? AND rank IS NOT NULL) WHERE id=?", (d, d))
for d, s in P["status"]:
    o = one("SELECT bouts_status FROM division WHERE id=?", d)
    if o != s:
        c.execute("UPDATE division SET bouts_status=? WHERE id=?", (s, d))
        c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'division',?,'bouts_status',?,?,?)", (at, d, o, f"{s} [versenykönyv, 2026-12-26]", S))
assert one("SELECT count(*) FROM bout WHERE athlete_a=athlete_b AND id>=?", P["bouts"][0][0]) == 0
assert one("PRAGMA integrity_check") == "ok" and not c.execute("PRAGMA foreign_key_check").fetchone()
c.commit()
print(f"verseny {len(P['events'])}, súlycsoport {len(P['divisions'])} új + {len(P['status'])} meglévő, versenyző {len(P['athletes'])}, helyezés {len(P['placements'])}, mérkőzés {len(P['bouts'])}")
