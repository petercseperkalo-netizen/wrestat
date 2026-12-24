#!/usr/bin/env python3
"""123 többszörös versenyzőrekord összevonása, majd a veterán vb-k 1992–2013 helyezései és mérkőzései.
Peter 2026-12-24 23:15: „mehet!” az összefésült listára (reports/veteran_app_osszefesules_2026-12-24.xlsx) és a betöltésre, a 2013-as listával együtt.
Forrás: lachi3.narod.ru (1992–2012), themat.com (2013, csak győztesek); nem megerősített.
Csak hozzáfűz; kivétel: person_map (összevonás), a 2012-es GR vb (event 2076) „XXX” helyszíne, és Ubrankovics Miklós (3884) neve Peter közlése szerint.
Használat: load_veteran_1992_2013_2026-12-24.py DB veteran_lachi3_2026-12-24.json"""
import sqlite3, sys, json, datetime, unicodedata, re
db, src = sys.argv[1:3]
c = sqlite3.connect(db); D = json.load(open(src))
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
one = lambda q, *a: c.execute(q, a).fetchone()
nid = lambda t: one(f"SELECT coalesce(max(id),0)+1 FROM {t}")[0]
def log(t, i, f, o, n, s=None): c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,?)", (at, t, i, f, o, n, s))
STYLE = {"FS": "Freestyle", "GR": "Greco-Roman"}
NAT = {"SRB": "SER", "ROU": "ROM"}  # az adatbázis kódjai
def key(f, g):
    n = lambda s: " ".join(re.findall("[a-z]+", "".join(x for x in unicodedata.normalize("NFKD", s) if not unicodedata.combining(x)).lower()))
    return n(f) + "|" + (n(g).split() or [""])[0]
assert not one("SELECT 1 FROM source WHERE kind IN ('lachi3','themat')"), "már betöltve"
old_p, old_b = one("SELECT count(*) FROM placement")[0], one("SELECT count(*) FROM bout")[0]

# 1. összevonások: S -> K (a megmaradó rekord)
gone = {s for s, *_ in D["merges"]}
for S, K, sn, kn in D["merges"]:
    assert K not in gone
    for i, n in ((S, sn), (K, kn)):
        assert one("SELECT canonical_name FROM athlete WHERE id=?", i) == (n,), (i, n)
        assert one("SELECT person_id FROM person_map WHERE athlete_id=?", i) in (None, (i,)), i
    M = lambda p: {p} | {a for a, in c.execute("SELECT athlete_id FROM person_map WHERE person_id=?", (p,))}
    s, k = M(S), M(K); q = lambda x: ",".join(map(str, x))
    assert not one(f"SELECT 1 FROM bout WHERE (athlete_a IN ({q(s)}) AND athlete_b IN ({q(k)})) OR (athlete_a IN ({q(k)}) AND athlete_b IN ({q(s)}))"), (S, K)
    assert not one(f"""SELECT 1 FROM placement p JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id WHERE e.duplicate_of IS NULL AND d.is_team=0 AND p.athlete_id IN ({q(s)})
        AND EXISTS(SELECT 1 FROM placement p2 JOIN division d2 ON d2.id=p2.division_id WHERE d2.event_id=d.event_id AND p2.athlete_id IN ({q(k)}))"""), (S, K)
    for a in s: c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (a, K))
    c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (K, K))
    b = one("SELECT birth_date,precision,source,url,status,note,candidates FROM athlete_birth WHERE athlete_id=?", S)
    if b and not one("SELECT 1 FROM athlete_birth WHERE athlete_id=?", K):
        c.execute("INSERT INTO athlete_birth(athlete_id,birth_date,precision,source,url,status,note,candidates) VALUES(?,?,?,?,?,?,?,?)", (K, *b)); log("athlete_birth", K, "birth_date", None, f"{b[0]} [átvéve az összevont {S} rekordról]")
    c.execute("UPDATE athlete_birth_hold SET athlete_id=? WHERE athlete_id=?", (K, S))
    c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (K, S, "azonos nemzet, egyező vagy 1–2 betűben eltérő név, illő kor és súly, nincs közös verseny", "merged: Peter 2026-12-24"))
    log("person_map", S, "person_id", str(S), f"{K} [Peter jóváhagyta 2026-12-24; {sn} = {kn}]")
print("összevonás", len(D["merges"]), "személy", len({m[1] for m in D["merges"]}))

# 2. helyezések
SRC = {}
for kind, url in (("lachi3", "https://lachi3.narod.ru"), ("themat", "https://www.themat.com/news/2013/october/")):
    SRC[kind] = nid("source"); c.execute("INSERT INTO source(id,kind,url,fetched,confirmed) VALUES(?,?,?,'2026-12-24',0)", (SRC[kind], kind, url))
sof = lambda y: SRC["themat" if y == 2013 else "lachi3"]
aid = {}; new = 0; yr = {}
for k, st, y, *_ in D["placements"]: yr.setdefault(str(k), y)
for k, p in D["persons"].items():
    s = sof(yr.get(k, 0))
    if p["aid"]:
        aid[k] = p["aid"]; assert one("SELECT 1 FROM athlete WHERE id=?", p["aid"]) and p["aid"] not in gone
    elif k not in yr: continue
    else:
        i = nid("athlete"); f, g = p["fam"], p["giv"]; new += 1
        c.execute("INSERT INTO athlete(id,display_name,name_key,family_name,given_name,is_team,canonical_name,name_source) VALUES(?,?,?,?,?,0,?,?)",
                  (i, f"{f}, {g}" if g else f, key(f, g), f, g, f"{g} {f}".strip(), "themat" if yr[k] == 2013 else "lachi3")); aid[k] = i
    have = {x for x, in c.execute("SELECT alias FROM athlete_alias WHERE athlete_id=?", (aid[k],))}
    for a in p["alias"]:
        if a not in have: c.execute("INSERT INTO athlete_alias(athlete_id,alias,name_key,source_id) VALUES(?,?,?,?)", (aid[k], a, key(*(a.replace(",", " ").split(None, 1) + [""])[:2]), s))
