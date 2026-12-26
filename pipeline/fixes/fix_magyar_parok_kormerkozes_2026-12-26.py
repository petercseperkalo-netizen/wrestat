#!/usr/bin/env python3
"""Peter 2026-12-26 17:02 kérése: (1) az átnézett magyar párok összevonása; (2) téves egyesítések szétválasztása;
(3) hiányzó helyezések a teljes körmérkőzésekből, minden korosztályban.
Sorrend: győzelmek száma; két azonos győzelemszámú versenyzőnél az egymás elleni eredmény (UWW-szabály). Három vagy több azonos
győzelemszám esetén és hiányos körmérkőzésnél nem kerül be helyezés. Aki egy mérkőzést sem vívott meg, nem kap helyezést.
Próba ismert sorrendeken: 3052-ből 3031 egyezik; kettős holtversenynél (2017-től) 59-ből 57.
Használat: fix_magyar_parok_kormerkozes_2026-12-26.py DB"""
import collections
import datetime
import itertools
import sqlite3
import sys

SOURCE = 22  # uww_arena_derived
MERGE = [  # (megmaradó, beolvadó) – Peter „I” jelölése az átnézett lapon
    (35227, 98643), (2400, 111857), (6521, 8910), (33586, 31767), (3874, 112284), (115006, 87970), (28413, 31995), (88518, 88045),
    (62254, 105962), (113128, 88388), (53473, 96832), (30140, 31419), (105912, 104535), (9367, 114932), (3150, 112076), (113394, 93345)]
UNDO = [  # a 2026-12-26-i összevonásból visszavonva: a hivatalos (UWW) név vagy a korosztály szerint más ember
    (95804, 24390), (73359, 65197), (101097, 62717), (92643, 70232), (100353, 66831), (99300, 64519), (114337, 18905), (113241, 67682),
    (27488, 34007), (99266, 49897), (109044, 69317), (101504, 42172)]
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
pid = lambda a: persons.get(a, a)


def log(tbl, row, field, old, new, src=None):
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,?)", (at, tbl, row, field, str(old), new, src))


def relink(a, dst):
    persons[a] = dst
    c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (a, dst))


# 1. visszavont összevonások
for a, dst in UNDO:
    assert persons[a] == dst
    relink(a, a)
    c.execute("UPDATE identity_review SET decision='kept separate: 2026-12-26' WHERE athlete_a=? AND athlete_b=?", (dst, a))
    assert c.execute("SELECT changes()").fetchone()[0] == 1
    log("person_map", a, "person_id", dst, f"{a} [visszavonva: a hivatalos név vagy korosztály szerint más ember]")

# 2. egy rekordon két ember
# Varga József: az 1931-es Eb-bronzérmes és a 2019–2024-es veterán versenyző
new = c.execute("SELECT max(id)+1 FROM athlete").fetchone()[0]
c.execute("""INSERT INTO athlete(id,display_name,name_key,family_name,given_name,sex,is_team,canonical_name,name_source)
    SELECT ?,display_name,name_key,family_name,given_name,sex,0,canonical_name,name_source FROM athlete WHERE id=1570""", (new,))
relink(new, new)
div1931 = 299
assert c.execute("UPDATE placement SET athlete_id=? WHERE athlete_id=1570 AND division_id=?", (new, div1931)).rowcount == 1
for col in ("athlete_a", "athlete_b", "winner"):
    c.execute(f"UPDATE bout SET {col}=? WHERE {col}=1570 AND division_id=?", (new, div1931))
c.execute("UPDATE athlete_nation SET athlete_id=? WHERE athlete_id=1570 AND date_from LIKE '1931%'", (new,))
log("athlete", new, "split", 1570, f"{new} [Peter 2026-12-26: az 1931-es Varga József külön versenyző]")
# Alexandra Köteles (női, 2006–2018) és Alexandru Köteles (férfi, 1985–1988)
assert persons[31740] == 10779
relink(31740, 31740)
assert c.execute("UPDATE placement SET athlete_id=31740 WHERE athlete_id=12143 AND division_id=12867").rowcount == 1
for col in ("athlete_a", "athlete_b", "winner"):
    c.execute(f"UPDATE bout SET {col}=31740 WHERE {col}=12143 AND division_id=12867")
assert c.execute("UPDATE athlete_birth SET athlete_id=31740 WHERE athlete_id=10779").rowcount == 1
c.execute("UPDATE athlete_birth_hold SET athlete_id=31740 WHERE athlete_id=10779")
c.execute("UPDATE identity_review SET decision='kept separate: Peter 2026-12-26' WHERE athlete_a IN (10779,31740) AND athlete_b IN (10779,31740)")
log("person_map", 31740, "split", 10779, "31740 [Peter 2026-12-26: a női és a férfi versenyző két ember]")
# Szenttamási Noémi (UWW-név) rekordja Róza nevén jelent meg; a 2024-es Eb Rózáé (a mérkőzéslap szerint)
c.execute("UPDATE athlete SET canonical_name='Noemi Szenttamasi' WHERE id=41349 AND display_name='Szenttamasi, Noemi'")
assert c.execute("SELECT changes()").fetchone()[0] == 1
assert not c.execute("SELECT 1 FROM placement WHERE athlete_id=59737 AND division_id=36918").fetchone()
assert c.execute("UPDATE placement SET athlete_id=59737 WHERE athlete_id=41349 AND division_id=36918").rowcount == 1
for col in ("athlete_a", "athlete_b", "winner"):
    c.execute(f"UPDATE bout SET {col}=59737 WHERE {col}=41349 AND division_id=36918")
