#!/bin/bash
# Weboldal építése egy KÉSZ adatbázisból (a mester DB-ből): export -> prep.js -> dist/. Az adatbázist nem módosítja.
# Használat: scripts/build_site.sh DB [WORK_DIR]
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); P=$ROOT/pipeline; S=$P/scripts
DB=$1; W=${2:-/tmp/wrestat-site}; mkdir -p "$W"; LOG=$W/site.log; : > "$LOG"
step(){ echo "== $(date -u +%H:%M:%S) $*" | tee -a "$LOG"; }
step "export (csak olvasás)"
rm -rf "$W/export"; mkdir -p "$W/export"; cp "$DB" "$W/ro.sqlite"
python3 -I $S/export_jsonl.py "$W/ro.sqlite" "$W/export" >> "$LOG" 2>&1
step "weboldal adatai"
D=$ROOT/dist; rm -rf "$D"; mkdir -p "$D"
cp -r $ROOT/site/static/. "$D/"; cp $P/rankings/rankings.js "$D/rankings.js"
python3 -I $ROOT/scripts/evmeta.py "$W/ro.sqlite" "$D/evmeta.json"
RANKINGS_JS=$P/rankings/rankings.js EXPORT_DIR="$W/export" OUT_DIR="$D" node --max-old-space-size=${NODE_MEM:-6000} $ROOT/site/prep.js | tee -a "$LOG"
rm -f "$D/evmeta.json"
step "számok egyezése (kártyák, listák, adatlapok, adatbázis)"
node --max-old-space-size=${NODE_MEM:-6000} $ROOT/scripts/test_consistency.mjs "$D" "$W/export" | tee -a "$LOG"
step "fotók ellenőrzése (azonosító ↔ név)"
python3 -I $ROOT/scripts/check_photos.py "$D" | tee -a "$LOG"
# beolvasztott rekord -> megmaradó versenyző, kétszer szereplő verseny -> megmaradó verseny: a régi webcímek átirányításához (build_seo.mjs használja fel és törli)
python3 -I - "$W/ro.sqlite" "$D/merged.json" <<'PY'
import json, sqlite3, sys
c = sqlite3.connect(sys.argv[1])
json.dump({"a": dict(c.execute("SELECT athlete_id, person_id FROM person_map WHERE athlete_id<>person_id")),
           "e": dict(c.execute("SELECT id, duplicate_of FROM event WHERE duplicate_of IS NOT NULL"))}, open(sys.argv[2], "w"))
PY
python3 -I $ROOT/scripts/live_config.py "$D/index.html" | tee -a "$LOG"
step "keresőbarát oldalak, oldaltérkép"
node $ROOT/scripts/build_seo.mjs "$D" | tee -a "$LOG"
node $ROOT/scripts/test_seo.mjs "$D" | tee -a "$LOG"
find "$D" -type f -size +24M -print | sed 's/^/TÚL NAGY FÁJL (Cloudflare limit 25 MiB): /' | tee -a "$LOG"
N=$(find "$D" -type f | wc -l); [ "$N" -le 19000 ] || { echo "TÚL SOK FÁJL: $N (Cloudflare ingyenes korlát: 20 000)" | tee -a "$LOG"; exit 1; }
echo "SITE OK $(find "$D" -type f | wc -l) fájl (korlát 20 000), összesen $(du -sh "$D" | cut -f1); legnagyobb: $(find "$D" -type f -printf '%s %P\n' | sort -rn | head -1 | awk '{printf "%s, %.1f MB (korlát 25 MiB)", $2, $1/1048576}')" | tee -a "$LOG"
