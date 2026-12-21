"""Heti futás értesítője: a Worker /api/notify végpontja emailt küld a készítőnek (címzett csak a Workerben ismert)."""
import os, re, json, urllib.request
status = os.environ.get("STATUS", "?")
rep = open("/tmp/report.md", encoding="utf-8").read() if os.path.exists("/tmp/report.md") else ""
m = re.search(r"Új helyezés:\s*(\d+)", rep)
new = m.group(1) if m else "?"
ok = status == "success"
fo0 = os.environ.get("FETCH_OUTCOME", "")
kind = "heti frissítés" if fo0 else "telepítés (letöltés nélkül)"
subj = f"Wrestat {kind}: {'SIKERES' if ok else 'HIBA'}" + (f" – új helyezés: {new}" if fo0 else "")
fo = os.environ.get("FETCH_OUTCOME", "")
if fo == "failure":
    subj += " (az UWW-letöltés hibás volt, az oldal a változatlan adatbázisból épült)"
text = f"Állapot: {status}\nLetöltés: {fo or 'kihagyva'}\nFutás: {os.environ.get('RUN_URL', '')}\n\n{rep or 'Jelentés nem készült (a futás korábban megállt).'}\n"
url = os.environ.get("NOTIFY_URL") or "https://wrestat.com/api/notify"
tok = os.environ.get("NOTIFY_TOKEN", "")
if not tok:
    print("NOTIFY_TOKEN nincs beállítva, értesítő kihagyva"); raise SystemExit(0)
req = urllib.request.Request(url, data=json.dumps({"subject": subj, "text": text}).encode(), method="POST",
                             headers={"content-type": "application/json", "authorization": "Bearer " + tok, "user-agent": "wrestat-actions"})
try:
    print(urllib.request.urlopen(req, timeout=30).read().decode())
except Exception as e:
    print("értesítő hiba:", e)
