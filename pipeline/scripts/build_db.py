#!/usr/bin/env python3
"""Build wrestling.sqlite from whatsmat per-year JSON files.
Usage: build_db.py RAW_DIR OUT_SQLITE"""
import sys, os, re, json, glob, sqlite3, unicodedata, collections, difflib
raw_dir, out = sys.argv[1], sys.argv[2]
bouts_dir = sys.argv[3] if len(sys.argv) > 3 else None
fb_dir = sys.argv[4] if len(sys.argv) > 4 else None  # raw/final_book_bouts (UWW final book PDF-ekből, fb_to_bouts.py)

LEVELS = [  # (level, label, regex on event name) first match wins
 (1, "Olympic Games", r"^Olympic Games$"),
 (2, "World Championship", r"^(?:(?:Senior|U\d\d|Veterans?)[, &]*)*(?:World (?:Grappling |Beach Wrestling )?Championships?|(?:Grappling|Beach Wrestling) World Championships?)( Veterans)?( \((?:GR|FS)\))?$"),
 (3, "Continental Championship", r"^(?:(?:Senior|U\d\d|Veterans?)[, &]*)*(?:(?:Grappling|Beach Wrestling) )?(European|Asian|African|Pan American|Oceania|South American) (?:Grappling |Beach Wrestling )?Championships?( Veterans)?$"),
 (4, "Multi-sport Games", r"(European Games|Asian Games|Pan American Games|All African Games|African Games|Commonwealth Games|Mediterranean Games|Jeux Mediterran|Youth Olympic Games|World Games|Universiade|South American Games|Central American and Carib|Bolivarian Games)"),
 (5, "World Cup / Ranking Series / Qualification", r"(World Cup|Ranking Series|^RS - |Olympic Qualification|Golden Grand Prix|unofficial World Championship|unoffical European Championship)"),
 (6, "Other international", r".*"),
]
CONT = {"European": "EUR", "Asian": "ASI", "African": "AFR", "Pan American": "AME", "South American": "AME", "Oceania": "OCE"}
def continent(name):
    m = re.search(r"\b(European|Asian|African|Pan American|South American|Oceania) (?:Grappling |Beach Wrestling )?Championship", name)
    return CONT[m.group(1)] if m else None
def level(name):
    for lv, lab, rx in LEVELS:
        if re.search(rx, name): return lv
AGE = {"Seniors": "senior", "U23": "u23", "Espoir": "u20", "Juniors": "u20", "U20": "u20", "Cadets": "u17", "U17": "u17", "U15": "u15"}

TRANSLIT = [("oe", "o"), ("ue", "u"), ("ae", "a"), ("ss", "s"), ("kh", "h"), ("zh", "z"), ("dzh", "j"), ("dj", "j"),
            ("yu", "iu"), ("ju", "iu"), ("ya", "ia"), ("ja", "ia"), ("ts", "c"), ("tz", "c"), ("w", "v"), ("y", "i"), ("j", "i"),
            ("ph", "f"), ("ck", "k"), ("q", "k"), ("x", "ks")]
def strip_acc(s):
    s = s.replace("ø", "o").replace("Ø", "O").replace("ß", "ss").replace("ł", "l").replace("Ł", "L").replace("đ", "d").replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
def key(name):
    s = strip_acc(name).lower()
    s = re.sub(r"[^a-z, ]", " ", s)
    fam, _, giv = s.partition(",")
    def k(part):
        toks = [t for t in part.split() if t]
        out = []
        for t in toks:
            for a, b in TRANSLIT: t = t.replace(a, b)
            t = re.sub(r"(.)\1+", r"\1", t)          # double letters
            t = re.sub(r"(of|off)$", "ov", t); t = re.sub(r"(ii|ij|i)$", "i", t)
            out.append(t)
        return out
    f, g = k(fam), k(giv)
    return " ".join(f) + "|" + (g[0] if g else "")
def given_tokens(name):
    s = strip_acc(name).lower(); _, _, giv = s.partition(",")
    out = []
    for t in re.sub(r"[^a-z ]", " ", giv).split():
        for a, b in TRANSLIT: t = t.replace(a, b)
        out.append(re.sub(r"(.)\1+", r"\1", t))
    return out

