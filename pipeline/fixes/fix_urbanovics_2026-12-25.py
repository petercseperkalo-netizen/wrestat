#!/usr/bin/env python3
"""Urbanovics Miklós (3884) nevének visszajavítása. Peter 2026-12-25: „tévesen korrigáltam Ubrankovics-ra. Javítsd vissza”.
Ubrankovics Norbert másik versenyző, az ő neve nem változik. Használat: fix_urbanovics_2026-12-25.py DB"""
import datetime
import sqlite3
import sys

c = sqlite3.connect(sys.argv[1])
at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
assert c.execute("SELECT canonical_name FROM athlete WHERE id=3884").fetchone() == ("Miklós Ubrankovics",)
c.execute("UPDATE athlete SET canonical_name='Miklós Urbanovics',family_name='Urbanovics',given_name='Miklós' WHERE id=3884")
c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,'athlete',3884,'canonical_name','Miklós Ubrankovics','Miklós Urbanovics [Peter közlése, 2026-12-25]',NULL)", (at,))
c.commit()
print("kész", c.execute("PRAGMA integrity_check").fetchone())
