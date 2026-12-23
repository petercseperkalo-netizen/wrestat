// Real-data checks of the bout cards against an independent count from the DB export.
// Run: node rankings.realdata.test.js [export_dir]   (default /mnt/project-files/wrestling-db/export/)
const fs = require("fs"), R = require("./rankings.js");
const EX = process.argv[2] || "/mnt/project-files/wrestling-db/export/";
const rd = (f) => fs.readFileSync(EX + f, "utf8").trim().split("\n").map(JSON.parse);
const P = rd("placements.jsonl"), B = rd("bouts.jsonl");
let fails = 0, passes = 0;
const check = (ok, msg) => { if (ok) passes++; else { fails++; console.log("FAIL", msg); } };

const catOf = (x) => { const c = R.categorize(x); return c ? c.list : null; };
for (const style of ["Greco-Roman", "Freestyle", "Female wrestling"]) for (const list of ["senior_world", "senior_other", "youth", "veteran"]) {
  const bs = B.filter((b) => b.style === style && catOf(b) === list), ps = P.filter((r) => r.style === style && catOf(r) === list);
  if (!bs.length) continue;
  const tag = `${style}/${list}`;
  const part = R.boutCards(bs, ["winRatio", "unbeatenStreak", "elo"], { status: true, placements: ps })[0];
  const min = R.BOUT_MINIMUMS[list];
  // independent count: every bout with a known outcome, both sides, deduplicated by bout_id
  const seen = new Set(), rec = new Map();
  for (const b of bs) {
    if (seen.has(b.bout_id)) continue; seen.add(b.bout_id); if (b.a_person === b.b_person) continue; // identity error: nobody can be credited
    const draw = b.winner == null && b.win_type === "TIE"; // both disqualified or both forfeited at 0-0 is not a draw
    if (b.winner !== "a" && b.winner !== "b" && !draw) continue;
    for (const [p, me] of [[b.a_person, "a"], [b.b_person, "b"]]) {
      if (!rec.has(p)) rec.set(p, { w: 0, l: 0, d: 0, list: [] });
      const r = rec.get(p); if (draw) r.d++; else if (b.winner === me) r.w++; else r.l++;
      r.list.push({ b, won: b.winner === me, lost: !draw && b.winner !== me });
    }
  }
  // 1) win ratio: every athlete with enough decided bouts is on the card, with exactly the counted bouts
  const wr = part.cards.winRatio, byId = new Map(wr.map((e) => [e.person_id, e]));
  const eligible = [...rec].filter(([, r]) => r.w + r.l >= min.minBouts);
  check(eligible.length === wr.length, `${tag} winRatio lists ${wr.length} athletes, ${eligible.length} have >= ${min.minBouts} decided bouts`);
  for (const [p, r] of eligible) { const e = byId.get(p); check(e && e.wins === r.w && e.losses === r.l, `${tag} winRatio ${p}: card ${e && e.wins}-${e && e.losses}, data ${r.w}-${r.l}`); }
  for (let i = 1; i < wr.length; i++) check(wr[i - 1].wins / (wr[i - 1].wins + wr[i - 1].losses) >= wr[i].wins / (wr[i].wins + wr[i].losses), `${tag} winRatio not ordered by real ratio at ${i}`);
  // 2) Elo: every athlete with enough bouts is rated
  const elig2 = [...rec].filter(([, r]) => r.w + r.l + r.d >= min.minEloBouts).length;
  check(part.cards.elo.length === elig2, `${tag} elo rates ${part.cards.elo.length}, ${elig2} have >= ${min.minEloBouts} bouts`);
  // 3) streak: no loss and no bout-less event of the athlete inside the reported streak; the value is reachable
  const gaps = new Map(); const withB = new Set(); for (const b of bs) { withB.add(b.a_person + "|" + b.event_id); withB.add(b.b_person + "|" + b.event_id); }
  for (const r of ps) if (!withB.has(r.person_id + "|" + r.event_id)) { if (!gaps.has(r.person_id)) gaps.set(r.person_id, []); gaps.get(r.person_id).push(r.date || String(r.year)); }
  for (const e of part.cards.unbeatenStreak.slice(0, 50)) {
    const r = rec.get(e.person_id), inside = r.list.filter((s) => s.b.date >= e.from && s.b.date <= e.to);
    check(inside.filter((s) => s.won).length >= e.value, `${tag} streak ${e.name}: ${e.value} wins claimed, ${inside.filter((s) => s.won).length} in range`);
    const g = (gaps.get(e.person_id) || []).filter((d) => d > e.from && d < e.to);
    check(!g.length, `${tag} streak ${e.name} runs across event(s) without bout data: ${g.join(",")}`);
    // losses inside the range are allowed only on the first or last day (other bouts of the same event)
    const midLoss = inside.filter((s) => s.lost && s.b.date > e.from && s.b.date < e.to);
    check(!midLoss.length, `${tag} streak ${e.name} has a loss inside ${e.from}..${e.to}`);
  }
  // 4) availability: a card is on only with a real ranking
  for (const [c, s] of Object.entries(part.status)) check(s.ok === (s.entries >= R.MIN_CARD_ENTRIES), `${tag} status ${c}`);
  // 5) every bout of every athlete is counted: per athlete, bouts in the export = wins + losses + draws (+ unknown outcome)
  const per = new Map(); for (const b of new Map(bs.map((x) => [x.bout_id, x])).values()) for (const p of [b.a_person, b.b_person]) per.set(p, (per.get(p) || 0) + 1);
  const unknown = new Map(); for (const b of new Map(bs.map((x) => [x.bout_id, x])).values()) if (b.a_person === b.b_person || (b.winner !== "a" && b.winner !== "b" && b.win_type !== "TIE")) for (const p of [b.a_person, b.b_person]) unknown.set(p, (unknown.get(p) || 0) + 1);
  let miss = 0; for (const [p, n] of per) { const r = rec.get(p) || { w: 0, l: 0, d: 0 }; if (r.w + r.l + r.d + (unknown.get(p) || 0) !== n) miss++; }
  check(!miss, `${tag}: ${miss} athletes have bouts that are not counted`);
  // 6) coverage gaps (reported, not failed): events since 2014 at world level where nobody has a bout in the export
  if (list !== "senior_other") {
    const evB = new Set(bs.map((b) => b.event_id)), gapsEv = new Map();
    for (const r of ps) if (r.year >= 2014 && !evB.has(r.event_id)) gapsEv.set(r.event_id, `${r.year} ${r.event_name}`);
    if (gapsEv.size) console.log(`INFO ${tag}: ${gapsEv.size} events since 2014 without any bout in the export: ${[...gapsEv.values()].slice(0, 8).join("; ")}${gapsEv.size > 8 ? " …" : ""}`);
  }
  if (style === "Female wrestling" && list === "veteran") check(!part.status.elo.ok && !part.status.winRatio.ok, "WW veteran: Elo/win ratio should be switched off (too few bouts)");
}
console.log(`${passes} passed, ${fails} failed`);
process.exit(fails ? 1 : 0);
