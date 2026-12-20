"""Add unconfirmed Wikipedia data to a built DB: missing events (medalists), OG top-8 standings, pre-2000 OG bouts.
Never overwrites UWW rows. Usage: wiki_supplement.py DB WIKI_MEDALS_JSON WIKI_OG_JSON WIKI_BOUTS_JSON MANUAL_DIR"""
import sys, json, sqlite3, re, unicodedata, difflib, collections
db = sqlite3.connect(sys.argv[1]); c = db.cursor()
WM = json.load(open(sys.argv[2])); WO = json.load(open(sys.argv[3]))
SRC = c.execute("SELECT id FROM source WHERE kind='wikipedia'").fetchone()
SRC = SRC[0] if SRC else c.execute("INSERT INTO source(kind,url,confirmed) VALUES('wikipedia','https://en.wikipedia.org',0)").lastrowid
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", re.sub(r"\(.*?\)", " ", s)).split()
def skel(t):
    for a, b in (("tsch", "ch"), ("dsch", "j"), ("dzh", "j"), ("sch", "sh"), ("zh", "j"), ("kh", "h"), ("ck", "k"), ("w", "v"), ("ph", "f"), ("tz", "z"), ("ts", "z"), ("x", "ks")): t = t.replace(a, b)
    t = re.sub(r"[cq]", "k", t); t = re.sub(r"[jy]", "i", t); t = t.replace("z", "s")
    t = t[0] + re.sub(r"[aeiouh]", "", t[1:]) if t else t
    return re.sub(r"(.)\1+", r"\1", t)
alias = collections.defaultdict(list)
for aid, al in c.execute("SELECT athlete_id, alias FROM athlete_alias"): alias[aid].append(al)
for aid, cn in c.execute("SELECT id, canonical_name FROM athlete"): alias[aid].append(cn or "")
skidx = collections.defaultdict(set)
for aid, als in alias.items():
    for al in als:
        for t in norm(al):
            if len(t) > 3: skidx[skel(t)].add(aid)
nat = collections.defaultdict(set)
for aid, n in c.execute("SELECT athlete_id, nation FROM athlete_nation"): nat[aid].add(n)
EQ = {"URS": {"RUS", "UKR", "GEO", "ARM", "AZE", "BLR", "KAZ", "UZB", "EST", "LAT", "LTU", "MDA", "KGZ", "TJK", "TKM", "EUN"}, "FRG": {"GER"}, "GDR": {"GER"}, "TCH": {"CZE", "SVK"}, "YUG": {"SRB", "CRO", "SLO", "BIH", "MKD", "MNE", "SCG"}, "IRI": {"IRN"}, "RU1": {"RUS", "FIN", "EST", "LAT", "POL"}, "BOH": {"CZE", "TCH"}, "EUN": {"RUS", "UKR", "GEO", "ARM", "AZE", "BLR", "KAZ", "UZB"}}
def nat_ok(aid, n):
    if not n or not nat[aid]: return True
    ns = nat[aid]
    return n in ns or bool(EQ.get(n, set()) & ns) or any(n in EQ.get(x, set()) for x in ns)
def same(wn, aid):
    wt = norm(wn)
    for al in alias[aid]:
        at = norm(al)
        if not at or not wt: continue
        if len(set(wt) & set(at)) >= 2: return True
        if set(wt) & set(at) and difflib.SequenceMatcher(None, " ".join(sorted(wt)), " ".join(sorted(at))).ratio() >= 0.7: return True
        if len(wt) <= 3 and any(difflib.SequenceMatcher(None, a, b).ratio() >= 0.85 for a in wt if len(a) > 3 for b in at if len(b) > 3): return True
        if difflib.SequenceMatcher(None, "".join(sorted(wt)), "".join(sorted(at))).ratio() >= 0.8: return True
        ws = [skel(a) for a in wt if len(a) > 3]; as_ = [skel(b) for b in at if len(b) > 3]
        if any(a == b or (len(a) > 3 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8) for a in ws for b in as_): return True
    return False