db = sqlite3.connect(out); c = db.cursor()
c.executescript(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")).read())
src_id = c.execute("INSERT INTO source(kind,url,confirmed) VALUES('uww_whatsmat','https://whatsmat.uww.org',1)").lastrowid
ath = {}; aliases = collections.defaultdict(set); nats = collections.defaultdict(lambda: collections.defaultdict(list))
for fn in sorted(glob.glob(os.path.join(raw_dir, "*.json"))):
    d = json.load(open(fn, encoding="utf-8"))
    for e in d["events"]:
        eid = c.execute("INSERT INTO event(uww_wkid,name,level,date,year,city,country,style,age_raw,age_group,continent) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                        (e["wkid"], e["name"], level(e["name"]), e["date"], int(e["date"][:4]), e["city"], e["cc"], e["style"],
                         e["age"], "veteran" if "Veteran" in e["name"] else AGE.get(e["age"], e["age"]), continent(e["name"]))).lastrowid
        for w in e["weights"]:
            gm = re.match(r"^(male|female|[MWmw])\s*(?=[\d+>a])", w["label"])
            gp = "" if not gm else ("W " if gm.group(1).lower() in ("w", "female") else "M ")
            lab = re.sub(r"^(?:[A-Z]{2,3}(?=\d)|(?:male|female|[MWmw])\s*(?=[\d+>a]))", "", w["label"].replace(",", ".")).strip()
            lab = re.sub(r"^([+>]?\s*\d+)\s*\.+\s*0$", r"\1", lab)   # UWW elírás: "50. 0", "70..0"
            m = re.match(r"^([+>]?)\s*(\d+(?:\.\d+)?)\s*(kg)?$", lab)
            if m:
                kg = float(m.group(2)); num = ("%g" % kg)
                w["label"] = gp + ("+" if m.group(1) else "") + num + " kg"
            else:
                kg = None; w["label"] = gp + (re.sub(r"\s*kg$", "", lab).strip() or "?")
            did = c.execute("INSERT INTO division(event_id,uww_gkl,weight_label,weight_kg,n_ranked,bouts_status) VALUES(?,?,?,?,?, 'none')",
                            (eid, w["gkl"], w["label"], kg, len({r[1] for r in w["rows"]}))).lastrowid
            seen = set()
            for rk, spid, name, cc, country in sorted(w["rows"], key=lambda r: r[0] if isinstance(r[0], int) else 999):
                if spid in seen: continue          # UWW lists some athletes twice in one weight class: keep best rank
                seen.add(spid)
                if spid not in ath:
                    ath[spid] = c.execute("INSERT INTO athlete(uww_spid,display_name,name_key) VALUES(?,?,?)", (spid, name, key(name))).lastrowid
                aid = ath[spid]; aliases[aid].add(name); nats[aid][cc].append(e["date"])
                c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,1)",
                          (did, aid, rk if isinstance(rk, int) else None, cc, src_id))
for aid, names in aliases.items():
    for n in names:
        c.execute("INSERT INTO athlete_alias(athlete_id,alias,name_key,source_id) VALUES(?,?,?,?)", (aid, n, key(n), src_id))
    for cc, ds in nats[aid].items():
        c.execute("INSERT INTO athlete_nation(athlete_id,nation,date_from,date_to) VALUES(?,?,?,?)", (aid, cc, min(ds), max(ds)))
c.execute("""UPDATE event SET style_group=CASE WHEN style IN ('Greco-Roman','Freestyle','Female wrestling') THEN 'olympic'
  WHEN style='Beach Wrestling' THEN 'beach' WHEN style LIKE '%rappling%' THEN 'grappling' ELSE 'other' END""")
# UWW-duplikált versenyek: azonos név+dátum+fogásnem+korosztály; a megtartott a legtöbb helyezést tartalmazó (döntetlennél a kisebb id)
grp = collections.defaultdict(list)
for eid_, nm_, dt_, st_, ag_, np_ in c.execute("""SELECT e.id,e.name,e.date,e.style,e.age_group,(SELECT count(*) FROM placement p JOIN division d ON d.id=p.division_id WHERE d.event_id=e.id) FROM event e""").fetchall():
    grp[(nm_, dt_, st_, ag_)].append((-np_, eid_))
for v in grp.values():
    if len(v) < 2: continue
    v.sort(); keep = v[0][1]
    for _, e_ in v[1:]: c.execute("UPDATE event SET duplicate_of=? WHERE id=?", (keep, e_))
