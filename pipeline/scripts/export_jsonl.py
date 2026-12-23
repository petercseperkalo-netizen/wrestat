#!/usr/bin/env python3
"""Export flat JSONL for the ranking engine. Usage: export_jsonl.py DB OUT_DIR"""
import sys, os, json, sqlite3
db, outd = sys.argv[1], sys.argv[2]
c = sqlite3.connect(db); c.row_factory = sqlite3.Row
os.makedirs(outd, exist_ok=True)
has_bd = c.execute("SELECT 1 FROM sqlite_master WHERE name='athlete_birth'").fetchone()
bd = "(SELECT birth_date FROM athlete_birth WHERE status='ok' AND athlete_id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=a.id),a.id))" if has_bd else "NULL"
hold = "EXISTS(SELECT 1 FROM athlete_birth_hold h WHERE h.event_id=e.id AND (h.athlete_id IS NULL OR h.athlete_id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=a.id),a.id)))" if has_bd else "0"
pid = lambda col: f"COALESCE((SELECT person_id FROM person_map WHERE athlete_id={col}),{col})"
q = f"""SELECT {pid('a.id')} person_id, COALESCE((SELECT canonical_name FROM athlete WHERE id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=a.id),a.id)),a.canonical_name) name, (SELECT family_name FROM athlete WHERE id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=a.id),a.id)) name_family, (SELECT given_name FROM athlete WHERE id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=a.id),a.id)) name_given, a.display_name uww_name, a.is_team, p.nation, e.id event_id, e.name event_name, e.year, e.date, e.style,
 e.age_group, e.style_group, e.level, e.continent, d.weight_label, d.weight_kg, p.rank, p.confirmed, d.n_entries, d.n_ranked, d.bouts_status,
 d.vet_cat, COALESCE(e.age_label, CASE e.age_group WHEN 'senior' THEN 'Senior' WHEN 'veteran' THEN 'Veteran' || COALESCE(' ' || d.vet_cat, '') ELSE upper(e.age_group) END) age_label, e.age_limit,
 CASE d.vet_cat WHEN 'A' THEN '35-40' WHEN 'B' THEN '41-45' WHEN 'C' THEN '46-50' WHEN 'D' THEN '51-55' WHEN 'E' THEN '56-60' WHEN 'F' THEN '61-65' WHEN 'G' THEN '66-70' END vet_age, e.age_raw, d.id division_id, a.birth_year, {bd} birth_date, {hold} age_hold, s.kind source
 FROM placement p JOIN athlete a ON a.id=p.athlete_id JOIN division d ON d.id=p.division_id JOIN event e ON e.id=d.event_id
 JOIN source s ON s.id=p.source_id WHERE e.duplicate_of IS NULL AND a.is_team=0 AND d.is_team=0 ORDER BY e.date, e.id, d.weight_kg, p.rank"""
n = 0
with open(os.path.join(outd, "placements.jsonl"), "w", encoding="utf-8") as f:
    for r in c.execute(q):
        f.write(json.dumps(dict(r), ensure_ascii=False) + "\n"); n += 1
q = f"""SELECT e.id event_id, e.name event_name, e.date, e.style, e.style_group, e.age_group, d.vet_cat, COALESCE(e.age_label, CASE e.age_group WHEN 'senior' THEN 'Senior' WHEN 'veteran' THEN 'Veteran' || COALESCE(' ' || d.vet_cat, '') ELSE upper(e.age_group) END) age_label, e.age_limit,
 CASE d.vet_cat WHEN 'A' THEN '35-40' WHEN 'B' THEN '41-45' WHEN 'C' THEN '46-50' WHEN 'D' THEN '51-55' WHEN 'E' THEN '56-60' WHEN 'F' THEN '61-65' WHEN 'G' THEN '66-70' END vet_age, e.age_raw, d.id division_id, e.level, d.weight_label, d.weight_kg, b.round,
 CASE WHEN b.athlete_a IS NULL THEN NULL ELSE {pid('b.athlete_a')} END a_person,
 CASE WHEN b.athlete_b IS NULL THEN NULL ELSE {pid('b.athlete_b')} END b_person,
 (SELECT canonical_name FROM athlete WHERE id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=b.athlete_a),b.athlete_a)) a_name,
 (SELECT canonical_name FROM athlete WHERE id=COALESCE((SELECT person_id FROM person_map WHERE athlete_id=b.athlete_b),b.athlete_b)) b_name,
 b.a_name a_sheet_name, b.b_name b_sheet_name, b.a_nation, b.b_nation, b.winner_side winner, b.score_a a_pts, b.score_b b_pts, b.cp_a a_cp, b.cp_b b_cp,
 b.victory_type win_type, b.victory_raw win_type_raw, b.victory_desc win_type_desc, b.duration, b.duration_s, b.judges, b.a_bad, b.b_bad, b.a_bad_total, b.b_bad_total, b.result_raw, b.a_periods, b.b_periods, b.match_confidence, b.id bout_id, b.match_no, b.confirmed, (SELECT kind FROM source WHERE id=b.source_id) source
 FROM bout b JOIN division d ON d.id=b.division_id JOIN event e ON e.id=d.event_id ORDER BY e.date, d.weight_kg, b.id"""
import re
ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8}
def stage(rd):
    """round -> (stage, pool, round_no). stage: final, bronze, sf, qf, r16, r32, r64, qualif, repechage, pool, round, classification, playoff, other."""
    if not rd: return None, None, None
    x = re.sub(r"(january|february|march|april|may|june|july|august|september|october|november|december)\s*\d+$", "", rd.lower()).strip()
    m = re.match(r"^([a-z]) \| (?:round (\d+)|pool$)", x)   # "a | pool": csoportmérkőzés, a forduló nem ismert
    if m: return "pool", m.group(1).upper(), int(m.group(2)) if m.group(2) else None
    m = re.match(r"^(?:round|pool round) (\d+)(?: \d+)?$", x) or re.match(r"^(\d+)(?:st|nd|rd|th) round$", x)
    if m: return "round", None, int(m.group(1))
    m = re.match(r"^(\w+) round$", x)
    if m and m.group(1) in ORD: return "round", None, ORD[m.group(1)]
    for rx, v in ((r"^(final|finals|gold|gold medal match|final 1-2)$", "final"), (r"^(bronze|bronze medal match|final 3-4|final 3-5)$", "bronze"),
                  (r"^(sf|semifinals?|1/2 finals?)$", "sf"), (r"^(qf|quarterfinals?|1/4 finals?)$", "qf"), (r"^(r16|round of 16|1/8 finals?)$", "r16"),
                  (r"^(r32|round of 32|1/16 finals?)$", "r32"), (r"^(round of 64|1/32 finals?)$", "r64"), (r"^(qualif|qualifications?)$", "qualif"),
                  (r"^repechage", "repechage"), (r"^classification|^qualification \d", "classification"), (r"playoff", "playoff"), (r"^final round$", "round")):
        if re.search(rx, x): return v, None, None
    return "other", None, None
m = 0
with open(os.path.join(outd, "bouts.jsonl"), "w", encoding="utf-8") as f:
    for r in c.execute(q):
        r = dict(r); r["stage"], r["pool"], r["round_no"] = stage(r["round"])
        f.write(json.dumps(r, ensure_ascii=False) + "\n"); m += 1
print("placements", n, "bouts", m)