newath = {}; stats = collections.Counter()
def find(name, n, pool, year):
    hit = [a for a in pool if same(name, a) and nat_ok(a, n)]
    if hit: return hit[0], "medium"
    wt = norm(name)
    if wt:
        fam = skel(wt[-1]) if len(wt[-1]) > 3 else None
        cands = set()
        for t in wt:
            if len(t) > 3: cands |= skidx.get(skel(t), set())
        cands = [a for a in cands if n and n in nat[a] or (n and nat_ok(a, n) and nat[a])]
        good = [a for a in cands if sum(1 for t in wt if len(t) > 2 and any(skel(t) == skel(u) for al in alias[a] for u in norm(al))) >= min(2, len(wt))]
        if len(good) == 1: return good[0], "low"
    k = (" ".join(wt), n)
    if k not in newath:
        fam = wt[-1].title() if wt else name; giv = " ".join(wt[:-1]).title()
        newath[k] = c.execute("INSERT INTO athlete(uww_spid,display_name,name_key,family_name,given_name,canonical_name,name_source,is_team) VALUES(NULL,?,?,?,?,?,'wikipedia',0)",
                              (name, "|".join(wt), fam, giv, name)).lastrowid
        c.execute("INSERT INTO athlete_alias(athlete_id,alias,name_key,source_id) VALUES(?,?,?,?)", (newath[k], name, " ".join(wt), SRC))
        if n: c.execute("INSERT INTO athlete_nation(athlete_id,nation,date_from,date_to) VALUES(?,?,?,?)", (newath[k], n, f"{year}-01-01", f"{year}-12-31")); nat[newath[k]].add(n)
        alias[newath[k]] = [name]; stats["new_athlete"] += 1
    return newath[k], "new"
def kg(lab):
    m = re.search(r"(\+)?\s*(\d+(?:\.\d+)?)\s*kg", lab or "")
    return (("+" if m.group(1) else "") + str(float(m.group(2)))) if m else None
INFER = {y: st for y, st in c.execute("SELECT year, MIN(style) FROM event WHERE level=2 AND age_group='senior' AND style_group='olympic' AND duplicate_of IS NULL GROUP BY year HAVING COUNT(DISTINCT style)=1")}
def style(x):
    if x.get("style"): return x["style"]
    if x["kind"] == "WC": return "Female wrestling" if x["year"] >= 1987 else ("Greco-Roman" if x["year"] <= 1922 else INFER.get(x["year"]))
    if x["kind"] == "OG": return {1904: "Freestyle", 1906: "Greco-Roman"}.get(x["year"])
LV = {"OG": 1, "WC": 2, "EC": 3}
def cand_events(kind, year, st):
    rows = c.execute("SELECT id, name FROM event WHERE duplicate_of IS NULL AND age_group='senior' AND style_group='olympic' AND level=? AND year IN (?,?) AND style=?",
                     (LV[kind], year, year + 1 if year == 2020 else year, st)).fetchall()
    if kind == "EC": rows = [r for r in rows if "European Championship" in r[1]]
    if kind == "WC": rows = [r for r in rows if "World Championship" in r[1] and "Veteran" not in r[1]]
    if kind == "OG": rows = [r for r in rows if "Olympic" in r[1] and "Youth" not in r[1]] or rows
    return [r[0] for r in rows]
