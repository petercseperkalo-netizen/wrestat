"""Esemény helyszínei (event_id -> [város, ország]) az aktuális adatbázisból; a prep.js olvassa."""
import sys, json, sqlite3
c = sqlite3.connect(sys.argv[1])
json.dump({str(i): [ci or "", co or ""] for i, ci, co in c.execute("SELECT id, city, country FROM event")}, open(sys.argv[2], "w"), ensure_ascii=False)
