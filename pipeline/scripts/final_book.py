# UWW final book / complete results PDF -> mérkőzések súlycsoportonként (Arena "COMPLETE RESULTS" formátum).
# Használat: final_book.py PDF_DIR OUT_JSON   (PDF_DIR/<nid>.pdf)
import json, os, re, subprocess, sys, glob
LINE = re.compile(r"^(\d+)\s+([A-Z][A-Z0-9]{2}) - (.+?)\s+(\d+)\s+(\d+)\s+(\d?V[A-Z0-9]+|[A-Z0-9]{2,5})\s+(?:(\d+'\d+|Not specified|\d+:\d+)\s+)?(\d+)\s+(\d+)\s+([A-Z][A-Z0-9]{2}) - (.+?)\s*$")
STYLE = {"freestyle": "FS", "greco-roman": "GR", "women's wrestling": "WW", "female wrestling": "WW", "women": "WW", "wrestling": None}
SEC = re.compile(r"^\s*(.+?)\s+-\s+(?:(.+?)\s+-\s+)?([+-]?\d+(?:\.\d+)? ?kg|Open|Absolute)\s+-\s+Results\s*$", re.I)
RND = re.compile(r"^\s*(.+?) - ([A-Z]{2,4}) - ([+\d]+ ?kg)\s*$")
def clean(n):
    n = re.sub(r"[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff\u200e\u200f\u202a-\u202e]+", " ", n)   # arab/héber írás és irányjelek (a latin átírás marad)
    return re.sub(r"\s*\(\d+\)\s*$", "", re.sub(r"\s+", " ", n)).strip()
ROW = re.compile(r"^\s*(\d+)\s+(.*?)\s*(?<![\w-])(\d+)\s+(\d+)\s+(\d?V[A-Z0-9]+|[A-Z0-9]{2,5})\s+(?:(\d+'\d+|Not specified|\d+:\d+)\s+)?(\d+)\s+(\d+)(?:\s+(.*?))?\s*$")
NATS = re.compile(r"^[A-Z][A-Z0-9]{2} - ")
def parse_block(lines, i, mid, cur, rnd):
    """Egy mérkőzéstábla sorai; a több sorba tördelt neveket oszlop (bal/jobb) szerint rakja össze."""
    rows, pend, last, nfrag = [], {"L": [], "R": []}, None, 0
    while i < len(lines):
        raw = lines[i]; ln = raw.strip()
        if not ln:
            i += 1; continue
        if ln.startswith(("Match Wrestler", "Arena version")) or SEC.match(ln) or (RND.match(ln) and not ROW.match(lines[i])) or "COMPLETE RESULTS" in ln \
           or re.match(r"^\d{4}-\w{3}-\d", ln) or ln.startswith("* This") or re.search(r" - [^-]+ - [+\d.]+ ?kg\s*$", ln) \
           or re.search(r"\d{4}-\d{2}-\d{2}|Number of participants|RANKING|Signature|Rank Team|Weigh-in|Classification Points", ln):
            break
        m = ROW.match(raw)
        if m and m.group(1) and not NATS.match(ln):
            g = m.groups()
            left = " ".join(pend["L"] + ([g[1]] if g[1] else [])); right = " ".join(([g[8]] if g[8] else []) + pend["R"]) if not pend["R"] or not g[8] else " ".join(pend["R"] + [g[8]])
            last = dict(no=g[0], L=left, R=right, nums=g[2:8]); rows.append(last); pend = {"L": [], "R": []}; nfrag = 0
            i += 1; continue
        ln = re.sub(r"^(Not\s+specified|Not|specified)(\s+|$)", "", ln)
        if not ln: i += 1; continue
        nfrag = nfrag + 1 if rows or any(pend.values()) else nfrag
        if re.search(r"\d", ln) or nfrag > 4: break   # nem névtöredék: a tábla véget ért
        raw = raw[:len(raw) - len(raw.lstrip())] + " " * (len(raw.strip()) - len(ln)) + ln
        for mm in re.finditer(r"\S+(?: {1,2}\S+)*", raw):
            frag = mm.group(0); side = "R" if mm.start() >= mid else "L"
            if NATS.match(frag): pend[side].append(frag)
            elif pend[side]: pend[side][-1] += " " + frag
            elif last is not None: last[side] = (last[side] + " " + frag).strip()
        i += 1
    for r in rows:
        tp, cp, vic, tm, cp2, tp2 = r["nums"]
        line = f"{r['no']} {r['L']} {tp} {cp} {vic} {tm or ''} {cp2} {tp2} {r['R']}"
        m = LINE.match(re.sub(r"\s+", " ", line))
        if m:
            g = m.groups()
            cur["bouts"].append(dict(no=int(g[0]), round=rnd, a_nat=g[1], a=clean(g[2]), a_tp=int(g[3]), a_cp=int(g[4]), victory=g[5],
                                     time=g[6], b_cp=int(g[7]), b_tp=int(g[8]), b_nat=g[9], b=clean(g[10])))
        else: cur.setdefault("unparsed", []).append(line[:160])
    return i
