#!/usr/bin/env python3
"""Veterán vb-k 1996–2012: helyezések (1. rész) és a 2009-es kötöttfogású vb mérkőzései (2. rész). Forrás: lachi3.narod.ru, nem megerősített.
Peter 2026-12-24 21:25: „fésüld össze … haladjunk sorban a rész eredmények megmutatásával, majd feltöltésével”.
Csak hozzáfűz; kivétel: a 2012-es GR vb (event 2076) „XXX” helyszíne kitöltve, és Urbanovics Miklós (3884) neve Peter közlése szerint.
Használat: load_veteran_1996_2012_2026-12-24.py DB veteran_lachi3.json 1|2"""
import sqlite3, sys, json, datetime, unicodedata, re
db, src, part = sys.argv[1:4]
c = sqlite3.connect(db); D = json.load(open(src))
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
log = lambda t, i, f, o, n: c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,?)", (at, t, i, f, o, n, SRC))
one = lambda q, *a: c.execute(q, a).fetchone()
nid = lambda t: one(f"SELECT coalesce(max(id),0)+1 FROM {t}")[0]
STYLE = {"FS": "Freestyle", "GR": "Greco-Roman"}
NAT = {"SRB": "SER", "ROU": "ROM"}  # az adatbázis kódjai
def key(f, g):
    n = lambda s: " ".join(re.findall("[a-z]+", "".join(x for x in unicodedata.normalize("NFKD", s) if not unicodedata.combining(x)).lower()))
    return n(f) + "|" + (n(g).split() or [""])[0]
r = one("SELECT id FROM source WHERE kind='lachi3'")
if part == "1":
    assert not r, "már betöltve"
    SRC = nid("source")
    c.execute("INSERT INTO source(id,kind,url,fetched,confirmed) VALUES(?,'lachi3','https://lachi3.narod.ru','2026-12-24',0)", (SRC,))
    aid = {}; new = 0
    for k, p in D["persons"].items():
        if p["aid"]:
            aid[k] = p["aid"]; assert one("SELECT 1 FROM athlete WHERE id=?", p["aid"])
        else:
            i = nid("athlete"); f, g = p["fam"], p["giv"]; new += 1
            c.execute("INSERT INTO athlete(id,display_name,name_key,family_name,given_name,is_team,canonical_name,name_source) VALUES(?,?,?,?,?,0,?,'lachi3')",
                      (i, f"{f}, {g}" if g else f, key(f, g), f, g, f"{g} {f}".strip()))
            aid[k] = i
        have = {x for x, in c.execute("SELECT alias FROM athlete_alias WHERE athlete_id=?", (aid[k],))}
        for a in p["alias"]:
            if a not in have:
                c.execute("INSERT INTO athlete_alias(athlete_id,alias,name_key,source_id) VALUES(?,?,?,?)", (aid[k], a, key(*(a.replace(",", " ").split(None, 1) + [""])[:2]), SRC))
    ev = {}
    for st, y, date, city, co in D["events"]:
        if (st, y) == ("GR", 2012):
            assert one("SELECT city,style FROM event WHERE id=2076") == ("XXX", "Greco-Roman")
            c.execute("UPDATE event SET city=?,country=? WHERE id=2076", (city, co)); log("event", 2076, "city,country", "XXX,ZZZ", f"{city},{co}"); ev[st, y] = 2076; continue
        assert not one("SELECT 1 FROM event WHERE age_group='veteran' AND level=2 AND year=? AND style=? AND duplicate_of IS NULL", y, STYLE[st])
        ev[st, y] = nid("event")
        c.execute("INSERT INTO event(id,uww_wkid,name,level,date,year,city,country,style,age_raw,age_group,style_group) VALUES(?,?,'World Championship',2,?,?,?,?,?,'veterans','veteran','olympic')",
                  (ev[st, y], f"lachi3:{st.lower()}:{y}", date, y, city, co, STYLE[st]))
        log("event", ev[st, y], "insert", None, f"veterán vb {y} {st}, lachi3.narod.ru, nem megerősített")
    div = {}; n = 0
    for k, st, y, dv, kg, rank, nat, name, page in D["placements"]:
        if (st, y, dv, kg) == ("GR", 2012, "A", 85): continue  # UWW-adat már megvan
        q = (st, y, dv, kg)
        if q not in div:
            w = kg - 1000 if kg > 1000 else kg
            ex = one("SELECT id FROM division WHERE event_id=? AND vet_cat=? AND weight_label=?", ev[st, y], dv, f"Vet{dv} {kg}.0") if ev[st, y] == 2076 else None
            if ex: div[q] = ex[0]; assert not one("SELECT 1 FROM placement WHERE division_id=?", ex[0])
            else:
                div[q] = nid("division")
                lab, wk = (f"Vet{dv} {kg}.0", None) if ev[st, y] == 2076 else (f"Vet {dv} {'+' if kg > 1000 else ''}{w} kg", float(w))
                c.execute("INSERT INTO division(id,event_id,weight_label,weight_kg,is_team,vet_cat,bouts_status) VALUES(?,?,?,?,0,?,'none')", (div[q], ev[st, y], lab, wk, dv))
        nn = NAT.get(nat, nat)
        c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,0)", (div[q], aid[str(k)], rank, nn, SRC)); n += 1
        if nn:
            d = one("SELECT date FROM event WHERE id=?", ev[st, y])[0]
            c.execute("INSERT INTO athlete_nation VALUES(?,?,?,?)", (aid[str(k)], nn, d, d))
    for i in div.values(): c.execute("UPDATE division SET n_ranked=(SELECT count(*) FROM placement WHERE division_id=?) WHERE id=?", (i, i))
    old = one("SELECT canonical_name FROM athlete WHERE id=3884")[0]
    c.execute("UPDATE athlete SET canonical_name='Miklós Ubrankovics' WHERE id=3884"); log("athlete", 3884, "canonical_name", old, "Miklós Ubrankovics [Peter közlése, 2026-12-24]")
    dup = c.execute("""SELECT d.event_id,coalesce(m.person_id,p.athlete_id) a,count(*) FROM placement p JOIN division d ON d.id=p.division_id LEFT JOIN person_map m ON m.athlete_id=p.athlete_id
                       WHERE d.event_id IN (%s) GROUP BY 1,2 HAVING count(*)>1""" % ",".join(map(str, ev.values()))).fetchall()
    assert not dup, dup
    print("versenyek", len(ev), "súlycsoport", len(div), "helyezés", n, "új versenyző", new, "meglévőhöz kötve", len(aid) - new)
