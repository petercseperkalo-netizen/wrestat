#!/usr/bin/env python3
"""Felnőtt érmesek születési dátuma -> athlete_birth tábla. Meglévő táblát/sort nem módosít, csak ezt az egy táblát írja.
Használat: birth_dates.py DB RAW_DIR REPORT_DIR
RAW_DIR: uww_whatsmat.tsv (spid, dátum, név), uww_athletes.tsv (person_id, nemzetek, slug, dátum, ország, nem, név),
         wikidata.csv (P2727 = UWW-azonosító, P569), olympedia.tsv (person_id, olympedia_id, dátum) – az utolsó csak vitás esetekhez.
Szabályok: forrás nélkül nincs adat; -01-01 = csak az év ismert; az UWW a hivatalos; ha a források ÉVE eltér, vagy a kor nem fér össze a
versenyzett korosztállyal, a sor status='check' és az oldalon nem látszik; aki ma 18 év alatti, annak a dátumát nem tároljuk."""
import sys, os, csv, sqlite3, collections, datetime
db, raw, rep = sys.argv[1:4]
c = sqlite3.connect(db); pm = dict(c.execute("SELECT athlete_id, person_id FROM person_map")); P = lambda a: pm.get(a, a)
norm = lambda b: None if not b or b.startswith("0000") or not 1840 <= int(b[:4]) <= 2015 else (b[:4] if b[5:] in ("01-01", "00-00", "") or b[5:7] == "00" or b[8:10] == "00" else b[:10])
rd = lambda f: [l.rstrip("\n").split("\t") for l in open(os.path.join(raw, f), encoding="utf-8")] if os.path.exists(os.path.join(raw, f)) else []
spid = {s: P(a) for a, s in c.execute("SELECT id, uww_spid FROM athlete WHERE uww_spid IS NOT NULL")}
cand = collections.defaultdict(list)  # person -> [(forrás, dátum, hivatkozás)]
for s, b, *_ in rd("uww_whatsmat.tsv"):
    if s in spid and norm(b): cand[spid[s]].append(("uww_whatsmat", norm(b), "https://whatsmat.uww.org/daten.php?spid=" + s))
for p, nats, slug, b, nat, *_ in rd("uww_athletes.tsv"):
    if nat and nat in nats.split("|") and norm(b): cand[int(p)].append(("uww_athletes", norm(b), "https://uww.org/athletes/" + slug))
best = {}
for r in csv.DictReader(open(os.path.join(raw, "wikidata.csv"), encoding="utf-8")):
    s = r["spid"].upper()
    if s not in spid or "Deprecated" in r["rank"] or r["p"] not in ("9", "10", "11"): continue
    b = norm(r["b"][:10]) if r["p"] == "11" else norm(r["b"][:4])
    if b: best.setdefault((spid[s], r["s"]), {}).setdefault("Preferred" in r["rank"], set()).add(b)
oly = {}
for r in csv.DictReader(open(os.path.join(raw, "wikidata.csv"), encoding="utf-8")):
    if r["oly"] and r["spid"].upper() in spid: oly[spid[r["spid"].upper()]] = r["oly"]
for (p, q), m in best.items():
    for b in m.get(True) or m[False]: cand[p].append(("wikidata", b, q.replace("http://", "https://")))
mf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "birth_dates_manual.csv")   # kézzel megadott dátumok: minden más forrást felülírnak
manual = {}   # athlete_id;birth_date;source;url;status;note
if os.path.exists(mf):
    for r in csv.DictReader(open(mf, encoding="utf-8"), delimiter=";"): manual[P(int(r["athlete_id"]))] = r
for p, oid, b in rd("olympedia.tsv"):
    if norm(b): cand[int(p)].append(("olympedia", norm(b), "https://www.olympedia.org/athletes/" + oid))

LIMIT = {"u23": 23, "u20": 20, "junior": 20, "espoir": 20, "u18": 18, "u17": 17, "cadet": 17, "u16": 17, "u15": 15, "u13": 13}
ev = collections.defaultdict(list); medal = {}
for a, y, g, lim, rk, lvl, eid in c.execute("""SELECT p.athlete_id, e.year, e.age_group, e.age_limit, p.rank, e.level, e.id FROM placement p JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id
    JOIN athlete a ON a.id=p.athlete_id WHERE e.duplicate_of IS NULL AND d.is_team=0 AND a.is_team=0 AND e.style_group='olympic'"""):
    ev[P(a)].append((y, g, lim, eid))
    if g == "senior" and rk and 1 <= rk <= 3: medal[P(a)] = min(lvl, medal.get(P(a), 9))
