"""Élő oldal beállításai az index.html-be: window.WRESTAT (űrlap élesítése, Turnstile site key) és Cloudflare Web Analytics.
Környezeti változók: TURNSTILE_SITEKEY, CF_ANALYTICS_TOKEN (mindkettő nyilvános érték, nem titok)."""
import sys, os, json
fn = sys.argv[1]
s = open(fn, encoding="utf-8").read()
cfg = {"paths": True, "live": bool(os.environ.get("TURNSTILE_SITEKEY")), "turnstile": os.environ.get("TURNSTILE_SITEKEY", "")}
tag = f"<script>window.WRESTAT={json.dumps(cfg)}</script>"
if cfg["live"]:
    tag += "<style>.proto{display:none!important}</style>"  # a minta design-választó sávja az élő oldalon nem látszik
tok = os.environ.get("CF_ANALYTICS_TOKEN", "")
if tok:
    tag += f"<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" data-cf-beacon='{json.dumps({'token': tok})}'></script>"
assert s.count("</head>") == 1
s = s.replace("</head>", tag + "</head>")
open(fn, "w", encoding="utf-8").write(s)
print("élő beállítás:", cfg, "analytics:", bool(tok))