else:
    SRC = r[0]; E = one("SELECT id FROM event WHERE uww_wkid='lachi3:gr:2009'")[0]
    dv = {(v, w): i for i, v, w in c.execute("SELECT id,vet_cat,weight_kg FROM division WHERE event_id=?", (E,))}
    assert not one("SELECT 1 FROM bout b JOIN division d ON d.id=b.division_id WHERE d.event_id=?", E)
    al = {}
    for a, s, d in c.execute("SELECT p.athlete_id,al.alias,p.division_id FROM placement p JOIN division d ON d.id=p.division_id JOIN athlete_alias al ON al.athlete_id=p.athlete_id WHERE d.event_id=?", (E,)): al.setdefault((d, s), a)
    pk = {(k, dv[v, float(w)]): r_ for k, st, y, v, w, r_, *_ in D["placements"] if (st, y) == ("GR", 2009)}
    ath = {}
    for k, st, y, v, w, r_, nat, name, pg in D["placements"]:
        if (st, y) != ("GR", 2009): continue
        d = dv[v, float(w)]; p = D["persons"][str(k)]
        a = p["aid"] or al.get((d, name)) or next((al[d, x] for x in p["alias"] if (d, x) in al), None)
        if a is None:
            f, g = p["fam"], p["giv"]; a = one("SELECT p.athlete_id FROM placement p JOIN athlete a ON a.id=p.athlete_id WHERE p.division_id=? AND a.display_name=?", d, f"{f}, {g}" if g else f)[0]
        ath[k] = a
    for x, y, v, w, ca, cb, sa, sb, na, nb, ta, tb in D["bouts"]:
        s = "a" if ca > cb else "b"; A, B = ath[x], ath[y]; assert A != B
        c.execute("""INSERT INTO bout(division_id,athlete_a,athlete_b,winner,score_a,score_b,cp_a,cp_b,victory_type,source_id,confirmed,a_name,b_name,a_nation,b_nation,winner_side)
                     VALUES(?,?,?,?,?,?,?,?,'',?,0,?,?,?,?,?)""", (dv[v, float(w)], A, B, A if s == "a" else B, sa, sb, ca, cb, SRC, na.replace("\ufffd", "?"), nb.replace("\ufffd", "?"), NAT.get(ta, ta), NAT.get(tb, tb), s))
    c.execute("UPDATE division SET bouts_status='partial' WHERE event_id=? AND id IN (SELECT division_id FROM bout)", (E,))
    log("event", E, "bouts", "0", f"{len(D['bouts'])} mérkőzés, lachi3.narod.ru, nem megerősített"); print("mérkőzés", len(D["bouts"]))
c.commit(); print(one("PRAGMA integrity_check"), one("SELECT count(*) FROM placement"), one("SELECT count(*) FROM bout"))
