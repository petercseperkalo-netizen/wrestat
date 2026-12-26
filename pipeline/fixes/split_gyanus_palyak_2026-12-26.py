#!/usr/bin/env python3
"""Peter 2026-12-26 18:22 döntése az átnézett listáról.
(0) A téves megjelenő név miatt összevont testvérek visszabontása (más hivatalos UWW-név = más ember).
(1) Egy rekordon keveredő versenyzők szétválasztása (a terv a .json-ban: magyarok Peter I/N jelölése szerint, a többi a szabály szerint:
    a korosztály nem illik a születési évhez vagy a többi induláshoz, női és férfi szám, túl hosszú pálya nem veterán véggel).
    A legjobb eredményű pálya tartja meg az azonosítót (webcím, fotó). Mérkőzés és helyezés nem vész el, csak gazdát vált.
(2) Kétnevű rekordoknál az UWW hivatalos neve lesz a megjelenő név, a magyarok és a nyilvánvaló UWW-hibák kivételével.
(3) Az 1984–1996-os olimpiai döntők „bronze medal match” felirata „gold medal match” lesz (az 1. és a 2. helyezett mérkőzése).
Használat: split_gyanus_palyak_2026-12-26.py DB"""
import datetime
import json
import os
import sqlite3
import sys

plan = json.load(open(os.path.splitext(os.path.abspath(__file__))[0] + ".json"))
c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
persons = dict(c.execute("SELECT athlete_id,person_id FROM person_map"))
q1 = lambda sql, *a: c.execute(sql, a).fetchone()[0]
count = lambda: tuple(q1(s) for s in (
    "SELECT count(*) FROM placement", "SELECT count(*) FROM bout", "SELECT total(rank) FROM placement",
    "SELECT count(*) FROM bout WHERE winner=athlete_a", "SELECT count(*) FROM bout WHERE winner=athlete_b", "SELECT count(*) FROM bout WHERE winner IS NOT NULL"))
before = count()


def log(tbl, row, field, old, new):
    c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,?,?,?,?,NULL)", (at, tbl, row, field, str(old), new))


def relink(a, dst):
    persons[a] = dst
    c.execute("INSERT OR REPLACE INTO person_map VALUES(?,?)", (a, dst))


next_id = q1("SELECT max(id)+1 FROM athlete")
people = moved = 0
touched = set()
c.executescript("CREATE INDEX tmp_ba ON bout(athlete_a); CREATE INDEX tmp_bb ON bout(athlete_b); CREATE INDEX tmp_bw ON bout(winner); CREATE INDEX tmp_na ON athlete_nation(athlete_id);")


def move(a, new, divs):
    """a indulásai (súlycsoportok) átkerülnek a new rekordhoz"""
    for d in divs:
        n = c.execute("UPDATE placement SET athlete_id=? WHERE athlete_id=? AND division_id=?", (new, a, d)).rowcount
        for col in ("winner", "athlete_a", "athlete_b"):
            n += c.execute(f"UPDATE bout SET {col}=? WHERE {col}=? AND division_id=?", (new, a, d)).rowcount
        assert n, (a, new, d)
    touched.update((a, new))


# 1. a téves megjelenő név miatt összevont testvérek, névrokonok visszabontása: akinek más a hivatalos UWW-neve, az más ember.
# A testvér nevén futó indulás (mérkőzéslap) a testvérnél marad.
IDENT = ("display_name", "name_key", "family_name", "given_name", "uww_spid")
for o in plan["siblings"]:
    q, a = o["q"], o["i"]
    assert persons.get(a, a) == q, (q, a)
    if o["own"] is None:
        relink(a, a)
        new = a
    else:  # az azonosító (webcím, fotó) a testvéré marad, a hivatalos UWW-profil az új rekordhoz kerül
        new, next_id = next_id, next_id + 1
        c.execute("INSERT INTO athlete(id,sex,is_team,name_source) SELECT ?,sex,is_team,name_source FROM athlete WHERE id=?", (new, a))
        ident = c.execute(f"SELECT {','.join(IDENT)} FROM athlete WHERE id=?", (a,)).fetchone()
        sib = c.execute(f"SELECT {','.join(IDENT[:4])} FROM athlete WHERE id=?", (o["sib"],)).fetchone()
        c.execute(f"UPDATE athlete SET {','.join(k + '=?' for k in IDENT)} WHERE id=?", (*sib, None, a))
        c.execute(f"UPDATE athlete SET {','.join(k + '=?' for k in IDENT)} WHERE id=?", (*ident, new))
        relink(new, new)
        move(a, new, o["own"])
    c.execute("UPDATE athlete SET canonical_name=? WHERE id=?", (o["name"], new))
    c.execute("UPDATE identity_review SET decision='kept separate: 2026-12-26 más hivatalos név' WHERE (athlete_a=? AND athlete_b=?) OR (athlete_a=? AND athlete_b=?)", (a, q, q, a))
    log("person_map", new, "person_id", q, f"{new} [más hivatalos UWW-név: {o['name']}]")
    people += 1
for a, d, t in plan["give"]:
    move(a, t, [d])
    log("athlete", t, "division", a, f"{t} [{d}: a mérkőzéslap szerint a testvér, saját rekordja van]")

