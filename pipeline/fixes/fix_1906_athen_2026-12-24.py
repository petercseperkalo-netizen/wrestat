#!/usr/bin/env python3
"""Az 1906-os athéni játékok (event 15) átsorolása: olimpia (1) → egyéb nemzetközi (6). Peter, 2026-12-24: „sorold át”.
Az UWW eredménytára „Olympic Games” néven tartja nyilván (a név ezért marad), a NOB viszont nem ismeri el hivatalos olimpiának
(olympedia.org/editions/4: a Brundage-bizottság 1949-ben elutasította az elismerést). Használat: fix_1906_athen_2026-12-24.py DB"""
import sqlite3, sys, datetime
c = sqlite3.connect(sys.argv[1]); at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
assert c.execute("SELECT name, year, city, level FROM event WHERE id=15").fetchone() == ("Olympic Games", 1906, "Athens", 1)
c.execute("UPDATE event SET level=6 WHERE id=15")
c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'event',15,'level','1','6 [Peter 2026-12-24: a NOB nem ismeri el hivatalos olimpiának]',NULL)", (at,))
c.commit(); print("kész", c.execute("SELECT id,name,year,level FROM event WHERE id IN (7,15)").fetchall(), c.execute("PRAGMA integrity_check").fetchone())