def parse_text(txt):
    txt = txt.replace("Not\nspecified", "Not specified")
    lines = [l.rstrip() for l in txt.split("\n")]
    out, cur, rnd = [], None, None
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        s = SEC.match(ln)
        if s:
            cur = dict(style_raw=s.group(1), age_raw=(s.group(2) or "").strip(), weight_raw=s.group(3), bouts=[])
            out.append(cur); rnd = None; i += 1; continue
        r = RND.match(ln)
        if r and not ROW.match(lines[i]) and "Arena" not in ln:
            rnd = r.group(1).strip()
            if cur is None or (cur.get("code") and cur["code"] != (r.group(2), r.group(3))):
                if cur is None or cur["bouts"]:
                    cur = dict(style_raw=r.group(2), age_raw="", weight_raw=r.group(3), bouts=[]); out.append(cur)
            cur["code"] = (r.group(2), r.group(3))
            i += 1; continue
        if ln.startswith("Match Wrestler"):
            vpos = lines[i].find("Victory"); mid = vpos if vpos > 0 else 60
            i = parse_block(lines, i + 1, mid, cur, rnd) if cur is not None else i + 1
            continue
        i += 1
    # azonos súlycsoport-szakaszok (pl. Results + Final Ranking ismétlés) összevonása, dupla meccsszám kiszűrése
    res = []
    for w in out:
        if not w["bouts"]: continue
        w.pop("code", None)
        seen, bb = set(), []
        for b in w["bouts"]:
            k = (b["no"], b["a"], b["b"])
            if k in seen: continue
            seen.add(k); bb.append(b)
        w["bouts"] = bb; res.append(w)
    return res
def parse_pdf(path):
    txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=300).stdout
    return parse_text(txt), ("Arena version" in txt or "COMPLETE RESULTS" in txt), txt.count("\n")
if __name__ == "__main__":
    pdir, outfn = sys.argv[1], sys.argv[2]
    res = json.load(open(outfn)) if os.path.exists(outfn) else {}
    for f in sorted(glob.glob(os.path.join(pdir, "*.pdf"))):
        nid = os.path.basename(f)[:-4]
        if nid in res and res[nid].get("mtime") == os.path.getmtime(f): continue
        try:
            ws, arena, nl = parse_pdf(f)
            res[nid] = dict(mtime=os.path.getmtime(f), arena_format=arena, lines=nl, weights=ws)
        except Exception as ex:
            res[nid] = dict(mtime=os.path.getmtime(f), error=str(ex), weights=[])
        print(nid, len(res[nid]["weights"]), sum(len(w["bouts"]) for w in res[nid]["weights"]), file=sys.stderr, flush=True)
    json.dump(res, open(outfn + ".tmp", "w"), ensure_ascii=False); os.replace(outfn + ".tmp", outfn)
