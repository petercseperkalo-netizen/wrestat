"""Stabil versenyzőazonosítók: a weboldal linkjei (#athlete-<id>) és a fotók a person_id-hez kötődnek.
A build_db az athlete.id-t beszúrási sorrendben osztja ki, így egy új (régebbi évre visszamenő) versenyző
eltolhatná az azonosítókat. Ez a lépés a build + wiki_supplement után, az apply_merges ELŐTT fut:
minden sportolót a stabil kulcsa (UWW spid, vagy nk:<name_key>|<nemzet>#<sorszám>) alapján a registry-ben
tárolt azonosítóra számoz át; új kulcs új (eddigi max + 1) azonosítót kap. A registry-t a repó tárolja.
Használat: stable_ids.py DB REGISTRY.json   (ha a registry nincs meg, a DB jelenlegi azonosítóiból jön létre)"""
import sys, os, json, sqlite3, collections, time

db, reg_fn = sys.argv[1], sys.argv[2]
c = sqlite3.connect(db)
c.execute("CREATE INDEX IF NOT EXISTS ix_an_ath ON athlete_nation(athlete_id)")  # a kulcs-lekérdezés (és az apply_merges) gyorsítása
rows = c.execute("SELECT a.id, a.uww_spid, a.name_key, (SELECT nation FROM athlete_nation n WHERE n.athlete_id=a.id ORDER BY date_from LIMIT 1) FROM athlete a ORDER BY a.id").fetchall()
seen = collections.Counter()
keys = {}
for aid, spid, nk, nat in rows:
    if spid:
        k = spid
    else:
        base = f"nk:{nk}|{nat or ''}"
        seen[base] += 1
        k = base if seen[base] == 1 else f"{base}#{seen[base]}"
    keys[aid] = k

if not os.path.exists(reg_fn):
    reg = {k: aid for aid, k in keys.items()}
    json.dump(reg, open(reg_fn, "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print("registry created", len(reg))
    sys.exit(0)

reg = json.load(open(reg_fn))
nxt = max(reg.values(), default=0) + 1
new = 0
m = {}
for aid, k in keys.items():
    if k not in reg:
        reg[k] = nxt; nxt += 1; new += 1
    m[aid] = reg[k]
changed = sum(1 for a, b in m.items() if a != b)
if changed:
    OFF = 10_000_000
    c.execute("PRAGMA foreign_keys=OFF")
    c.execute("CREATE TEMP TABLE idmap(old INTEGER PRIMARY KEY, new INTEGER)")
    c.executemany("INSERT INTO idmap VALUES(?,?)", [(a, b) for a, b in m.items() if a != b])
    upd = lambda t, col: c.execute(f"UPDATE {t} SET {col}=(SELECT new FROM idmap WHERE old={t}.{col})+{OFF} WHERE {col} IN (SELECT old FROM idmap)")
    for t, col in [("athlete", "id"), ("athlete_alias", "athlete_id"), ("athlete_nation", "athlete_id"), ("placement", "athlete_id"),
                   ("bout", "athlete_a"), ("bout", "athlete_b"), ("bout", "winner"), ("person_map", "athlete_id"), ("person_map", "person_id"),
                   ("identity_review", "athlete_a"), ("identity_review", "athlete_b")]:
        t0 = time.time(); upd(t, col)
        c.execute(f"UPDATE {t} SET {col}={col}-{OFF} WHERE {col}>={OFF}"); print(t, col, round(time.time() - t0, 1), flush=True)
    c.execute(f"UPDATE change_log SET row_id=(SELECT new FROM idmap WHERE old=change_log.row_id) WHERE tbl='athlete' AND row_id IN (SELECT old FROM idmap)")
c.commit()
json.dump(reg, open(reg_fn, "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
print("stable ids: athletes", len(m), "renumbered", changed, "new keys", new)