c.execute("UPDATE athlete SET is_team=1 WHERE display_name LIKE 'Team %' OR display_name LIKE 'Team,%'")
c.execute("UPDATE division SET is_team=1 WHERE weight_label='Team' OR id IN (SELECT division_id FROM placement p JOIN athlete a ON a.id=p.athlete_id WHERE a.is_team=1)")
# ---- identity resolution: UWW itself has duplicate spids for one person (e.g. Boejthe/Bojthe)
prof = collections.defaultdict(lambda: {"nat": set(), "sty": set(), "yrs": [], "ev": set()})
for aid, nat, sty, yr, eid in c.execute("""SELECT p.athlete_id,p.nation,e.style,e.year,e.id FROM placement p
        JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id"""):
    p = prof[aid]; p["nat"].add(nat); p["sty"].add("W" if sty == "Female wrestling" else sty); p["yrs"].append(yr); p["ev"].add(eid)
def lev1(a, b):
    if abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b): a, b = b, a
    return any(a == b[:i] + b[i+1:] for i in range(len(b)))
gtok = {aid: given_tokens(n) for aid, n in c.execute("SELECT id,display_name FROM athlete")}
def compatible(a, b):
    x, y = gtok[a], gtok[b]
    if not x or not y: return True
    if len(x) > len(y): x, y = y, x
    return all(t in y for t in x)
byfam = collections.defaultdict(list)
for aid, k in c.execute("SELECT id,name_key FROM athlete WHERE is_team=0"):
    fam, giv = k.split("|"); byfam[fam].append((aid, giv))
fams = collections.defaultdict(list)
for fam in byfam: fams[(fam[:3], len(fam))].append(fam)
def near_fams(fam):
    for L in (len(fam) - 1, len(fam), len(fam) + 1):
        for f in fams.get((fam[:3], L), []):
            if f == fam or lev1(f, fam): yield f
auto = review = 0; parent = {}; rev = {}
def root(x):
    while parent.get(x, x) != x: x = parent[x]
    return x
for fam, lst in byfam.items():
    for f2 in near_fams(fam):
        for a, ga in lst:
            for b, gb in byfam[f2]:
                if b <= a or not (ga == gb or (ga and gb and ga[0] == gb[0] and lev1(ga, gb))): continue
                pa, pb = prof[a], prof[b]
                if pa["ev"] & pb["ev"]: continue          # both in same event -> different people
                score = 2 * bool(pa["nat"] & pb["nat"]) + bool(pa["sty"] & pb["sty"])
                gap = min(abs(x - y) for x in pa["yrs"] for y in pb["yrs"])
                score += gap <= 4
                exact = fam == f2 and ga == gb
                # Peter's rule (12-19): no inferred merges. Automatic only for identical full names (given name present),
                # same nation; everything else is a review item unless approved in person_merges.csv.
                if exact and len(ga) >= 2 and pa["nat"] & pb["nat"] and compatible(a, b) and score >= 3:
                    ra, rb = root(a), root(b)
                    if ra == rb: continue
                    if rev.setdefault(ra, set(prof[ra]["ev"])) & rev.setdefault(rb, set(prof[rb]["ev"])):
                        review += 1; c.execute("INSERT INTO identity_review VALUES(?,?,?,NULL)", (a, b, f"score {score}, blocked: co-occur after merge")); continue
                    parent[rb] = ra; rev[ra] |= rev.pop(rb); auto += 1
                    c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (a, b, f"score {score}", "auto-merged"))
                elif score >= 2:
                    review += 1
                    c.execute("INSERT INTO identity_review VALUES(?,?,?,NULL)", (a, b, f"score {score}"))
# Peter által jóváhagyott összevonások: apply_merges.py (minden betöltés után, együttszereplés-ellenőrzéssel)
c.execute("CREATE TABLE IF NOT EXISTS person_map(athlete_id INTEGER PRIMARY KEY, person_id INTEGER)")
c.executemany("INSERT INTO person_map VALUES(?,?)", [(aid, root(aid)) for (aid,) in c.execute("SELECT id FROM athlete").fetchall()])
print("auto-merged pairs", auto, "to review", review)
db.commit()
# ---- bouts (UWW Arena result sheets, 2016-)
import datetime
SPORT = {"fs": "Freestyle", "gr": "Greco-Roman", "ww": "Female wrestling", "bw": "Beach Wrestling", "gwg": "Grappling with Gi",
         "gng": "NoGi-Grappling", "gco": "Combat Grappling", "pk": "Pankration", "amma": "Amateur MMA", "mse": "Multiple Style Event"}
