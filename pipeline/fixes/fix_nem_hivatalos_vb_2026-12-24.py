#!/usr/bin/env python3
"""Az UWW szerint nem hivatalos korai világ- és Európa-bajnokságok átsorolása (Peter, 2026-12-24).
Forrás: az UWW eredménytára („unofficial” megjelölés) és a FILA 75 éves kiadványa, 56. o.: „The World Championships prior to 1921 were unofficial.”
Az en.wikipedia az 1911-es, 1921-es és 1924-es Eb-t hivatalosnak írja, UWW-forrás nélkül; itt az UWW besorolása érvényes.
A Wikipedia listájából származó „World Championship” (level 2) és „European Championship” (level 3) sorok ugyanazok a versenyek, mint az UWW
„unofficial …” sorai, csak hiányosabbak: a másolat event.duplicate_of-ot kap. Az UWW szerint nem hivatalos versenyek szintje: 6 (egyéb nemzetközi).
Ellenőrzés: a másolat minden helyezésének (súlycsoport, hely) meg kell lennie a megmaradó versenyek valamelyikében, hasonló névvel.
Használat: fix_nem_hivatalos_vb_2026-12-24.py DB"""
import sqlite3, sys, datetime, unicodedata, difflib, re
c = sqlite3.connect(sys.argv[1]); q = lambda s, *a: c.execute(s, a).fetchall()
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); N = " [Peter 2026-12-24: korai nem hivatalos vb-k és Eb-k átsorolása]"
log = lambda i, f, o, n: c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,1)", (at, "event", i, f, None if o is None else str(o), str(n) + N))
# másolat -> a megfelelő UWW-versenyek (az első kapja a duplicate_of hivatkozást)
MAP = {5804: [8], 5805: [10, 11], 5806: [18], 5807: [20], 5808: [23], 5809: [28, 29], 5810: [36, 32, 34], 5812: [42], 5813: [47], 5811: [37], 5814: [52], 5815: [56]}
def nk(s):
    s = (s or "").lower().replace("ø", "o").replace("ß", "ss")
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if ch.isalpha() or ch == " ")
    return " ".join(sorted(re.sub("(?<=[aou])e", "", s).split()))
def sim(x, y):
    a, b = nk(x).split(), nk(y).split(); m, o = sorted((a, b), key=len)
    return sum(max(difflib.SequenceMatcher(None, t, u).ratio() for u in o) for t in m) / len(m)
rows = lambda e: q("SELECT v.weight_label, p.rank, a.canonical_name FROM placement p JOIN division v ON v.id=p.division_id JOIN athlete a ON a.id=p.athlete_id WHERE v.event_id=?", e)
odd = []
for D, K in MAP.items():
    assert q("SELECT duplicate_of FROM event WHERE id=?", D) == [(None,)]
    keep = [r for k in K for r in rows(k)]
    for w, r, n in rows(D):
        s = max((sim(n, x[2]) for x in keep if x[1] == r), default=0)
        if s < .75: odd.append((D, w, r, n, round(s, 2), [x[2] for x in keep if x[1] == r and x[0] == w]))
    c.execute("UPDATE event SET duplicate_of=? WHERE id=?", (K[0], D)); log(D, "duplicate_of", None, K[0])
for i, l, n in q("SELECT id, level, name FROM event WHERE name IN ('unofficial World Championship','unoffical European Championship') AND duplicate_of IS NULL"):
    c.execute("UPDATE event SET level=6 WHERE id=?", (i,)); log(i, "level", l, 6)
c.commit(); print("átsorolt nem hivatalos verseny:", q("SELECT name, count(*) FROM event WHERE level=6 AND name LIKE 'unoff%' GROUP BY 1")); print("eltérő név:", *odd, sep="\n  "); print(q("PRAGMA integrity_check"))
