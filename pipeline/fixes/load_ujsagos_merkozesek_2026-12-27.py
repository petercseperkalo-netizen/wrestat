#!/usr/bin/env python3
"""Felnőtt vb- és Eb-mérkőzések korabeli újságokból (Délmagyarország, Szovjetszkij Szport, UPI), 1982–1996.
Peter 2026-12-27: „Igen, a két javítással együtt”. A lista az átnézésre adott táblázat „Új” lapja.
(1) 264 új mérkőzés; új versenyző nem jön létre. (2) 1983 vb szf. 82 kg: Lohyna győzte le Dzgojevet (Szovjetszkij Szport).
(3) Gáspár András rekordján két ember volt: az 1993-as 47 kg-os U16-os eredmény saját rekordot kap.
Használat: load_ujsagos_merkozesek_2026-12-27.py DB"""
import datetime
import json
import os
import sqlite3
import sys

L = json.load(open(os.path.splitext(os.path.abspath(__file__))[0].replace("load_", "") + ".json"))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
one = lambda q, *a: c.execute(q, a).fetchone()[0]
NAT = {"TCH": "CSR", "ROU": "ROM", "FRG": "GER"}
S = {}
for kind, url in (("delmagyarorszag", "https://dmarchiv.bibl.u-szeged.hu"), ("sovetskij_sport", "https://viewer.rsl.ru"), ("upi", "https://www.upi.com/Archives/")):
    assert one("SELECT count(*) FROM source WHERE kind=?", kind) == 0, "már betöltve"
    S[kind] = c.execute("INSERT INTO source(kind,url,fetched,confirmed) VALUES(?,?,?,0)", (kind, url, at)).lastrowid


def log(tbl, row, field, old, new, src=None):
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,?)", (at, tbl, row, field, old, new, src))


def nation(a, d, code):
    r = c.execute("SELECT nation FROM placement WHERE athlete_id=? AND division_id=?", (a, d)).fetchone()
    return r and r[0] or NAT.get(code, code)


b = one("SELECT max(id) FROM bout")
divs = {}
for r in L:
    d, x, y = r["d"], r["a"], r["b"]
    assert x != y and persons.get(x, x) == x and persons.get(y, y) == y, r
    assert one("SELECT count(*) FROM bout b LEFT JOIN person_map p ON p.athlete_id=b.athlete_a LEFT JOIN person_map q ON q.athlete_id=b.athlete_b WHERE division_id=? AND (coalesce(p.person_id,athlete_a),coalesce(q.person_id,athlete_b)) IN (VALUES(?,?),(?,?))", d, x, y, y, x) == 0, r
    b += 1
    du = r["du"]
    names = [one("SELECT canonical_name FROM athlete WHERE id=?", i) for i in (x, y)]
    c.execute("""INSERT INTO bout(id,division_id,round,athlete_a,athlete_b,winner,winner_side,score_a,score_b,victory_type,duration,duration_s,result_raw,source_id,confirmed,a_name,b_name,a_nation,b_nation,match_confidence)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,?)""", (b, d, r["rd"], x, y, x if r["w"] else None, r["w"], r["sa"], r["sb"], r["vt"],
        du and f"{du[0]:02d}'{du[1]:02d}", du and du[0] * 60 + du[1], r["raw"], S[r["src"]], *names, nation(x, d, r["an"]), nation(y, d, r["bn"]), r["conf"]))
    divs[d] = S[r["src"]]
for d, s in divs.items():
    o = one("SELECT bouts_status FROM division WHERE id=?", d)
    assert o != "full", d
    if o != "partial":
        c.execute("UPDATE division SET bouts_status='partial' WHERE id=?", (d,))
        log("division", d, "bouts_status", o, "partial [korabeli újságok, 2026-12-27]", s)

# 1983 vb szf. 82 kg: Dzgojev – Lohyna
i, x, y, side = c.execute("SELECT id,athlete_a,athlete_b,winner_side FROM bout WHERE id=280609").fetchone()
assert (x, y, side) == (8492, 9059, "a")
c.execute("UPDATE bout SET winner=?,winner_side='b',source_id=?,result_raw='Szovjetszkij Szport 1983-09-30: Lohyna – Dzgojev' WHERE id=?", (y, S["sovetskij_sport"], i))
log("bout", i, "winner", str(x), f"{y} [Szovjetszkij Szport 1983-09-30, Peter 2026-12-27]", S["sovetskij_sport"])

# Gáspár András: 1987 vb kf. 100 kg és 1993 U16 szf. 47 kg két ember
n = one("SELECT max(id)+1 FROM athlete")
c.execute("""INSERT INTO athlete(id,display_name,name_key,family_name,given_name,sex,is_team,canonical_name,name_source)
    SELECT ?,display_name,name_key,family_name,given_name,sex,is_team,canonical_name,name_source FROM athlete WHERE id=12224""", (n,))
assert c.execute("UPDATE placement SET athlete_id=? WHERE athlete_id=12224 AND division_id=6564", (n,)).rowcount == 1
if 12224 in persons:
    c.execute("INSERT INTO person_map VALUES(?,?)", (n, n))
c.execute("INSERT INTO athlete_nation VALUES(?,'HUN','1993-07-06','1993-07-06')", (n,))
c.execute("UPDATE athlete_nation SET date_to=date_from WHERE athlete_id=12224")
log("athlete", n, "split", "12224", f"{n} [1993 U16 47 kg, másik ember, mint az 1987-es 100 kg-os; Peter 2026-12-27]")
assert one("PRAGMA integrity_check") == "ok"
c.commit()
print(f"mérkőzés {len(L)}, súlycsoport {len(divs)}, új rekord {n}")
