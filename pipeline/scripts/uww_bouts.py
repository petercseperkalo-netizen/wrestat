#!/usr/bin/env python3
"""Collect UWW Arena bout results (2016-). Usage: uww_bouts.py CACHE_DIR OUT_DIR YEAR [YEAR...]
For each event of the year (cms.uww.org/api/events) -> slug -> uww.org event page (sub_events) -> per weight results.pdf -> bouts."""
import sys, os, re, json, time, hashlib, urllib.request, urllib.error, io
import pypdf
cache, outdir = sys.argv[1], sys.argv[2]
years = sys.argv[3:]
UA = {"User-Agent": "wrestling-results-research/0.1 (non-commercial)"}

def fetch(url, binary=False, follow=True):
    fn = os.path.join(cache, hashlib.md5(url.encode()).hexdigest() + (".bin" if binary else ".txt"))
    if os.path.exists(fn):
        b = open(fn, "rb").read(); return b if binary else b.decode("utf-8", "replace")
    req = urllib.request.Request(url, headers=UA)
    for att in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                b = r.read(); final = r.geturl()
            break
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 410): b = b""; final = url; break
            time.sleep(4 * (att + 1))
        except Exception:
            time.sleep(4 * (att + 1))
    else:
        return None
    if not binary and final != url: b = ("REDIRECT " + final).encode() if not b else b
    open(fn, "wb").write(b); time.sleep(0.4)
    return b if binary else b.decode("utf-8", "replace")

def slug_of(nid):
    fn = os.path.join(cache, f"slug_{nid}")
    if os.path.exists(fn): return open(fn).read()
    req = urllib.request.Request(f"https://cms.uww.org/node/{nid}", headers=UA, method="HEAD")
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    op = urllib.request.build_opener(NoRedir)
    try:
        op.open(req, timeout=60); s = ""
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "") if e.code in (301, 302) else ""
        m = re.search(r"/event/([^/?#]+)", loc); s = m.group(1) if m else ""
    except Exception:
        return ""
    open(fn, "w").write(s); time.sleep(0.3); return s

LINE = re.compile(r"^(\d+)\s+([A-Z]{3}) - (.+?)\s+(\d+)\s+(\d+)\s+(\d?V[A-Z0-9]+|[A-Z]{2,4})\s+(\d+'\d+|Not specified|\S+)\s+(\d+)\s+(\d+)\s+([A-Z]{3}) - (.+?)\s*$")
def clean(n): return re.sub(r"\s*\(\d+\)\s*$", "", n).strip()
def parse_pdf(b):
    txt = "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(b)).pages)
    txt = txt.replace("Not\nspecified", "Not specified")
    bouts, rnd, lines = [], None, []
    for ln in txt.split("\n"):
        ln = ln.strip()
        if lines and ln and not re.match(r"^\d+\s+[A-Z]{3} - ", ln) and not re.search(r" - [A-Z]{2,4} - [\d+]+ ?kg$", ln) \
           and not ln.startswith(("Match Wrestler", "Arena version")) and not re.match(r"^\d{4}-\w{3}-\d", ln) \
           and re.match(r"^\d+\s+[A-Z]{3} - ", lines[-1]):
            lines[-1] += " " + ln; continue
        lines.append(ln)
    for ln in lines:
        h = re.match(r"^(.+?) - [A-Z]{2,4} - [\d+]+ ?kg$", ln)
        if h and not re.match(r"^\d+\s+[A-Z][A-Z0-9]{2} - ", ln): rnd = h.group(1); continue
        m = LINE.match(ln)
        if m:
            g = m.groups()
            bouts.append(dict(no=int(g[0]), round=rnd, a_nat=g[1], a=clean(g[2]), a_tp=int(g[3]), a_cp=int(g[4]), victory=g[5],
                              time=g[6], b_cp=int(g[7]), b_tp=int(g[8]), b_nat=g[9], b=clean(g[10])))
    return bouts

for y in years:
    outfn = os.path.join(outdir, f"{y}.json")
    if os.path.exists(outfn): continue
    evs, page = [], 0
    while True:
        t = fetch(f"https://cms.uww.org/api/events?year={y}&page={page}")
        r = json.loads(t)["results"] if t else []
        if not r: break
        evs += r; page += 1
    out = []
    for e in evs:
        slug = slug_of(e["nid"])
        rec = dict(nid=e["nid"], title=e["title"], start=e["start_date"], end=e["end_date"].strip(), city=e["city"], country=e["country"],
                   type=e["event_type"], ages=e["ages"], styles=e["styles"], slug=slug, results_pdf=e.get("final_book_url"), weights=[])
        if slug:
            h = fetch(f"https://uww.org/events/{slug}")
            if h:
                h = h.replace('\\"', '"')
                for m in re.finditer(r'"type":"arena:sport-event-weight-category","id":"([0-9a-f-]{36})","weight_category":\{([^{}]*)\}(.{0,400}?)"count_matches":(\d+)', h):
                    wc = dict(re.findall(r'"(\w+)":"?([^",]*)"?', m.group(2)))
                    w = dict(uuid=m.group(1), identifier=wc.get("identifier"), title=wc.get("title"), sport=wc.get("sport"),
                             age=wc.get("age"), weight=wc.get("weight"), gender=wc.get("gender"), veteran_division=wc.get("veteran_division"), count_matches=int(m.group(4)), bouts=[],
                             count_entries=int(re.search(r'"count_entries":(\d+)', m.group(3)).group(1)) if re.search(r'"count_entries":(\d+)', m.group(3)) else None)
                    if any(x["uuid"] == w["uuid"] for x in rec["weights"]): continue
                    if w["count_matches"] > 0:
                        b = fetch(f"https://cms.uww.org/arena/weight-category/{w['uuid']}/results.pdf", binary=True)
                        if b and b[:4] == b"%PDF":
                            try: w["bouts"] = parse_pdf(b)
                            except Exception as ex: w["error"] = str(ex)
                    rec["weights"].append(w)
        out.append(rec)
        print(y, e["title"], len(rec["weights"]), sum(len(w["bouts"]) for w in rec["weights"]), file=sys.stderr, flush=True)
    json.dump(dict(year=y, fetched=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), events=out),
              open(outfn + ".tmp", "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(outfn + ".tmp", outfn)