def find_div(x, st):
    evs = cand_events(x["kind"], x["year"], st)
    if not evs: return None, None
    w = kg(x["weight"])
    divs = [d for e in evs for d, lab in c.execute("SELECT id, weight_label FROM division WHERE event_id=? AND is_team=0", (e,)) if w and kg(lab) == w]
    if divs: return divs[0], evs
    best, bh = None, 0
    for e in evs:
        for (d,) in c.execute("SELECT id FROM division WHERE event_id=? AND is_team=0", (e,)).fetchall():
            ps = [r[0] for r in c.execute("SELECT athlete_id FROM placement WHERE division_id=? AND rank<=3", (d,))]
            h = sum(1 for _, nm, _ in x["medals"] if nm and any(same(nm, a) for a in ps))
            if h > bh: best, bh = d, h
    return (best if best and bh >= max(1, len(x["medals"]) // 2) else None), evs
def pool(d): return [r[0] for r in c.execute("SELECT athlete_id FROM placement WHERE division_id=?", (d,))]
# 1) missing events / divisions from medal tables
for x in WM:
    st = style(x)
    if not st or not x["medals"]: continue
    d, evs = find_div(x, st)
    if d: continue
    if not evs:
        name = {"WC": "World Championship", "EC": "European Championship", "OG": "Olympic Games"}[x["kind"]]
        key = f"wiki:{x['kind']}:{x['year']}:{st}"
        r = c.execute("SELECT id FROM event WHERE uww_wkid=?", (key,)).fetchone()
        eid = r[0] if r else c.execute("""INSERT INTO event(uww_wkid,name,level,date,year,style,age_raw,age_group,continent,style_group)
              VALUES(?,?,?,?,?,?,'Seniors','senior',?,'olympic')""", (key, name, LV[x["kind"]], f"{x['year']}-01-01", x["year"], st, "EUR" if x["kind"] == "EC" else None)).lastrowid
        if not r: stats["new_event"] += 1
    else:
        eid = evs[0]
    w = kg(x["weight"])
    lab = (w.lstrip("+").replace(".0", "") + " kg") if w else x["weight"]
    if w and w.startswith("+"): lab = "+" + lab
    d = c.execute("INSERT INTO division(event_id,weight_label,weight_kg,n_ranked,is_team,bouts_status) VALUES(?,?,?,?,0,'none')",
                  (eid, lab, float(w.lstrip("+")) if w else None, 0)).lastrowid; stats["new_division"] += 1
    for med, nm, cc in x["medals"]:
        if not nm: continue
        aid, _ = find(nm, cc if cc and len(cc) == 3 else None, [], x["year"])
        c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,0)", (d, aid, int(med), cc if cc and len(cc) == 3 else None, SRC)); stats["medal_added"] += 1
    c.execute("UPDATE division SET n_ranked=(SELECT COUNT(*) FROM placement WHERE division_id=?) WHERE id=?", (d, d))
# 2) OG standings (ranked lists) and pre-2000 bouts
for x in WO:
    x["kind"] = "OG"; st = style(x)
    if not st: continue
    d, _ = find_div(x, st)
    if not d: stats["og_div_unmatched"] += 1; continue
    have = {r for (r,) in c.execute("SELECT rank FROM placement WHERE division_id=?", (d,))}
    P = pool(d)
    if x["fmt"] == "ol" or any(s[0] > 0 for s in x["standings"]):
        for rk, nm, cc in x["standings"]:
            if rk <= 0 or rk in have or not nm: continue
            aid, conf = find(nm, cc, P, x["year"])
            if aid in P: continue
            c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,0)", (d, aid, rk, cc, SRC)); stats["standing_added"] += 1; P.append(aid)
        c.execute("UPDATE division SET n_ranked=(SELECT COUNT(*) FROM placement WHERE division_id=?) WHERE id=?", (d, d))