# 2. egy rekordon keveredő pályák szétválasztása
for o in plan["split"]:
    q, own = o["q"], list(o["own"])
    relink(q, persons.get(q, q))
    assert persons[q] == q
    for kind, a, i, *div in o["mv"]:
        assert persons.get(a, a) in (q, *own), (q, a)
        if kind == "relink":
            relink(a, own[i])
            c.execute("UPDATE identity_review SET decision='kept separate: 2026-12-26 gyanús pálya' WHERE (athlete_a=? AND athlete_b=?) OR (athlete_a=? AND athlete_b=?)", (a, q, q, a))
            log("person_map", a, "person_id", q, f"{own[i]} [szétválasztva: {o['why']}]")
            continue
        new, next_id = next_id, next_id + 1
        c.execute("""INSERT INTO athlete(id,display_name,name_key,family_name,given_name,sex,is_team,canonical_name,name_source)
            SELECT ?,display_name,name_key,family_name,given_name,sex,is_team,canonical_name,name_source FROM athlete WHERE id=?""", (new, a))
        if own[i] is None:
            own[i] = new
        relink(new, own[i])
        if len(div) > 1:  # kétnevű rekord: az új ember a mérkőzéslap szerinti nevet kapja
            c.execute("UPDATE athlete SET canonical_name=? WHERE id=?", (div[1], new))
        move(a, new, div[0])
        moved += len(div[0])
        log("athlete", new, "split", a, f"{new} [külön ember, {len(div[0])} indulás: {o['why']}]")
    assert None not in own, q
    people += len(own) - 1
    for a, date, i in o["birth"]:  # a születési dátum ahhoz tartozik, akinek a korosztályaihoz illik
        if i is None:
            c.execute("UPDATE athlete_birth SET status='check',note=coalesce(note||'; ','')||'szétválasztás után egyik pályához sem illik egyértelműen' WHERE athlete_id=?", (a,))
            log("athlete_birth", a, "status", "ok", "check")
        elif persons.get(a, a) != own[i]:
            if c.execute("SELECT 1 FROM athlete_birth WHERE athlete_id=?", (own[i],)).fetchone():
                continue
            c.execute("UPDATE athlete_birth SET athlete_id=? WHERE athlete_id=?", (own[i], a))
            log("athlete_birth", own[i], "athlete_id", a, f"{own[i]} [{date} ehhez a pályához illik]")
# nemzet-időszakok újraszámolása az érintett rekordoknál
for a in touched:
    rows = c.execute("""SELECT nation,min(date),max(date) FROM (
        SELECT p.nation,e.date FROM placement p JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id WHERE p.athlete_id=?1
        UNION ALL SELECT b.a_nation,e.date FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id WHERE b.athlete_a=?1
        UNION ALL SELECT b.b_nation,e.date FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id WHERE b.athlete_b=?1)
        WHERE nation IS NOT NULL GROUP BY nation""", (a,)).fetchall()
    c.execute("DELETE FROM athlete_nation WHERE athlete_id=?", (a,))
    c.executemany("INSERT INTO athlete_nation VALUES(?,?,?,?)", [(a, *r) for r in rows])
c.executescript("DROP INDEX tmp_ba; DROP INDEX tmp_bb; DROP INDEX tmp_bw; DROP INDEX tmp_na;")

# 3. megjelenő nevek
for a, old, new in plan["names"]:
    assert c.execute("UPDATE athlete SET canonical_name=? WHERE id=? AND canonical_name=?", (new, a, old)).rowcount == 1, a
    log("athlete", a, "canonical_name", old, f"{new} [hivatalos UWW-név, Peter 2026-12-26]")

# 4. olimpiai döntők
finals = [r[0] for r in c.execute("""SELECT b.id FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id
    JOIN placement x ON x.division_id=d.id AND x.athlete_id IN (SELECT athlete_id FROM person_map WHERE person_id=(SELECT person_id FROM person_map WHERE athlete_id=b.athlete_a) UNION SELECT b.athlete_a)
    JOIN placement y ON y.division_id=d.id AND y.athlete_id IN (SELECT athlete_id FROM person_map WHERE person_id=(SELECT person_id FROM person_map WHERE athlete_id=b.athlete_b) UNION SELECT b.athlete_b)
    WHERE e.level=1 AND e.year BETWEEN 1984 AND 1996 AND b.round='bronze medal match' AND min(x.rank,y.rank)=1 AND max(x.rank,y.rank)=2""")]
finals.append(253824)  # 1984 kf +100 kg: Blatnick–Johansson döntő (Johanssont utólag kizárták, ezért nincs helyezése)
assert len(finals) == len(set(finals)) == 80, len(finals)
for b in finals:
    c.execute("UPDATE bout SET round='gold medal match' WHERE id=?", (b,))
    log("bout", b, "round", "bronze medal match", "gold medal match [az 1. és a 2. helyezett mérkőzése]")

assert count() == before
assert not c.execute("SELECT 1 FROM person_map p JOIN person_map r ON r.athlete_id=p.person_id WHERE r.person_id<>r.athlete_id").fetchone()
c.commit()
print(f"testvér visszabontva {len(plan['siblings'])}, testvérhez átvitt indulás {len(plan['give'])}, szétválasztott rekord {len(plan['split'])}, új ember {people}, átvitt indulás {moved}, név {len(plan['names'])}, döntő {len(finals)}")