AGEB = {"senior": "senior", "u23": "u23", "u20": "u20", "junior": "u20", "u17": "u17", "cadet": "u17", "u15": "u15", "veterans": "veteran", "veteran": "veteran"}
ROUND = [(r"final 1-2", "final"), (r"final 3-5|final 3-4|bronze", "bronze"), (r"repechage", "repechage"), (r"1/2", "sf"), (r"1/4", "qf"),
         (r"1/8", "r16"), (r"1/16", "r32"), (r"qualif", "qualif")]
def rnd(x):
    x = (x or "").lower()
    for rx, v in ROUND:
        if re.search(rx, x): return v
    return x or None
NATFIX = {"SER": "SRB", "ROM": "ROU", "SCG": "SRB", "YUG": "SRB", "BIH": "BIH", "GER": "GER", "NED": "NED", "SLO": "SLO", "CRO": "CRO",
          "TPE": "TPE", "KOS": "KOS", "AIN": "AIN", "RWC": "RUS", "ROC": "RUS", "UWW": "UWW"}
def nfix(n): return NATFIX.get(n or "", n or "")
def nat_eq(a, b): return not a or not b or nfix(a) == nfix(b)
def bname(n):  # "HASEGAWA Kohei" -> "Hasegawa, Kohei"
    toks = n.split(); fam = [t for t in toks if t.isupper() and len(t) > 1 or t in ("DE", "DA", "VAN")]
    giv = [t for t in toks if t not in fam]
    return (" ".join(fam) + ", " + " ".join(giv)) if fam else n
def dsec(t):
    m = re.match(r"(\d+)'(\d+)", t or ""); return int(m.group(1)) * 60 + int(m.group(2)) if m else None
def _nt(t):
    for a, b in TRANSLIT: t = t.replace(a, b)
    t = re.sub(r"(.)\1+", r"\1", t); t = re.sub(r"(of|off)$", "ov", t); return re.sub(r"(ii|ij|i)$", "i", t)
def alltok(name): return [_nt(t) for t in re.sub(r"[^a-z]", " ", strip_acc(name).lower()).split()]
_atok = {}
def atok(aid):
    if aid not in _atok:
        ns = [r[0] for r in c.execute("SELECT display_name FROM athlete WHERE id=? UNION SELECT alias FROM athlete_alias WHERE athlete_id=?", (aid, aid))]
        _atok[aid] = {t for n in ns for t in alltok(n or "")}
    return _atok[aid]
def tokscore(st, T):
    full = sum(1 for t in st if len(t) >= 2 and (t in T or (len(t) >= 4 and any(len(u) >= 4 and difflib.SequenceMatcher(None, t, u).ratio() >= 0.85 for u in T))))
    ini = sum(0.5 for t in st if len(t) == 1 and any(u.startswith(t) for u in T))
    return full + ini if full >= 1 else 0
bsrc = c.execute("INSERT INTO source(kind,url,confirmed) VALUES('uww_arena','https://uww.org/events',1)").lastrowid
evs_by = collections.defaultdict(list)
# ---- korabeli utánpótlás-korosztályok (1997 előtt a Junior/Espoir/Cadet korhatára évről évre változott)
# Forrás: en.wikipedia "List of Cadet, Junior, (and) Espoir (and U-23) World Champions in men's Greco-Roman / freestyle wrestling" (2026-12-19).
# Csak VB-re (level 2) van forrás; Eb-n és más versenyen 1997 előtt a korhatár ismeretlen, a korabeli név marad korosztályként.
AGE_SRC = "en.wikipedia: List of Cadet, Junior, Espoir and U-23 World Champions (GR/FS)"
def hist_age(raw, year, lvl, style):
    r = (raw or "").lower(); fs = style == "Freestyle"; gr = style == "Greco-Roman"
    if year >= 1997 or not (fs or gr) and lvl == 2 and False: return None
    if year >= 1997: return None
    name = "Junior" if r.startswith("junior") else "Espoir" if r.startswith("espoir") else "Cadet" if r.startswith("cadet") else None
    if not name: return None
    lim = None
    if lvl == 2 and (fs or gr):
        if name == "Junior":
            if year in (1969, 1971, 1978, 1980, 1983, 1984, 1986) or 1988 <= year <= 1995 or (fs and year == 1996): lim = 18
            elif 1973 <= year <= 1977 or year in (1979, 1981, 1982): lim = 20
        elif name == "Espoir":
            if (fs and 1983 <= year <= 1995) or (gr and 1984 <= year <= 1995): lim = 20
        elif name == "Cadet":
            if year in (1980, 1983) or (fs and year == 1975): lim = 15
            elif year == 1982: lim = 18
            elif 1987 <= year <= 1996: lim = 16
    return name, lim
