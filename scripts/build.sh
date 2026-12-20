#!/bin/bash
# Teljes építés a repóban tárolt nyers adatokból: adatbázis -> export -> weboldal (dist/).
# Használat: scripts/build.sh [WORK_DIR]   (alapértelmezés: /tmp/wrestat-work)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); P=$ROOT/pipeline; S=$P/scripts; RAW=$P/raw
W=${1:-/tmp/wrestat-work}; mkdir -p "$W"; LOG=$W/build.log; : > "$LOG"
step(){ echo "== $(date -u +%H:%M:%S) $*" | tee -a "$LOG"; }

step "adatbázis építése"
rm -f "$W/new.sqlite"
python3 -I $S/build_db.py $RAW/whatsmat "$W/new.sqlite" $RAW/uww_bouts $RAW/final_book_bouts >> "$LOG" 2>&1
step "Wikipédia-kiegészítés (megerősítetlen)"
python3 -I $S/wiki_supplement.py "$W/new.sqlite" $RAW/wikipedia/wiki_medals.json $RAW/wikipedia/wiki_og.json $RAW/wikipedia/wiki_bouts.json $RAW/manual >> "$LOG" 2>&1
step "stabil versenyzőazonosítók"
python3 -I $S/stable_ids.py "$W/new.sqlite" $P/state/athlete_ids.json | tee -a "$LOG"
step "jóváhagyott személy-összevonások"
python3 -I $S/apply_merges.py "$W/new.sqlite" $S/person_merges.csv | tee -a "$LOG"
step "export"
rm -rf "$W/export"; mkdir -p "$W/export"
python3 -I $S/export_jsonl.py "$W/new.sqlite" "$W/export" >> "$LOG" 2>&1

step "weboldal adatai"
D=$ROOT/dist; rm -rf "$D"; mkdir -p "$D"
cp -r $ROOT/site/static/. "$D/"
cp $P/rankings/rankings.js "$D/rankings.js"
python3 -I $ROOT/scripts/evmeta.py "$W/new.sqlite" "$D/evmeta.json"
RANKINGS_JS=$P/rankings/rankings.js EXPORT_DIR="$W/export" OUT_DIR="$D" node --max-old-space-size=${NODE_MEM:-6000} $ROOT/site/prep.js | tee -a "$LOG"
rm -f "$D/evmeta.json"
step "fotók ellenőrzése (azonosító ↔ név)"
python3 -I $ROOT/scripts/check_photos.py "$D" | tee -a "$LOG"
step "élő beállítások"
python3 -I $ROOT/scripts/live_config.py "$D/index.html"
find "$D" -type f -size +24M -print | sed 's/^/TÚL NAGY FÁJL (Cloudflare limit 25 MiB): /' | tee -a "$LOG"
echo "BUILD OK $(find "$D" -type f | wc -l) fájl, $(du -sh "$D" | cut -f1)" | tee -a "$LOG"
