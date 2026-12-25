#!/usr/bin/env python3
"""Mérkőzések betöltése Wikipédia-életrajzokból (több nyelv), forrás: 'wikibio', nem megerősített, részleges mérkőzéslista.
Csak hozzáfűz; ha a súlycsoportban a pár mérkőzése már megvan, a sort kihagyja. A sorok saját forráslinkje a result_raw mezőbe kerül.
Karelin (karelin_bouts_2026-12-25.json): Peter 2026-12-25 10:42: „Kareliné mehet”.
Nemzetközi top 50 (top50_bouts_2026-12-25.json, 172 mérkőzés): Peter 2026-12-25: „Mérkőzések és összevonás is”.
Használat: load_wikibio_bouts.py DB SOROK.json "jóváhagyás szövege" """
import sqlite3, sys, json, datetime
db, src, ok = sys.argv[1:4]
c = sqlite3.connect(db); R = json.load(open(src))["rows"]
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
one = lambda q, *a: c.execute(q, a).fetchone()
pid = lambda a: (one("SELECT person_id FROM person_map WHERE athlete_id=?", a) or (a,))[0]
S = one("SELECT id FROM source WHERE kind='wikibio'")
if S: S = S[0]
else:
    S = one("SELECT max(id)+1 FROM source")[0]
    c.execute("INSERT INTO source(id,kind,url,fetched,confirmed) VALUES(?,'wikibio','https://www.wikipedia.org',?,0)", (S, at[:10]))
old, i = one("SELECT count(*), max(id) FROM bout"); base = i; new = skip = 0; divs = {}
for r in R:
    d, a, b = r["div"], r["a"], r["b"]
    assert a != b and pid(a) == a and pid(b) == b and one("SELECT 1 FROM athlete WHERE id=?", a) and one("SELECT 1 FROM athlete WHERE id=?", b), r
    assert one("SELECT e.duplicate_of,d.is_team FROM division d JOIN event e ON e.id=d.event_id WHERE d.id=?", d) == (None, 0), r
    have = {frozenset((pid(x), pid(y))) for x, y in c.execute("SELECT athlete_a,athlete_b FROM bout WHERE division_id=? AND athlete_a IS NOT NULL AND athlete_b IS NOT NULL AND id<=?", (d, base))}
    if frozenset((a, b)) in have: skip += 1; print("már megvan:", d, r["a_name"], r["b_name"]); continue
    i += 1; new += 1; divs[d] = divs.get(d, 0) + 1
    w = r["winner"]; draw = w == "draw"; dur = r.get("duration"); sec = dur and int(dur.split(":")[0]) * 60 + int(dur.split(":")[1])
    c.execute("""INSERT INTO bout(id,division_id,round,athlete_a,athlete_b,winner,winner_side,score_a,score_b,victory_type,victory_raw,duration,duration_s,result_raw,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,?)""", (i, d, r["round"], a, b, None if draw else {"a": a, "b": b}[w], None if draw else w, *r["score"], "TIE" if draw else r["type"],
        "Draw" if draw else r["raw"], dur, sec, ("Tie; " if draw else "") + " ".join(r["sources"]), S, r["a_name"], r["b_name"], r["a_nation"], r["b_nation"], r.get("confidence", "high")))
for d, n in divs.items():
    o = one("SELECT bouts_status FROM division WHERE id=?", d)[0]
    if o != "full": c.execute("UPDATE division SET bouts_status='partial' WHERE id=?", (d,))
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'division',?,'bouts_status',?,?,?)", (at, d, o, f"{'full' if o == 'full' else 'partial'} [+{n} mérkőzés Wikipédia-életrajzokból; {ok}]", S))
assert one("SELECT count(*) FROM bout")[0] == old + new and one("PRAGMA integrity_check")[0] == "ok"
c.commit(); print("új mérkőzés", new, "kihagyva", skip, "súlycsoport", len(divs), "forrás", S)