ev = {}
for st, y, date, city, co in D["events"]:
    if (st, y) == ("GR", 2012):
        assert one("SELECT city,style FROM event WHERE id=2076") == ("XXX", "Greco-Roman")
        c.execute("UPDATE event SET city=?,country=? WHERE id=2076", (city, co)); log("event", 2076, "city,country", "XXX,ZZZ", f"{city},{co}", sof(y)); ev[st, y] = 2076; continue
    assert not one("SELECT 1 FROM event WHERE age_group='veteran' AND level=2 AND year=? AND style=? AND duplicate_of IS NULL", y, STYLE[st])
    ev[st, y] = nid("event")
    c.execute("INSERT INTO event(id,uww_wkid,name,level,date,year,city,country,style,age_raw,age_group,style_group) VALUES(?,?,'World Championship',2,?,?,?,?,?,'veterans','veteran','olympic')",
              (ev[st, y], f"lachi3:{st.lower()}:{y}" if y < 2013 else f"themat:{st.lower()}:{y}", date, y, city, co, STYLE[st]))
    log("event", ev[st, y], "insert", None, f"veterán vb {y} {st}, nem megerősített", sof(y))
div = {}; n = 0
for k, st, y, dv, kg, rank, nat, name, page in D["placements"]:
    q = (st, y, dv, kg)
    if q == ("GR", 2012, "A", 85): continue  # UWW-adat már megvan
    if q not in div:
        w = kg - 1000 if kg > 1000 else kg
        ex = one("SELECT id FROM division WHERE event_id=2076 AND vet_cat=? AND weight_label=?", dv, f"Vet{dv} {kg}.0") if ev[st, y] == 2076 else None
        if ex: div[q] = ex[0]; assert not one("SELECT 1 FROM placement WHERE division_id=?", ex[0])
        else:
            div[q] = nid("division")
            lab, wk = (f"Vet{dv} {kg}.0", None) if ev[st, y] == 2076 else (f"Vet {dv} {'+' if kg > 1000 else ''}{w} kg", float(w))
            c.execute("INSERT INTO division(id,event_id,weight_label,weight_kg,is_team,vet_cat,bouts_status) VALUES(?,?,?,?,0,?,'none')", (div[q], ev[st, y], lab, wk, dv))
    nn = NAT.get(nat, nat)
    c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,0)", (div[q], aid[str(k)], rank, nn, sof(y))); n += 1
    if nn:
        d = one("SELECT date FROM event WHERE id=?", ev[st, y])[0]; c.execute("INSERT INTO athlete_nation VALUES(?,?,?,?)", (aid[str(k)], nn, d, d))
for i in div.values(): c.execute("UPDATE division SET n_ranked=(SELECT count(*) FROM placement WHERE division_id=?) WHERE id=?", (i, i))
old = one("SELECT canonical_name FROM athlete WHERE id=3884")[0]
c.execute("UPDATE athlete SET canonical_name='Miklós Ubrankovics',family_name='Ubrankovics',given_name='Miklós' WHERE id=3884"); log("athlete", 3884, "canonical_name", old, "Miklós Ubrankovics [Peter közlése, 2026-12-24]")
dup = c.execute("""SELECT d.event_id,coalesce(m.person_id,p.athlete_id) a,count(*) FROM placement p JOIN division d ON d.id=p.division_id LEFT JOIN person_map m ON m.athlete_id=p.athlete_id
                   WHERE d.event_id IN (%s) GROUP BY 1,2 HAVING count(*)>1""" % ",".join(map(str, ev.values()))).fetchall()
assert not dup, dup

# 3. mérkőzések (2009 GR; 1996–2002: csak a lett versenyzőké)
for x, y_, v, w, ca, cb, sa, sb, na, nb, ta, tb, st, y in D["bouts"]:
    s = "a" if ca > cb else "b"; A, B = aid[str(x)], aid[str(y_)]; d = div[st, y, v, w]; assert A != B and ca != cb
    c.execute("""INSERT INTO bout(division_id,athlete_a,athlete_b,winner,score_a,score_b,cp_a,cp_b,victory_type,source_id,confirmed,a_name,b_name,a_nation,b_nation,winner_side)
                 VALUES(?,?,?,?,?,?,?,?,'',?,0,?,?,?,?,?)""", (d, A, B, A if s == "a" else B, sa, sb, ca, cb, SRC["lachi3"], na.replace("\ufffd", "?"), nb.replace("\ufffd", "?"), NAT.get(ta, ta), NAT.get(tb, tb), s))
    c.execute("UPDATE division SET bouts_status='partial' WHERE id=?", (d,))
log("bout", None, "insert", None, f"{len(D['bouts'])} mérkőzés, veterán vb 1996–2009, lachi3.narod.ru, nem megerősített", SRC["lachi3"])
assert one("SELECT count(*) FROM placement")[0] == old_p + n and one("SELECT count(*) FROM bout")[0] == old_b + len(D["bouts"])
print("versenyek", len(ev), "súlycsoport", len(div), "helyezés", n, "új versenyző", new, "meglévőhöz kötve", len(aid) - new, "mérkőzés", len(D["bouts"]))
assert one("PRAGMA integrity_check") == ("ok",); c.commit(); print("kész, integrity ok")