for eid, raw, yr, lvl, st in c.execute("SELECT id,age_raw,year,level,style FROM event").fetchall():
    h = hist_age(raw, yr, lvl, st)
    if not h: continue
    name, lim = h
    c.execute("UPDATE event SET age_group=?, age_limit=?, age_label=?, age_src=? WHERE id=?",
              (f"u{lim}" if lim else name.lower(), lim, f"{name} (U{lim})" if lim else name, AGE_SRC if lim else "korhatár forrás nélkül", eid))
for eid, date, style, ag in c.execute("SELECT id,date,style,age_group FROM event"):
    evs_by[(style, ag)].append((eid, date))
stats = collections.Counter(); newath = {}; arena_ev = {}; seen_uuid = set(); seen_bout = set()
c.execute("UPDATE division SET vet_cat=substr(weight_label,4,1) WHERE weight_label GLOB 'Vet[A-G] *'")
VETMAP = {}
if bouts_dir and os.path.exists(os.path.join(bouts_dir, "..", "uww_veteran_divisions.json")):
    VETMAP = json.load(open(os.path.join(bouts_dir, "..", "uww_veteran_divisions.json")))
fbsrc = c.execute("INSERT INTO source(kind,url,confirmed) VALUES('uww_final_book','https://cdn.uww.org',1)").lastrowid
fbm_src = {}
ARENA_ROUNDS = json.load(open(os.path.join(fb_dir, "_arena_rounds.json"))) if fb_dir and os.path.exists(os.path.join(fb_dir, "_arena_rounds.json")) else {}
for bdir_, src_ in ((bouts_dir, bsrc), (fb_dir, fbsrc)):
    if not bdir_: continue
    for fn in sorted(glob.glob(os.path.join(bdir_, "[0-9]*.json"))):
        for e in json.load(open(fn, encoding="utf-8"))["events"]:
            try: d0 = datetime.date.fromisoformat(e["start"])
            except Exception: continue
            for w in e["weights"]:
                if w["uuid"] in seen_uuid: stats["dup_uuid"] += 1; continue
                seen_uuid.add(w["uuid"])
                stats["weights"] += 1
                mw = re.match(r"\+?(\d+(?:\.\d+)?)", str(w.get("weight") or ""))
                w["weight"] = mw.group(1) if mw else None
                if not w["bouts"]: continue
                style = SPORT.get(w["sport"]); ag = AGEB.get(w["age"])
                vd = w.get("veteran_division") or VETMAP.get(w["uuid"])
                vcat = vd.split("-")[-1].upper() if vd else None
                cand = [eid for eid, dt in evs_by.get((style, ag), []) if abs((datetime.date.fromisoformat(dt) - d0).days) <= 5]
                div, best, pl = None, -1, None
                bset = {(key(bname(x[s1])).split("|")[0], x[s2]) for x in w["bouts"] for s1, s2 in (("a", "a_nat"), ("b", "b_nat"))}
                bpeople = {(x[s1], x[s2]) for x in w["bouts"] for s1, s2 in (("a", "a_nat"), ("b", "b_nat"))}
                for eid in cand:
                    rs = c.execute("SELECT id,weight_label FROM division WHERE event_id=? AND abs(weight_kg-?)<0.01 AND (? IS NULL OR vet_cat=?)", (eid, float(w["weight"] or -1), vcat, vcat)).fetchall()
                    fem = w.get("gender") == "female"
                    rs = [x for x in rs if not x[1].startswith(("W ", "M ")) or x[1].startswith("W ") == fem]
                    r = rs[0] if rs else None
                    if not r: continue
                    prow = c.execute("SELECT a.id,a.name_key,p.nation FROM placement p JOIN athlete a ON a.id=p.athlete_id WHERE p.division_id=?", (r[0],)).fetchall()
                    pset = {(k.split("|")[0], n) for _, k, n in prow}
                    # azonosság: legalább egy (sok résztvevőnél a 30%) mérkőzéslap-szereplő azonos nemzetű, közös névtagú helyezettel
                    ptok = collections.defaultdict(set)
                    for aid_, _, n_ in prow: ptok[nfix(n_)] |= {t for t in atok(aid_) if len(t) >= 3}
                    hit = sum(1 for nm_, nt_ in bpeople if any(len(t) >= 3 and t in ptok.get(nfix(nt_), ()) for t in alltok(nm_)))
                    need = max(1, 0.3 * min(len(bpeople), len(prow)))
                    if hit < need: stats["event_cand_rejected"] += 1; continue
                    ov = len(bset & pset) + hit + 0.5 * len({n for _, n in bset} & {n for _, n in pset}) / max(len(bset), 1)
                    if ov > best: div, best = r[0], ov
                if div and best < 1: stats["weak_event_match"] += 1
                if not div:
                    # ugyanaz a bajnokság: azonos név, év, szint, fogásnem, korosztály (a dátum a két forrásban eltérhet)
                    nm0 = re.sub(r"^(Senior|U23|U20|U17|U15|Junior|Cadet)s?\s+", "", e["title"]).replace("Championships", "Championship").strip()
                    if level(nm0) <= 4:
                        same = [eid_ for eid_, in c.execute("SELECT id FROM event WHERE name=? AND year=? AND style=? AND age_group=? AND duplicate_of IS NULL AND uww_wkid NOT LIKE 'arena:%'",
                                                             (nm0, int(e["start"][:4]), style, ag)).fetchall()]
                        if len(same) == 1:
                            rs = c.execute("SELECT id,weight_label FROM division WHERE event_id=? AND abs(weight_kg-?)<0.01 AND (? IS NULL OR vet_cat=?)", (same[0], float(w["weight"] or -1), vcat, vcat)).fetchall()
                            fem = w.get("gender") == "female"
                            rs = [x for x in rs if not x[1].startswith(("W ", "M ")) or x[1].startswith("W ") == fem]
                            if rs: div = rs[0][0]; stats["event_by_name_year"] += 1
                if not div:
                    stats["arena_only_weight"] += 1
                    ek = (e["nid"], w["sport"], ag or w["age"])
                    gpre = ("W " if w.get("gender") == "female" else "M ") if style not in ("Greco-Roman", "Freestyle", "Female wrestling") else ""
                    if ek not in arena_ev:
                        nm = re.sub(r"^(Senior|U23|U20|U17|U15|Junior|Cadet)s?\s+", "", e["title"]).replace("Championships", "Championship")
                        arena_ev[ek] = c.execute("INSERT INTO event(uww_wkid,name,level,date,year,city,country,style,age_raw,age_group,continent) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            ("arena:" + e["nid"] + ":" + str(w["sport"]) + ":" + str(w["age"]), nm, level(nm), e["start"], int(e["start"][:4]), e["city"], e["country"],
                             style or str(w["sport"]), w["age"], ag or w["age"], continent(nm))).lastrowid
                    lab_ = (f"Vet {vcat} " if vcat else "") + gpre + f'{w["weight"]} kg'
                    ex_ = c.execute("SELECT id FROM division WHERE event_id=? AND weight_label=?", (arena_ev[ek], lab_)).fetchone()
                    if ex_: div = ex_[0]; stats["arena_only_reuse_div"] += 1
                    else:
                        div = c.execute("INSERT INTO division(event_id,weight_label,weight_kg,n_ranked,bouts_status,vet_cat) VALUES(?,?,?,0,'none',?)",
                                    (arena_ev[ek], lab_, float(w["weight"]) if (w["weight"] or "").replace(".", "").isdigit() else None, vcat)).lastrowid
                    pl = []
                if src_ == fbsrc and c.execute("SELECT 1 FROM bout WHERE division_id=? LIMIT 1", (div,)).fetchone(): stats["fb_skip_div_has_bouts"] += 1; continue
                if pl is None: pl = c.execute("SELECT a.id,a.name_key,p.nation FROM placement p JOIN athlete a ON a.id=p.athlete_id WHERE p.division_id=?", (div,)).fetchall()
                def find(n, nat):
                    k = key(bname(n)); fam, giv = k.split("|"); flat = fam.replace(" ", "")
                    for aid, ak, an in pl:
                        if ak == k and nat_eq(an, nat): return aid, "high"
                    for aid, ak, an in pl:
                        if ak.split("|")[0] == fam and nat_eq(an, nat): return aid, "medium"
                    best, bs = None, 0
                    if any(t.isupper() and len(t) > 1 for t in n.split()):
                        for aid, ak, an in pl:
                            if not nat_eq(an, nat): continue
                            af, ag = ak.split("|")
                            r = difflib.SequenceMatcher(None, af.replace(" ", ""), flat).ratio() + (0.15 if ag == giv else 0)
                            if r > bs: best, bs = aid, r
                        if best and bs >= 0.8: return best, "medium"
                    else:  # no family name on the sheet: match by given names within division + nation
                        toks = given_tokens(", " + n)
                        hits = [aid for aid, ak, an in pl if nat_eq(an, nat) and toks and all(t in gtok.get(aid, []) for t in toks)]
                        if len(hits) == 1: return hits[0], "medium"
                    # névsorrendtől független token-egyezés ugyanazon súlycsoport hivatalos helyezési listáján, azonos nemzetnél, csak egyértelmű legjobb jelöltre
                    st = alltok(n); sc = []
                    for aid, ak, an in pl:
                        if not nat_eq(an, nat): continue
                        sc.append((tokscore(st, atok(aid)), aid))
                    sc.sort(reverse=True)
                    if sc and ((sc[0][0] >= 1.5 and (len(sc) == 1 or sc[0][0] > sc[1][0])) or (sc[0][0] >= 1 and (len(sc) == 1 or sc[1][0] == 0))): return sc[0][1], "token"
                    r = c.execute("SELECT a.id FROM athlete a JOIN athlete_nation n ON n.athlete_id=a.id WHERE a.name_key=? AND n.nation=? LIMIT 1", (k, nat)).fetchone()
                    if r: return r[0], "low"
                    nk = (k, nat)
                    if nk not in newath:
                        newath[nk] = c.execute("INSERT INTO athlete(uww_spid,display_name,name_key) VALUES(NULL,?,?)", (bname(n).title(), k)).lastrowid
                        c.execute("INSERT INTO athlete_nation(athlete_id,nation,date_from,date_to) VALUES(?,?,?,?)", (newath[nk], nat, e["start"], e["start"]))
                    return newath[nk], "new"
                for b in w["bouts"]:
                    if src_ == bsrc:
                        fr = ARENA_ROUNDS.get(str(e["nid"]), {}).get(f'{b.get("no")}|{b["a_nat"]}|{b["b_nat"]}')
                        if fr and fr != b["round"]: b["round"] = fr; stats["arena_round_from_final_book"] += 1
                    src_b = src_
                    if src_ == fbsrc and w.get("method") not in (None, "arena_template"):
                        mk = "uww_final_book:" + w["method"]
                        if mk not in fbm_src: fbm_src[mk] = c.execute("INSERT INTO source(kind,url,confirmed) VALUES(?,'https://cdn.uww.org',1)", (mk,)).lastrowid
                        src_b = fbm_src[mk]
                    bk = (div, b["round"], b["a"], b["b"], b["a_tp"], b["b_tp"], b["a_cp"], b["b_cp"], b["victory"], b["time"])
                    if bk in seen_bout: stats["dup_bout"] += 1; continue
                    seen_bout.add(bk)
                    a_id, ca = find(b["a"], b["a_nat"]); b_id, cb = find(b["b"], b["b_nat"])
                    conf = min(ca, cb, key=["none", "new", "low", "token", "medium", "high"].index)
                    win = a_id if b["a_cp"] > b["b_cp"] else b_id if b["b_cp"] > b["a_cp"] else None
                    c.execute("""INSERT INTO bout(division_id,round,athlete_a,athlete_b,winner,score_a,score_b,cp_a,cp_b,victory_type,duration,source_id,confirmed,
                                 a_name,b_name,a_nation,b_nation,match_confidence,duration_s,winner_side,match_no) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,1,?,?,?,?,?,?,?,?)""",
                              (div, rnd(b["round"]), a_id, b_id, win, b["a_tp"], b["b_tp"], b["a_cp"], b["b_cp"], b["victory"], b["time"], src_b,
                               b["a"], b["b"], b["a_nat"], b["b_nat"], conf, dsec(b["time"]),
                               "a" if b["a_cp"] > b["b_cp"] else "b" if b["b_cp"] > b["a_cp"] else None, b.get("no")))
                    stats["bouts"] += 1; stats["conf_" + conf] += 1; stats["bouts_src%d" % src_] += 1
                st = "full" if len(w["bouts"]) >= 0.9 * max(w["count_matches"], 1) else "partial"
                c.execute("UPDATE division SET bouts_status=?, n_entries=? WHERE id=?", (st, w.get("count_entries"), div))