log("athlete", 41349, "canonical_name", "Roza Szenttamasi", "Noemi Szenttamasi [hivatalos UWW-név; a 2024-es Eb átkerült Rózához, 59737]")

# 3. összevonások
c.executescript("CREATE INDEX tmp_ba ON bout(athlete_a); CREATE INDEX tmp_bb ON bout(athlete_b);")
name = dict(c.execute("SELECT id,canonical_name FROM athlete"))
for dst, src in MERGE:
    dst = pid(dst)
    assert pid(src) == src and dst != src, (dst, src)
    ids = lambda p: [a for a, q in persons.items() if q == p] or [p]
    A, B = ids(dst), ids(src)
    q = lambda v: ",".join(map(str, v))
    assert not c.execute(f"""SELECT 1 FROM placement x JOIN placement y ON y.division_id=x.division_id
        WHERE x.athlete_id IN ({q(A)}) AND y.athlete_id IN ({q(B)})""").fetchone(), (dst, src)
    assert not c.execute(f"SELECT 1 FROM bout WHERE (athlete_a IN ({q(A)}) AND athlete_b IN ({q(B)})) OR (athlete_a IN ({q(B)}) AND athlete_b IN ({q(A)}))").fetchone()
    relink(dst, dst)
    for a in B:
        relink(a, dst)
    c.execute("DELETE FROM identity_review WHERE athlete_a IN (?,?) AND athlete_b IN (?,?)", (dst, src, dst, src))
    c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (dst, src, "Peter átnézte a magyar listát", "merged: Peter 2026-12-26"))
    if not c.execute("SELECT 1 FROM athlete_birth WHERE athlete_id=?", (dst,)).fetchone():
        c.execute("UPDATE athlete_birth SET athlete_id=? WHERE athlete_id=?", (dst, src))
    log("person_map", src, "person_id", src, f"{dst} [Peter jóváhagyta 2026-12-26; {name[src]} → {name[dst]}]")
c.executescript("DROP INDEX tmp_ba; DROP INDEX tmp_bb;")

# 4. helyezések a teljes körmérkőzésekből
event = dict(c.execute("SELECT id,event_id FROM division"))
bouts, placed = collections.defaultdict(list), {d for d, in c.execute("SELECT DISTINCT division_id FROM placement")}
for d, *b in c.execute("""SELECT b.division_id,b.athlete_a,b.athlete_b,b.winner_side,b.a_nation,b.b_nation,b.victory_type
        FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id JOIN source s ON s.id=b.source_id
        WHERE e.duplicate_of IS NULL AND d.is_team=0 AND e.style IN ('Greco-Roman','Freestyle','Female wrestling')"""):
    if d not in placed:
        bouts[d].append(b)
# aki ugyanazon a versenyen más súlycsoportban is szerepel, annál a csoport lehet részcsoport vagy bemutató mérkőzés: kimarad
seen = collections.defaultdict(set)
for d, a in c.execute("SELECT division_id,athlete_id FROM placement"):
    seen[pid(a), event[d]].add(d)
for d, rows in bouts.items():
    for a, b, *_ in rows:
        seen[pid(a), event[d]].add(d)
        seen[pid(b), event[d]].add(d)
stat = collections.Counter()
for d, rows in sorted(bouts.items()):
    if any(a is None or b is None or a == b or w not in ("a", "b") for a, b, w, *_ in rows):
        stat["hiányos"] += 1
        continue
    wins, beat, nation, types, pairs = collections.Counter(), set(), {}, collections.defaultdict(set), collections.Counter()
    for a, b, w, na, nb, victory in rows:
        a, b = pid(a), pid(b)
        win, lose = (a, b) if w == "a" else (b, a)
        wins[win] += 1
        wins[lose] += 0
        beat.add((win, lose))
        nation[a], nation[b] = na, nb
        types[a].add(victory)
        types[b].add(victory)
        pairs[frozenset((a, b))] += 1
    k = len(wins)
    if len(pairs) != k * (k - 1) // 2 or max(pairs.values()) > 1:
        stat["hiányos"] += 1
        continue
    if max(collections.Counter(wins.values()).values()) > 2:
        stat["hármas holtverseny"] += 1
        continue
    if any(len(seen[a, event[d]]) > 1 for a in wins):
        stat["több súlycsoportban induló"] += 1
        continue
    order = []
    for _, g in itertools.groupby(sorted(wins, key=lambda x: -wins[x]), key=lambda x: wins[x]):
        g = list(g)
        order += g if len(g) == 1 or (g[0], g[1]) in beat else g[::-1]
    added = 0
    for rank, a in enumerate(order, 1):
        if wins[a] or not types[a] <= {"VFO", "DSQ"}:
            c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,1)", (d, a, rank, nation[a], SOURCE))
            added += 1
    c.execute("UPDATE division SET n_ranked=? WHERE id=?", (added, d))
    log("division", d, "placement", 0, f"+{added} helyezés a teljes körmérkőzésből [Peter 2026-12-26]", SOURCE)
    stat["súlycsoport"] += 1
    stat["helyezés"] += added
assert not c.execute("""SELECT 1 FROM placement x JOIN person_map m ON m.athlete_id=x.athlete_id WHERE m.person_id IN (
    SELECT person_id FROM person_map WHERE athlete_id IN (%s)) GROUP BY m.person_id,x.division_id HAVING count(*)>1""" % ",".join(str(x) for p in MERGE for x in p)).fetchone()
assert c.execute("PRAGMA integrity_check").fetchone() == ("ok",)
c.commit()
print("összevonva", len(MERGE), "visszavonva", len(UNDO), "új rekord", new, dict(stat))
