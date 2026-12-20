"""Final book kiolvasás (final_book.py kimenete) -> raw/uww_bouts-szerkezetű JSON évente, csak azokra a súlycsoportokra, amelyekhez az Arenán nincs mérkőzés.
Használat: fb_to_bouts.py FB_PARSED_JSON UWW_BOUTS_DIR OUT_DIR"""
import json, glob, os, re, sys, collections
fbp, bdir, odir = sys.argv[1:4]
FB = json.load(open(fbp))
# más formátumú final bookok (külön szál olvasói): raw/final_books/parsed_other.json, azonos szerkezet + súlycsoportonként "method"
fbo = os.path.join(os.path.dirname(os.path.abspath(fbp)), "parsed_other.json")
if os.path.exists(fbo):
    for nid, v in json.load(open(fbo)).items():
        ws = [dict(w, method=w.get("method") or "other") for w in v.get("weights", [])]
        if nid in FB and FB[nid].get("weights"):
            have_ = {(w["style_raw"].lower(), w["age_raw"].lower(), w["weight_raw"]) for w in FB[nid]["weights"]}
            ws = [w for w in ws if (w["style_raw"].lower(), w["age_raw"].lower(), w["weight_raw"]) not in have_]
            FB[nid]["weights"] = FB[nid]["weights"] + ws
        else: FB[nid] = dict(v, weights=ws)
SP = {"freestyle": "fs", "fs": "fs", "greco-roman": "gr", "gr": "gr", "women's wrestling": "ww", "female wrestling": "ww", "ww": "ww"}
AGE = [(r"veteran", "veterans"), (r"senior", "senior"), (r"u23", "u23"), (r"junior|u20", "junior"), (r"cadet|u17", "cadet"), (r"schoolboy|u15", "u15")]
EVAGE = {"Senior": "senior", "U23": "u23", "U20": "junior", "U17": "cadet", "U15": "u15", "Veterans": "veterans", "Veteran": "veterans"}
os.makedirs(odir, exist_ok=True)
# Arena-mérkőzések fordulócímkéje a final bookból (az Arena lap 1/8–1/2 fordulót is "Qualif."-ként adhat): nid -> "meccsszám|nemzetA|nemzetB" -> forduló
rounds = {}
for nid, p in FB.items():
    m = {}
    for w in p.get("weights", []):
        for b in w["bouts"]:
            if b.get("round"): m[f'{b["no"]}|{b["a_nat"]}|{b["b_nat"]}'] = b["round"]
    if m: rounds[nid] = m
json.dump(rounds, open(os.path.join(odir, "_arena_rounds.json"), "w"), ensure_ascii=False)
stats = collections.Counter(); skipped = []
for fn in sorted(glob.glob(os.path.join(bdir, "*.json"))):
    d = json.load(open(fn)); out = []
    for e in d["events"]:
        p = FB.get(str(e["nid"]))
        if not p or not p["weights"]: continue
        have = {(w["sport"], w["age"], str(w["weight"]).lstrip("+"), w.get("veteran_division") or "") for w in e["weights"] if w["bouts"]}
        evages = [EVAGE.get(a.strip()) for a in (e.get("ages") or "").split(",") if a.strip()]
        ws = []
        for i, w in enumerate(p["weights"]):
            sp = SP.get(w["style_raw"].lower())
            evst = {x.strip().lower() for x in (e.get("styles") or "").split(",") if x.strip()}
            if sp and evst and sp not in evst:  # ugyanaz a PDF több eseménynél (pl. strand + olimpiai): csak a saját fogásnem
                stats["skip_style_not_in_event"] += 1; continue
            if not sp: stats["skip_style"] += 1; skipped.append((e["nid"], e["title"], w["style_raw"], w["age_raw"], w["weight_raw"], "nem olimpiai fogásnem")); continue
            age = next((v for rx, v in AGE if re.search(rx, w["age_raw"].lower())), None)
            if not age and len(evages) == 1: age = evages[0]
            if not age: stats["skip_age"] += 1; skipped.append((e["nid"], e["title"], w["style_raw"], w["age_raw"], w["weight_raw"], "korosztály nem állapítható meg")); continue
            def junk(n): return bool(re.search(r"\d", n)) or sum(len(t) == 1 for t in n.split()) >= 2 or len(n) > 45
            nj = sum(junk(b["a"]) or junk(b["b"]) for b in w["bouts"])
            if nj:
                stats["skip_garbled_section"] += 1; stats["garbled_bouts"] += len(w["bouts"])
                skipped.append((e["nid"], e["title"], w["style_raw"], w["age_raw"], w["weight_raw"], f"hibás PDF-szövegréteg ({nj}/{len(w['bouts'])} sor olvashatatlan)")); continue
            m = re.match(r"\+?(\d+)", w["weight_raw"]); wt = m.group(1) if m else None
            vm = re.search(r"veterans?\s+([A-G])\b", w["age_raw"], re.I); vd = f"veterans-{vm.group(1).lower()}" if vm else ""
            if (sp, age, wt, vd) in have: stats["skip_have_arena"] += 1; continue
            ws.append(dict(uuid=f"fb:{e['nid']}:{i}", identifier=None, title=f"{w['style_raw']} {w['age_raw']} {w['weight_raw']}", sport=sp, age=age,
                           weight=wt, gender="female" if sp == "ww" else "male", veteran_division=vd or None, count_matches=len(w["bouts"]),
                           count_entries=None, bouts=w["bouts"], method=w.get("method") or "arena_template"))
            stats["weights"] += 1; stats["bouts"] += len(w["bouts"])
        if ws: out.append(dict(nid=e["nid"], title=e["title"], start=e["start"], end=e["end"], city=e["city"], country=e["country"], type=e["type"],
                               ages=e["ages"], styles=e["styles"], slug=e["slug"], results_pdf=e["results_pdf"], weights=ws))
    if out: json.dump(dict(year=d["year"], source="uww_final_book", events=out), open(os.path.join(odir, os.path.basename(fn)), "w"), ensure_ascii=False)
json.dump(skipped, open(os.path.join(odir, "_skipped.json"), "w"), ensure_ascii=False)
print(dict(stats))
