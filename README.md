# Wrestat – az újkori birkózás statisztikái, 1896 óta

Forrás és automatikus frissítés a **wrestat.com**-hoz.

- `pipeline/raw/` – nyers adatok (UWW, final bookok, Wikipédia-kiegészítés). A heti futás frissíti és commitolja.
- `pipeline/scripts/` – adatbázis-építés (`build_db.py` → `wiki_supplement.py` → `stable_ids.py` → `apply_merges.py` → `export_jsonl.py`). Régi adatot csak UWW-forrás írhat felül.
- `pipeline/state/athlete_ids.json` – állandó versenyzőazonosítók (linkek és fotók ehhez kötődnek).
- `site/` – a weboldal (`static/`) és az adatelőkészítő (`prep.js`).
- `worker/` – Cloudflare Worker: statikus oldal + kapcsolati űrlap + futás-értesítő.
- `scripts/build.sh` – teljes építés `dist/`-be; `scripts/fetch_new.sh` – heti letöltés; `scripts/deploy.sh` – telepítés.
- `.github/workflows/weekly.yml` – hétfőnként 03:00 UTC: letöltés, építés, változásjelentés (`reports/`), telepítés, email-értesítő. Kézzel is indítható (Actions → Run workflow).

Szükséges beállítások (Settings → Secrets and variables → Actions):
secrets: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `MAIL_TO`, `NOTIFY_TOKEN`, `TURNSTILE_SECRET`;
variables: `TURNSTILE_SITEKEY`, `CF_ANALYTICS_TOKEN`, `CUSTOM_DOMAIN` (=1, ha a wrestat.com be van kötve), `NOTIFY_URL` (opcionális).