c.execute("""UPDATE event SET style_group=CASE WHEN style IN ('Greco-Roman','Freestyle','Female wrestling') THEN 'olympic'
  WHEN style='Beach Wrestling' THEN 'beach' WHEN style LIKE '%rappling%' THEN 'grappling' ELSE 'other' END""")
# ---- placements derived from Arena finals for divisions with no UWW placement list (e.g. veteran, grappling)
dsrc = c.execute("INSERT INTO source(kind,url,confirmed) VALUES('uww_arena_derived','https://uww.org/events',1)").lastrowid
nder = 0
for (div,) in c.execute("SELECT d.id FROM division d WHERE d.n_ranked=0 AND EXISTS(SELECT 1 FROM bout b WHERE b.division_id=d.id)").fetchall():
    ranks = {}
    for rd, a, b, ws in c.execute("SELECT round,athlete_a,athlete_b,winner_side FROM bout WHERE division_id=? AND round IN ('final','bronze')", (div,)).fetchall():
        if not ws or a is None or b is None: continue
        win, lose = (a, b) if ws == "a" else (b, a)
        if rd == "final": ranks[win] = 1; ranks[lose] = 2
        else: ranks.setdefault(win, 3); ranks.setdefault(lose, 5)
    for aid, rk in ranks.items():
        nat = c.execute("SELECT CASE WHEN athlete_a=? THEN a_nation ELSE b_nation END FROM bout WHERE division_id=? AND (athlete_a=? OR athlete_b=?) LIMIT 1", (aid, div, aid, aid)).fetchone()[0]
        c.execute("INSERT INTO placement(division_id,athlete_id,rank,nation,source_id,confirmed) VALUES(?,?,?,?,?,1)", (div, aid, rk, nat, dsrc)); nder += 1
    if ranks: c.execute("UPDATE division SET n_ranked=? WHERE id=?", (len(ranks), div))
