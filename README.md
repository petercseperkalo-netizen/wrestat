# Wrestat – az újkori birkózás statisztikái, 1896 óta

Forrás és automatikus frissítés a **wrestat.com**-hoz.

- **Mester adatbázis:** `data/wrestling.sqlite.gz` (kiinduló állapot), később a `db-master` release asset. Ez az érték: soha nem épül újra. A heti futás csak a még nem tárolt versenyeket fűzi hozzá; régi adat változása csak javaslatként jelenik meg a jelentésben, és csak jóváhagyással kerülhet be.
- `pipeline/raw/` – nyers letöltések archívuma (a heti futás commitolja).
- `pipeline/scripts/` – az adatbázis eredeti építő szkriptjei (dokumentációként és a hozzáfűző lépés feldolgozásához; a mester adatbázist nem építik újra).
- `pipeline/state/athlete_ids.json` – állandó versenyzőazonosítók (linkek és fotók ehhez kötődnek).
- `site/` – a weboldal (`static/`) és az adatelőkészítő (`prep.js`).
- `worker/` – Cloudflare Worker: statikus oldal + kapcsolati űrlap + futás-értesítő; `worker/seo.mjs` a versenyzők és versenyek saját oldala a keresőknek (cím, leírás, tartalom).
- `scripts/build_seo.mjs` – kész kezdőlap/menüpontok, `_seo/` adatdarabok, `robots.txt`, oldaltérképek a `dist/`-be; `scripts/test_seo.mjs` ellenőrzi őket. Helyi próba: `npx wrangler dev`.
- `scripts/build_site.sh` – weboldal építése a mester adatbázisból; `scripts/fetch_new.sh` – heti letöltés; `scripts/deploy.sh` – telepítés.
- `.github/workflows/weekly.yml` – kézzel indítható (Actions → Run workflow): telepítés a mester adatbázisból, illetve (fetch) új versenyek hozzáfűzése. A heti ütemezés a hozzáfűző lépés jóváhagyásáig ki van kapcsolva.

Szükséges beállítások (Settings → Secrets and variables → Actions):
secrets: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `MAIL_TO`, `NOTIFY_TOKEN`, `TURNSTILE_SECRET`;
variables: `TURNSTILE_SITEKEY`, `CF_ANALYTICS_TOKEN`, `CUSTOM_DOMAIN` (=1, ha a wrestat.com be van kötve), `NOTIFY_URL` (opcionális).

## Számok egyezése (állandó teszt)

`scripts/test_consistency.mjs` minden építéskor lefut (`build_site.sh`). Minden versenyzőre ellenőrzi, hogy a rangsorkártya, a kártyáról nyíló lista, az adatlap mérlege és az adatbázis ugyanazt mutatja-e. Eltérésnél az építés leáll, és a korábbi oldal marad élesben. A mérkőzés kimenetelét egyetlen függvény dönti el (`rankings.js`: `outcome`), a listák szűrését egyetlen másik (`index.html`: `selB`).
