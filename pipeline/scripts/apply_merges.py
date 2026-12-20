"""Peter által jóváhagyott személy-összevonások alkalmazása a person_map-re, MINDEN betöltő lépés (build, wiki, final book) után.
person_merges.csv: key_a,key_b,note (régi fejléc: uww_spid_a,uww_spid_b,note). Kulcs: UWW spid (32 hex) vagy 'nk:<name_key>|<nemzet>' a UWW-azonosító nélküli (wiki/final book) sportolókra.
Használat: apply_merges.py DB [CSV]"""
import sys, os, csv, sqlite3, re, collections
db = sqlite3.connect(sys.argv[1]); c = db.cursor()
fn = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "person_merges.csv")
key = {}
for aid, spid, nk, nat in c.execute("SELECT a.id,a.uww_spid,a.name_key,(SELECT nation FROM athlete_nation n WHERE n.athlete_id=a.id ORDER BY date_from LIMIT 1) FROM athlete a"):
    k = spid if spid else f"nk:{nk}|{nat or ''}"
    key.setdefault(k, aid)
pm = dict(c.execute("SELECT a.id, COALESCE(m.person_id, a.id) FROM athlete a LEFT JOIN person_map m ON m.athlete_id=a.id"))
parent = {}
def root(x):
    while parent.get(x, x) != x: x = parent[x]
    return x
done = miss = refused = 0
members = collections.defaultdict(set)
for aid_, p_ in pm.items(): members[p_].add(aid_)
adiv = collections.defaultdict(set)
for d_, a_ in c.execute("SELECT division_id, athlete_id FROM placement UNION SELECT division_id, athlete_a FROM bout WHERE athlete_a IS NOT NULL UNION SELECT division_id, athlete_b FROM bout WHERE athlete_b IS NOT NULL"):
    adiv[a_].add(d_)
def divs_of(p):
    out = set()
    for a_ in members[p]: out |= adiv[a_]
    return out
for r in csv.reader(open(fn, encoding="utf-8")):
    if not r or r[0] in ("uww_spid_a", "key_a"): continue
    a, b = key.get(r[0]), key.get(r[1])
    if not a or not b: miss += 1; continue
    pa, pb = root(pm[a]), root(pm[b])
    if pa == pb: continue
    # két külön ember, ha ugyanabban a súlycsoportban mindketten szerepelnek (helyezés vagy mérkőzés) -> nem vonjuk össze
    if divs_of(pa) & divs_of(pb): refused += 1; c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (a, b, (r[2] if len(r) > 2 else "") + " | együtt szerepelnek egy súlycsoportban", "approved-but-refused")); continue
    lo, hi = min(pa, pb), max(pa, pb)
    parent[hi] = lo; done += 1; members[lo] |= members.pop(hi, set())
    c.execute("INSERT INTO identity_review VALUES(?,?,?,?)", (a, b, r[2] if len(r) > 2 else "", "approved-merge"))
upd = [(root(p), aid) for aid, p in pm.items() if root(p) != p]
c.executemany("INSERT OR REPLACE INTO person_map(athlete_id, person_id) VALUES(?,?)", [(aid, p) for p, aid in upd])
db.commit()
print("approved merges applied", done, "refused (co-occur)", refused, "athletes remapped", len(upd), "keys not found", miss)
