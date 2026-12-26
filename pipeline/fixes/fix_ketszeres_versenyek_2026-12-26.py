#!/usr/bin/env python3
"""Kétszer szereplő versenyek összevonása és hibás korosztályok javítása (Peter 2026-12-23: „ha egy verseny kétszer
szerepel, akkor javítsd”; 2026-12-26: „ha eredmény pontosítást találtál … természetesen javítsd”).
Előtte: merge_kettos_rekordok_2026-12-26.py DB kettos_rekord_versenyparok_2026-12-26.json (ugyanaz a mezőny, két azonosítóval).
A másolat event.duplicate_of-ot kap, mérkőzései és hiányzó helyezései átkerülnek; minden lépés a change_log-ban.
Használat: fix_ketszeres_versenyek_2026-12-26.py DB"""
import collections
import datetime
import sqlite3
import sys

c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
NOTE = " [Peter 2026-12-23 és 2026-12-26: kétszer szereplő verseny, talált hiba javítása]"
st = collections.Counter()


def q(s, *a):
    return c.execute(s, a).fetchall()


def log(t, i, f, o, n):
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,1)",
              (at, t, i, f, None if o is None else str(o), str(n) + NOTE))


def upd(t, i, f, n):
    o = q(f"SELECT {f} FROM {t} WHERE id=?", i)[0][0]
    if o != n:
        c.execute(f"UPDATE {t} SET {f}=? WHERE id=?", (n, i))
        log(t, i, f, o, n)
        st[f"{t}.{f}"] += 1


# megmaradó (UWW Arena, eredményekkel) ← az UWW-adatbázis üres bejegyzése; a hivatalos név, város és ország marad
EMPTY = [(5362, 2736), (5363, 2737), (5177, 4051), (5175, 4055), (5600, 4252), (5599, 4288), (5598, 4289), (5661, 4439),
         (5662, 4440), (5660, 4442), (5647, 4462), (5734, 4659), (5735, 4660), (5725, 4662), (5726, 4663), (5724, 4664),
         (5729, 4665), (5723, 4666), (5722, 4667), (5721, 4668), (5727, 4669), (5728, 4670), (5718, 4702), (5720, 4703),
         (5719, 4704)]
# megmaradó (UWW-adatbázis) ← Arena-másolat egyetlen súlycsoporttal, amelyhez a megmaradónál nem volt mérkőzés
ONE = [(4020, 5554), (4056, 5551), (4768, 5710), (3932, 5153), (4131, 5550), (4602, 5216), (4739, 5711), (3833, 5484),
       (4990, 5305)]

P = dict(q("SELECT athlete_id, person_id FROM person_map"))


def key(e):
    return q("SELECT year, style, age_group, level FROM event WHERE id=? AND duplicate_of IS NULL", e)[0]


for keep, dup in EMPTY:
    assert key(keep) == key(dup), (keep, dup)
    for t in ("placement", "bout"):
        assert not q(f"SELECT 1 FROM {t} x JOIN division d ON d.id=x.division_id WHERE d.event_id=?", dup)
    for f in ("name", "city", "country"):
        v = q(f"SELECT {f} FROM event WHERE id=?", dup)[0][0]
        if v:
            upd("event", keep, f, v)
    upd("event", dup, "duplicate_of", keep)

for keep, dup in ONE:
    assert key(keep) == key(dup), (keep, dup)
    (src, w, status), = q("SELECT id, weight_kg, bouts_status FROM division WHERE event_id=?", dup)
    (dst,), = q("SELECT id FROM division WHERE event_id=? AND weight_kg=? AND is_team=0", keep, w)
    assert not q("SELECT 1 FROM bout WHERE division_id=?", dst)
    if keep == 4990:
        # Pat Shaw 2026: az UWW-lista a két indulót 72 kg-nál hozza, az UWW mérkőzéslapja 76 kg-nál, mint a többi versenyüket
        (wrong,), = q("SELECT id FROM division WHERE event_id=4990 AND weight_kg=72")
        for i, in q("SELECT id FROM placement WHERE division_id=?", wrong):
            upd("placement", i, "division_id", dst)
        upd("division", wrong, "n_ranked", 0)
    have = {P.get(a, a) for a, in q("SELECT athlete_id FROM placement WHERE division_id=?", dst)}
    ranks = {r for r, in q("SELECT rank FROM placement WHERE division_id=?", dst)}
    for a, r, nat, sid, conf in q("SELECT athlete_id, rank, nation, source_id, confirmed FROM placement WHERE division_id=?", src):
        if P.get(a, a) in have:
            continue
        assert r not in ranks, (keep, dup, a, r)
        i = c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,?)",
                      (dst, a, r, nat, sid, conf)).lastrowid
        log("placement", i, "insert", None, f"event {keep}, {r}. hely, athlete {a}, a {dup} példányból")
        st["átvett helyezés"] += 1
    for i, in q("SELECT id FROM bout WHERE division_id=?", src):
        upd("bout", i, "division_id", dst)
    upd("division", dst, "bouts_status", status)
    upd("division", dst, "n_ranked", q("SELECT COUNT(*) FROM placement WHERE division_id=? AND rank IS NOT NULL", dst)[0][0])
    upd("event", dup, "duplicate_of", keep)

for i, in q("SELECT id FROM bout WHERE b_name='KABISOV Devid TEAMS LIST BY'"):
    upd("bout", i, "b_name", "KABISOV Devid")

# hibás U15 jelölés: a kiírás születési évei és a súlycsoportok szerint
ISF22 = "ISF birkózó szabályzat, Gymnasiade 2022: U18, 2004–2006-ban születettek (events.isfsports.org)"
ISF26 = "ISF Gymnasiade 2026 Bulletin 1: birkózás, 2009–2011-ben születettek (isfsports.org)"
CAC11 = "Juegos Escolares Centroamericanos y del Caribe: 15–17 évesek (es.wikipedia); az ismert születési évek 1994–1996"
AGE = [(e, "u18", 18, "U18", ISF22) for e in (4150, 4152, 4153)]
AGE += [(e, "u17", 17, "U17", ISF26) for e in (4866, 4867, 4868)] + [(e, "u17", 17, "U17", CAC11) for e in (1887, 1888)]
for e, g, lim, lab, src in AGE:
    assert q("SELECT age_group FROM event WHERE id=?", e) == [("u15",)]
    for f, v in (("age_group", g), ("age_limit", lim), ("age_label", lab), ("age_src", src)):
        upd("event", e, f, v)

assert q("PRAGMA integrity_check") == [("ok",)]
c.commit()
print(dict(st))