# valószínű névrokon: 10+ év kihagyás ÉS a súlycsoport 12%-nál többel kisebb vagy 30%-nál többel nagyobb, vagy 17+ év kihagyás, vagy 5+ év után negyedével kisebb súlycsoport -> az egyik rész kimarad (split)
car = collections.defaultdict(list)
for a, e, y, kg in c.execute("""SELECT p.athlete_id, e.id, e.year, d.weight_kg FROM placement p JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id WHERE e.duplicate_of IS NULL AND d.is_team=0 ORDER BY e.date"""):
    if P(a) in medal: car[P(a)].append((y, e, kg))
gaps, held = [], {}
def split(p, b):
    """Kihagyásnál szétválasztott pályafutás: az a rész marad ki, amelynek életkorai messzebb vannak a jellemző 25 évtől."""
    rs = car[p]; far = lambda part: sum(abs(x[0] - int(b[:4]) - 25) for x in part) / len(part)
    for i in range(1, len(rs)):
        g = rs[i][0] - rs[i-1][0]; k0, k1 = rs[i-1][2], rs[i][2]
        if g >= 17 or (g >= 10 and k0 and k1 and not 0.88 <= k1 / k0 <= 1.3) or (g >= 5 and k0 and k1 and k1 / k0 < 0.75):
            out = rs[:i] if far(rs[:i]) > far(rs[i:]) else rs[i:]; why = f"lehetséges névrokon: {g} év kihagyás ({rs[i-1][0]}: {k0} kg, {rs[i][0]}: {k1} kg)"
            held.update({(p, x[1]): why for x in out}); gaps.append((p, why, len(out), len(rs)))
def misfit(p, b):
    """A dátummal össze nem férő eredmények: senior 13–60 év, utánpótlás legfeljebb korhatár+1, veterán legalább 34 (naptári év szerint)."""
    out = []
    for y, g, lim, e in sorted(ev[p], key=lambda x: (x[0], str(x[1]))):
        if (p, e) in held: continue
        d = y - int(b[:4]); L = lim or LIMIT.get(g)
        if (g == "senior" and not 13 <= d <= 60) or (g == "veteran" and d < 34) or (g in LIMIT and (d > L + 1 or d < L - 9)): out.append((y, g, d, e))
    return out
def decide(p, cs):
    if p in manual: r = manual[p]; return r["birth_date"], r["source"], r["url"] or None, r["status"], r["note"]
    full = [x for x in cs if len(x[1]) == 10]; cnt = collections.Counter()
    for s, b in {(s, b) for s, b, _ in full}: cnt[b] += 1
    src = lambda b: "+".join(sorted({s for s, x, _ in cs if x == b})); ref = lambda b: next(r for s, x, r in sorted(cs) [::-1] if x == b)
    years = {b[:4] for _, b, _ in cs}
    o = {b for s, b, _ in cs if s == "olympedia"}
    if len(years) > 1 and len(o) == 1:                                        # vitás évszámnál az Olympedia dönt
        b = o.pop(); return b, src(b), next(r for s, _, r in cs if s == "olympedia"), "ok", "eltérő évszám a forrásokban, az Olympedia döntött"
    ok = [b for b, n in cnt.items() if n >= 2]
    if len(ok) == 1: return ok[0], src(ok[0]), ref(ok[0]), "ok", None          # legalább két forrás ugyanazt a napot adja
    if len(years) > 1: b = (full or cs)[0][1]; return b, src(b), ref(b), "check", "eltérő évszám a forrásokban"
    if full:
        u = [x for x in full if x[0].startswith("uww")] or full
        return u[0][1], src(u[0][1]), u[0][2], "ok", "a nap forrásonként eltér, az UWW dátuma szerepel" if len(cnt) > 1 else None
    return cs[0][1], src(cs[0][1]), cs[0][2], "ok", None
t = datetime.date.today(); lim18 = f"{t.year-18}-{t:%m-%d}"
c.executescript("""DROP TABLE IF EXISTS athlete_birth;
CREATE TABLE athlete_birth(athlete_id INTEGER PRIMARY KEY REFERENCES athlete, birth_date TEXT NOT NULL, precision TEXT CHECK(precision IN ('day','year')),
  source TEXT, url TEXT, status TEXT CHECK(status IN ('ok','check')), note TEXT, candidates TEXT);""")
