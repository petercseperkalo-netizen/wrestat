#!/bin/bash
# Telepítés Cloudflare Workers-re (statikus oldal + /api). A wrangler.jsonc a sablonból készül; a címzett cím a MAIL_TO secretből jön.
# CUSTOM_DOMAIN=1 nélkül csak a wrestat.<fiók>.workers.dev címen él (a domain bekötése előtti próbához).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
: "${MAIL_TO:?MAIL_TO secret hiányzik}"
python3 -I - "$MAIL_TO" "${CUSTOM_DOMAIN:-0}" <<'P'
import sys, re, json
mail, custom = sys.argv[1], sys.argv[2] == "1"
s = open("wrangler.template.jsonc", encoding="utf-8").read()
s = "\n".join(l for l in s.split("\n") if not l.lstrip().startswith("//"))
cfg = json.loads(s.replace("__MAIL_TO__", mail))
if not custom: cfg.pop("routes", None)
json.dump(cfg, open("wrangler.jsonc", "w"), indent=2)
P
echo "CUSTOM_DOMAIN=${CUSTOM_DOMAIN:-<üres>}"; python3 -c "import json;c=json.load(open('wrangler.jsonc'));print('routes:',[r['pattern'] for r in c.get('routes',[])],'workers_dev:',c.get('workers_dev'))"
W="npx --no-install wrangler"
$W deploy
[ -n "${NOTIFY_TOKEN:-}" ] && printf '%s' "$NOTIFY_TOKEN" | $W secret put NOTIFY_TOKEN >/dev/null
[ -n "${TURNSTILE_SECRET:-}" ] && printf '%s' "$TURNSTILE_SECRET" | $W secret put TURNSTILE_SECRET >/dev/null
echo "DEPLOY OK"
