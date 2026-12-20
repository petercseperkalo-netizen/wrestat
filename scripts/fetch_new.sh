#!/bin/bash
# Heti letöltés: az aktuális és az előző év UWW-eredményei (whatsmat + Arena mérkőzések) és a hiányzó final book PDF-ek.
# Csak a pipeline/raw alatti fájlokat írja; régi adatot csak UWW-ből származó adat írhat felül (a build_db szabálya).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); S=$ROOT/pipeline/scripts; RAW=$ROOT/pipeline/raw
W=${1:-/tmp/wrestat-fetch}; mkdir -p $W/cache $W/bcache $W/wm $W/bo /tmp/fbpdf
Y=$(date -u +%Y); Y1=$((Y-1))
for y in $Y $Y1; do
  echo "== whatsmat $y"; python3 -I $S/whatsmat.py $W/cache $W/wm/$y.json $y
  echo "== mérkőzések $y"; python3 -I $S/uww_bouts.py $W/bcache $W/bo $y
  [ -s $W/wm/$y.json ] && [ -s $W/bo/$y.json ] || { echo "HIBA: üres letöltés ($y)"; exit 1; }
done
cp $W/wm/*.json $RAW/whatsmat/ && cp $W/bo/*.json $RAW/uww_bouts/
echo "== final book PDF-ek"
python3 -I $S/fetch_final_books.py $W/bo /tmp/fbpdf
python3 -I $S/final_book.py /tmp/fbpdf $RAW/final_books/parsed.json
python3 -I $S/fb_to_bouts.py $RAW/final_books/parsed.json $RAW/uww_bouts $RAW/final_book_bouts
echo "FETCH OK"