rows, minors, sus = [], 0, []
for p in sorted(medal):
    cs = sorted(set(cand.get(p, [])))
    if not cs and p not in manual: continue
    use = cs
    if len({x[:4] for _, x, _ in cs}) > 1:   # vitás évszám: ha van olyan dátum, amely minden versenyzett korosztállyal összefér, a többit elvetjük
        use = [x for x in cs if not misfit(p, x[1])] or cs
    b, s, u, st, note = decide(p, use)
    if p not in manual and len(use) < len(cs) and st == "ok" and not note: note = "eltérő évszám a forrásokban, csak ez fér össze a versenyzett korosztályokkal"
    if any((x if len(x) == 10 else x + "-12-31") > lim18 for _, x, _ in cs): minors += 1; continue
    split(p, b); m = misfit(p, b)
    if m:   # rossz dátum, vagy a versenyzőhöz tévesen kötött eredmény (névrokon); csak 1-2 utánpótlás-eredmény miatt a dátum még használható
        sus.append((p, b, s, m, len(ev[p]))); youth = all(g not in ("senior", "veteran") for _, g, _, _ in m); few = len(m) <= 2 and len(m) * 3 <= len(ev[p])
        if few and (youth or "+" in s): held.update({(p, e): f"{y} {g}: {d} éves lenne" for y, g, d, e in m})
        else: st, note = "check", "; ".join(f"{y} {g}: {d} éves lenne" for y, g, d, _ in m[:4])
    rows.append((p, b, "day" if len(b) == 10 else "year", s, u, st, note, "; ".join(f"{a} {x}" for a, x, _ in cs) if len({x for _, x, _ in cs}) > 1 else None))
c.executemany("INSERT INTO athlete_birth VALUES(?,?,?,?,?,?,?,?)", rows); c.commit()
c.executescript("DROP TABLE IF EXISTS athlete_birth_hold; CREATE TABLE athlete_birth_hold(athlete_id INTEGER, event_id INTEGER NOT NULL, reason TEXT);")  # athlete_id üres: az egész verseny
hf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "age_card_holds.csv")
if os.path.exists(hf): c.executemany("INSERT INTO athlete_birth_hold VALUES(?,?,?)", [(int(r["athlete_id"]) if r["athlete_id"] else None, int(r["event_id"]), r["reason"]) for r in csv.DictReader(open(hf, encoding="utf-8"), delimiter=";")])
stored = {r[0] for r in rows}
c.executemany("INSERT INTO athlete_birth_hold VALUES(?,?,?)", [(p, e, w) for (p, e), w in held.items() if p in stored])
c.commit(); got = {r[0]: r for r in rows}; os.makedirs(rep, exist_ok=True)
nm = dict(c.execute("SELECT id, canonical_name FROM athlete"))
with open(os.path.join(rep, "vitas_szuletesi_datumok.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["azonosító", "név", "legmagasabb szintű érem", "dátum", "ok", "források", "link", "olympedia"])
    for r in sorted((r for r in rows if r[5] == "check"), key=lambda r: medal[r[0]]): w.writerow([r[0], nm[r[0]], {1: "olimpia", 2: "VB", 3: "kontinens"}.get(medal[r[0]], "egyéb"), r[1], r[6], r[7] or r[3], r[4], oly.get(r[0], "")])
with open(os.path.join(rep, "gyanus_eredmenyek.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["azonosító", "név", "születési dátum", "forrás", "gyanús eredmények (év korosztály: életkor)", "gyanús db", "összes eredmény"])
    for p, b, s, m, n in sorted(sus, key=lambda x: (medal[x[0]], x[0])): w.writerow([p, nm[p], b, s, "; ".join(f"{y} {g}: {d}" for y, g, d, _ in m), len(m), n])
with open(os.path.join(rep, "lehetseges_nevrokonok.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["azonosító", "név", "ok", "kihagyott eredmények", "összes eredmény"]); w.writerows([p, nm[p], y, a, b] for p, y, a, b in sorted(gaps, key=lambda x: medal[x[0]]))
print("lehetséges névrokon", len(gaps)); print("gyanús eredményű versenyző", len(sus))
print("felnőtt érmes", len(medal), "| tárolt", len(rows), "| 18 év alatti kihagyva", minors)
for name, f in (("olimpia", lambda l: l == 1), ("VB", lambda l: l <= 2), ("kontinens", lambda l: l <= 3), ("mind", lambda l: True)):
    ps = [p for p in medal if f(medal[p])]; ok = [got[p] for p in ps if p in got and got[p][5] == "ok"]; n = len(ps)
    print(f"  {name}: {n} fő, nap {sum(r[2]=='day' for r in ok)*100/n:.1f}%, nap vagy év {len(ok)*100/n:.1f}%, vitás {sum(p in got and got[p][5]=='check' for p in ps)}")
