#!/bin/bash
# A UI-minta (project-files/wrestling-db/ui-proto) friss index.html-jének és képeinek átvétele a repóba (img/ph egészében cserélve).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); U=${1:-/mnt/project-files/wrestling-db/ui-proto}
rm -rf "$ROOT/site/static"; mkdir -p "$ROOT/site/static"
cp "$U/index.html" "$ROOT/site/static/"; cp -r "$U/img" "$ROOT/site/static/"; [ -f "$U/favicon.ico" ] && cp "$U/favicon.ico" "$ROOT/site/static/"; [ -d "$U/fun" ] && cp -r "$U/fun" "$ROOT/site/static/"
cp "$U/prep.js" /tmp/prep.ui.js
grep -o 'const VER="[^"]*"' "$ROOT/site/static/index.html"

# Peter döntéséig megtartandó fotók (keep/ph): visszateszi őket, ha a ui-protóból kimaradtak
if [ -f "$ROOT/keep/ph/entries.json" ]; then
  python3 - "$ROOT" <<'PY'
import json,sys,shutil,glob,os
root=sys.argv[1];pj=f"{root}/site/static/img/ph/photos.json"
d=json.load(open(pj));have={x['key'] for x in d}
for x in json.load(open(f"{root}/keep/ph/entries.json")):
    if x['key'] in have: continue
    for f in glob.glob(f"{root}/keep/ph/{x['key']}.*"): shutil.copy(f,f"{root}/site/static/img/ph/")
    d.append(x); print("megtartva:",x['key'],x['name'])
json.dump(d,open(pj,'w'),ensure_ascii=False,indent=1)
PY
fi
# meglévő fotó felülírása csak Peter jelzésére: keep/ph/override fájljai mindig visszakerülnek
[ -d "$ROOT/keep/ph/override" ] && cp "$ROOT"/keep/ph/override/* "$ROOT/site/static/img/ph/" 2>/dev/null || true