stats["derived_placements"] = nder
# ---- canonical names per person: Arena sheets carry proper diacritics ("KRASZNAI Máté"); else best UWW alias
def split_arena(n):
    toks = n.split(); fam = [t for t in toks if (t.isupper() and len(t) > 1) or t in ("DE", "DA", "VAN", "MC")]
    giv = [t for t in toks if t not in fam]
    return " ".join(t.title() if t not in ("DE", "DA", "VAN") else t.lower() for t in fam), " ".join(giv)
cand = collections.defaultdict(collections.Counter)
for aid, n in c.execute("""SELECT athlete_a,a_name FROM bout WHERE athlete_a IS NOT NULL AND match_confidence IN ('high','medium')
                           UNION ALL SELECT athlete_b,b_name FROM bout WHERE athlete_b IS NOT NULL AND match_confidence IN ('high','medium')"""):
    f, g = split_arena(n)
    if f: cand[root(aid)][(f, g)] += 1
over = {}
ofn = os.path.join(os.path.dirname(os.path.abspath(__file__)), "canonical_names.csv")
if os.path.exists(ofn):
    import csv
    for r in csv.DictReader(open(ofn, encoding="utf-8")):
        if r.get("uww_spid"): over[r["uww_spid"]] = (r["family"], r["given"])
best_alias = {}
for aid, alias in c.execute("SELECT athlete_id, alias FROM athlete_alias"):
    p = root(aid); sc = sum(ord(ch) > 127 for ch in alias)
    if p not in best_alias or sc > best_alias[p][0]: best_alias[p] = (sc, alias)
for aid, spid, dn in c.execute("SELECT id,uww_spid,display_name FROM athlete").fetchall():
    p = root(aid)
    if spid in over: f, g = over[spid]; how = "override"
    elif cand.get(p):
        acc = [k for k in cand[p] if any(ord(ch) > 127 for ch in k[0] + k[1])]
        f, g = max(acc or cand[p], key=lambda k: cand[p][k]); how = "arena"
    else:
        base = best_alias.get(p, (0, dn))[1]; f, _, g = base.partition(","); f, g = f.strip(), g.strip(); how = "uww"
    c.execute("UPDATE athlete SET family_name=?, given_name=?, canonical_name=?, name_source=? WHERE id=?", (f, g, (g + " " + f).strip(), how, aid))
db.commit()
print("bouts", dict(stats))
for t in ["event", "division", "athlete", "placement", "identity_review", "bout"]:
    print(t, c.execute(f"SELECT count(*) FROM {t}").fetchone()[0])