# 2b) bouts from Wikipedia per-weight pages (OG, WC, EC), only for divisions without any bouts yet
WB = json.load(open(sys.argv[4])) if len(sys.argv) > 4 and sys.argv[4].endswith(".json") else []
for x in WB:
    st = style(x)
    if not st or not x["bouts"]: continue
    d, _ = find_div(x, st)
    if not d: stats["bout_div_unmatched"] += 1; continue
    if c.execute("SELECT 1 FROM bout WHERE division_id=? LIMIT 1", (d,)).fetchone(): stats["bout_div_has_uww"] += 1; continue
    P = pool(d); nb = 0; seen = set()
    for i, b in enumerate(x["bouts"]):
        if not b["a"] or not b["b"] or b["a"] == b["b"]: continue
        k = (b["round"], b["a"], b["b"])
        if k in seen: continue
        seen.add(k)
        a_id, ca = find(b["a"], b["a_nat"], P, x["year"]); b_id, cb = find(b["b"], b["b_nat"], P, x["year"])
        conf = min(ca, cb, key=["new", "low", "medium", "high"].index)
        win = a_id if b["winner"] == "a" else b_id if b["winner"] == "b" else None
        tm = re.match(r"(\d+):(\d+)", b.get("time") or "")
        c.execute("""INSERT INTO bout(division_id,round,athlete_a,athlete_b,winner,score_a,score_b,cp_a,cp_b,victory_type,duration,duration_s,source_id,confirmed,
                     a_name,b_name,a_nation,b_nation,match_confidence,winner_side,match_no,a_bad,b_bad,a_bad_total,b_bad_total,judges,victory_raw,victory_desc,result_raw,a_periods,b_periods)
                     VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                  (d, (b["round"] or "").lower() or None, a_id, b_id, win, b["a_pts"], b["b_pts"], b["a_cp"], b["b_cp"], b["vt"], b.get("time"),
                   int(tm.group(1)) * 60 + int(tm.group(2)) if tm else None, SRC, b["a"], b["b"], b["a_nat"], b["b_nat"], conf, b["winner"], i + 1,
                   b["a_bad"], b["b_bad"], b["a_bad_total"], b["b_bad_total"], b["judges"], b["vt_raw"], b.get("vt_desc"), b["raw"], b.get("a_periods"), b.get("b_periods")))
        nb += 1
    if nb:
        c.execute("UPDATE division SET bouts_status='partial' WHERE id=? AND bouts_status='none'", (d,)); stats[x["kind"] + "_bouts"] += nb; stats[x["kind"] + "_div_with_bouts"] += 1
# 3) manually transcribed official results (e.g. UWW final books without Arena data): raw/manual/*.json
if len(sys.argv) > 5:
    import glob, os
    for fn in sorted(glob.glob(os.path.join(sys.argv[5], "*.json"))):
        M = json.load(open(fn, encoding="utf-8")); ev = M["event"]
        msrc = c.execute("SELECT id FROM source WHERE kind='uww_final_book'").fetchone()
        msrc = msrc[0] if msrc else c.execute("INSERT INTO source(kind,url,confirmed) VALUES('uww_final_book','https://cdn.uww.org',0)").lastrowid
        y = int(ev["date"][:4]); evid = {}; divs = {}
        for m in M["medals"]:
            # ha a final book mérkőzéseiből (build_db) már van helyezés erre a súlycsoportra, a kézi átirat nem kell
            if c.execute("""SELECT 1 FROM division d JOIN event e ON e.id=d.event_id WHERE e.style=? AND e.age_group IN ('veteran','veterans')
                 AND abs(julianday(e.date)-julianday(?))<=5 AND d.vet_cat=? AND abs(d.weight_kg-?)<0.01 AND d.n_ranked>0
                 AND e.uww_wkid NOT LIKE 'manual:%'""", (m["style"], ev["date"], m["vet_cat"], float(m["weight"]))).fetchone():
                stats["manual_skip_have_fb"] += 1; continue
            # final book mérkőzésekből létrejött, de döntő nélküli (csoportkörös) súlycsoport: a helyezés oda kerül, nem külön versenybe
            ex = c.execute("""SELECT d.id FROM division d JOIN event e ON e.id=d.event_id WHERE e.style=? AND e.age_group IN ('veteran','veterans')
                 AND abs(julianday(e.date)-julianday(?))<=5 AND d.vet_cat=? AND abs(d.weight_kg-?)<0.01 AND e.uww_wkid NOT LIKE 'manual:%'""",
                 (m["style"], ev["date"], m["vet_cat"], float(m["weight"]))).fetchone()
            if ex:
                aid, _ = find(m["name"], m["nation"], [r[0] for r in c.execute("SELECT DISTINCT x FROM (SELECT athlete_a x FROM bout WHERE division_id=? UNION SELECT athlete_b FROM bout WHERE division_id=?)", (ex[0], ex[0]))], y)
                c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,0)", (ex[0], aid, int(m["rank"]), m["nation"], msrc))
                c.execute("UPDATE division SET n_ranked=(SELECT COUNT(*) FROM placement WHERE division_id=?) WHERE id=?", (ex[0], ex[0])); stats["manual_medal_into_fb_div"] += 1; continue
            key = f"manual:{os.path.basename(fn)}:{m['style']}"
            if key not in evid:
                r = c.execute("SELECT id FROM event WHERE uww_wkid=?", (key,)).fetchone()
                evid[key] = r[0] if r else c.execute("""INSERT INTO event(uww_wkid,name,level,date,year,city,country,style,age_raw,age_group,style_group)
                    VALUES(?,?,2,?,?,?,?,?,'veterans','veteran','olympic')""", (key, ev["name"], ev["date"], y, ev.get("city"), ev.get("country"), m["style"])).lastrowid
                stats["manual_event"] += 1
            dk = (key, m["vet_cat"], m["weight"])
            if dk not in divs:
                divs[dk] = c.execute("INSERT INTO division(event_id,weight_label,weight_kg,n_ranked,is_team,vet_cat,bouts_status) VALUES(?,?,?,0,0,?,'none')",
                                     (evid[key], f"Vet {m['vet_cat']} {m['weight']} kg", float(m["weight"]), m["vet_cat"])).lastrowid
            aid, _ = find(m["name"], m["nation"], [], y)
            c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,0)", (divs[dk], aid, int(m["rank"]), m["nation"], msrc)); stats["manual_medal"] += 1
        for d in divs.values(): c.execute("UPDATE division SET n_ranked=(SELECT COUNT(*) FROM placement WHERE division_id=?) WHERE id=?", (d, d))
db.commit()
print(dict(stats))
