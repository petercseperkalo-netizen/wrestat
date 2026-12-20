#!/usr/bin/env python3
"""Compare old and new wrestling.sqlite; write change_log into NEW db and a markdown report.
Usage: diff_db.py OLD NEW REPORT_MD"""
import sys, sqlite3, time
old, new, rep = sys.argv[1:4]
q = """SELECT e.uww_wkid||'|'||COALESCE(d.uww_gkl,d.weight_label)||'|'||COALESCE(a.uww_spid,a.display_name), p.rank, a.display_name, e.name, e.date, d.weight_label
       FROM placement p JOIN athlete a ON a.id=p.athlete_id JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id"""
def load(db): return {r[0]: r[1:] for r in sqlite3.connect(db).execute(q)}
o, n = load(old), load(new)
added = [k for k in n if k not in o]; removed = [k for k in o if k not in n]
changed = [k for k in n if k in o and n[k][0] != o[k][0]]
c = sqlite3.connect(new); now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
for k in changed: c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,NULL,'rank',?,?,NULL)", (now, "placement:" + k, o[k][0], n[k][0]))
for k in removed: c.execute("INSERT INTO change_log(at,tbl,row_id,field,old,new,source_id) VALUES(?,?,NULL,'removed',?,NULL,NULL)", (now, "placement:" + k, str(o[k])))
c.commit()
ob = sqlite3.connect(old).execute("SELECT count(*) FROM bout").fetchone()[0]; nb = c.execute("SELECT count(*) FROM bout").fetchone()[0]
ev = sorted({(n[k][3], n[k][4]) for k in added}, key=lambda x: x[1], reverse=True)
with open(rep, "w", encoding="utf-8") as f:
    f.write(f"# Heti frissítés – {now[:10]}\n\n- Új helyezés: {len(added)}\n- Módosult helyezés (UWW felülírás): {len(changed)}\n- Eltűnt helyezés: {len(removed)}\n- Mérkőzések: {ob} → {nb} ({nb-ob:+d})\n\n")
    if ev: f.write("## Új eredményt hozó versenyek\n\n" + "\n".join(f"- {d} {nm}" for nm, d in ev[:60]) + "\n\n")
    if changed: f.write("## Módosult helyezések\n\n" + "\n".join(f"- {n[k][3]} {n[k][4]} {n[k][4] and n[k][5]}: {n[k][1]} {o[k][0]} → {n[k][0]}" for k in changed[:200]) + "\n")
print(f"added {len(added)} changed {len(changed)} removed {len(removed)} bouts {ob}->{nb}")
