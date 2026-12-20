"""Fotó-biztosíték: minden fotó a versenyző azonosítójához kötődik (img/ph/<id>.webp + photos.json).
Ha a friss data.json-ban az azonosítóhoz más név tartozik, mint amire a fotót jóváhagyták, a fotót levesszük
(rajz marad), és a futás jelzi. Így egy azonosító-csúszás sosem tesz rossz arcot egy versenyzőhöz."""
import sys, json, os, unicodedata
D = sys.argv[1]
norm = lambda s: unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace("-", " ").split()
A = json.load(open(os.path.join(D, "data.json")))["ath"]
fn = os.path.join(D, "img/ph/photos.json")
P = json.load(open(fn))
keep, drop = [], []
for p in P:
    a = A.get(str(p["id"]))
    if a and sorted(norm(a["n"])) == sorted(norm(p["name"])):
        keep.append(p)
    else:
        drop.append(p)
        for ext in ("webp", "jpg"):
            f = os.path.join(D, f"img/ph/{p['id']}.{ext}")
            if os.path.exists(f): os.remove(f)
json.dump(keep, open(fn, "w"), ensure_ascii=False)
print(f"fotók: {len(keep)} rendben, {len(drop)} levéve")
for p in drop:
    a = A.get(str(p["id"]))
    print(f"  FOTÓ LEVÉVE: {p['id']} jóváhagyott név: {p['name']} | most: {a['n'] if a else 'nincs ilyen versenyző'}")
