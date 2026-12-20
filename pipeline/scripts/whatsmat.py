#!/usr/bin/env python3
"""Pilot scraper for whatsmat.uww.org: year list -> events -> weight classes -> full placings.
Usage: whatsmat.py CACHE_DIR OUT_JSON YEAR [YEAR...]"""
import sys, os, re, json, time, hashlib, html, urllib.request
BASE = "https://whatsmat.uww.org/daten.php?"
cache, out = sys.argv[1], sys.argv[2]
years = [int(y) for y in sys.argv[3:]]
UA = {"User-Agent": "wrestling-results-research/0.1 (non-commercial)"}

def get(q):
    fn = os.path.join(cache, hashlib.md5(q.encode()).hexdigest() + ".html")
    if os.path.exists(fn):
        return open(fn, encoding="latin-1").read()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + q, headers=UA), timeout=60) as r:
                t = r.read().decode("latin-1")
            break
        except Exception as e:
            time.sleep(3 * (attempt + 1))
    else:
        raise RuntimeError("fail " + q)
    open(fn, "w", encoding="latin-1").write(t)
    time.sleep(0.35)
    return t

def cells(rowhtml):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ").strip()
            for c in re.findall(r"<td[^>]*>(.*?)</td>", rowhtml, re.S)]

def fix(s):  # page is utf-8 served as latin-1 in places; try repair
    try: return s.encode("latin-1").decode("utf-8")
    except Exception: return s

STYLE = {"GR": "Greco-Roman", "LL": "Freestyle", "LF": "Female wrestling", "BW": "Beach Wrestling",
         "GWG": "Grappling with Gi", "GNG": "NoGi-Grappling", "GCO": "Combat Grappling"}
NATIONAL = set(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "national_events.txt"), encoding="utf-8").read().split("\n")) - {""}
events = []
for y in years:
    t = get(f"suchart=year&fjahr={y}")
    for m in re.finditer(r"<tr id=(\w{32})[^>]*>(.*?)</tr>", t, re.S):
        c = [x for x in cells(m.group(2)) if x]
        if len(c) < 5: continue
        date, name, place, age, style = c[:5]
        if name in NATIONAL: continue
        pm = re.match(r"(.*?)\s*\((\w+)\)$", place)
        events.append(dict(wkid=m.group(1), date=date, name=fix(name), city=fix(pm.group(1) if pm else place),
                           cc=pm.group(2) if pm else "", age=age, style=STYLE.get(style, style), weights=[]))
print("events", len(events), file=sys.stderr)
for i, e in enumerate(events):
    t = get("wkid=" + e["wkid"])
    for gkl, label in re.findall(r"gkl=(\d+)'>([^<]+)</a>", t):
        w = get(f"wkid={e['wkid']}&gkl={gkl}")
        rows = []
        for r in re.finditer(r"<tr class=(?:hell|normal)>(.*?)</tr>", w, re.S):
            rh = r.group(1)
            sp = re.search(r"spid=(\w+)'>([^<]*)</a>", rh)
            if not sp: continue
            c = [x for x in cells(rh) if x]
            nat = re.search(r"alt=(\w+)", rh)
            rk = re.match(r"(\d+)", c[0])
            rows.append([int(rk.group(1)) if rk else c[0], sp.group(1), fix(html.unescape(sp.group(2)).strip()),
                         nat.group(1) if nat else "", fix(c[2]) if len(c) > 2 else ""])
        e["weights"].append(dict(gkl=int(gkl), label=re.sub(r"\s+", " ", label).strip(), rows=rows))
    if i % 20 == 0: print(i, e["date"], e["name"], len(e["weights"]), file=sys.stderr)
json.dump(dict(source="https://whatsmat.uww.org", fetched=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               years=years, events=events), open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("done", len(events), sum(len(e["weights"]) for e in events),
      sum(len(w["rows"]) for e in events for w in e["weights"]), file=sys.stderr)
