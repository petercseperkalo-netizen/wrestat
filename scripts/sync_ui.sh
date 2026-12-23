#!/bin/bash
# A UI-minta (project-files/wrestling-db/ui-proto) friss index.html-jének és képeinek átvétele a repóba (img/ph egészében cserélve).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); U=${1:-/mnt/project-files/wrestling-db/ui-proto}
rm -rf "$ROOT/site/static"; mkdir -p "$ROOT/site/static"
cp "$U/index.html" "$ROOT/site/static/"; cp -r "$U/img" "$ROOT/site/static/"; [ -f "$U/favicon.ico" ] && cp "$U/favicon.ico" "$ROOT/site/static/"; [ -d "$U/fun" ] && cp -r "$U/fun" "$ROOT/site/static/"
cp "$U/prep.js" /tmp/prep.ui.js
grep -o 'const VER="[^"]*"' "$ROOT/site/static/index.html"
