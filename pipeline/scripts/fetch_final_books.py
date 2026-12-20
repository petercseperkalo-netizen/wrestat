# Letölti a UWW events API final_book_url PDF-jeit (raw/uww_bouts/*.json results_pdf) azoknál az eseményeknél, ahol hiányzik mérkőzésadat.
import json, glob, os, sys, time, urllib.request
src, out = sys.argv[1], sys.argv[2]
UA = "wrestling-results-research/0.1 (non-commercial)"
todo = []
for f in sorted(glob.glob(os.path.join(src, "*.json"))):
    d = json.load(open(f))
    for e in d["events"]:
        if not e.get("results_pdf"): continue
        ws = e["weights"]
        if ws and all(w["bouts"] for w in ws) and "--all" not in sys.argv: continue
        todo.append((e["nid"], e["results_pdf"]))
print(len(todo), "targets", file=sys.stderr)
for nid, url in todo:
    fn = os.path.join(out, f"{nid}.pdf")
    if os.path.exists(fn) or os.path.exists(fn + ".err"): continue
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120)
        b = r.read()
        open(fn + ".tmp", "wb").write(b); os.replace(fn + ".tmp", fn)
        print(nid, len(b), url, file=sys.stderr, flush=True)
    except Exception as ex:
        open(fn + ".err", "w").write(f"{url}\n{ex}\n"); print("ERR", nid, url, ex, file=sys.stderr, flush=True)
    time.sleep(0.5)
