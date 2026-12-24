// Run: node rankings.test.js
const assert = require("assert");
const R = require("./rankings.js");

let ev = 0;
function res(person, name, nation, year, level, event_name, rank, extra) {
  return { person_id: person, name, nation, event_id: "E" + ++ev, event_name, year, date: `${year}-06-01`, style: "Greco-Roman",
           age_group: "senior", level, weight_label: "130", rank, confirmed: 1, ...(extra || {}) };
}
function many(n, f) { return Array.from({ length: n }, (_, i) => f(i)); }

// Karelin from the CSV counts: Oly 3G 1S, Worlds 9G, Europeans 12G
const karelin = [
  ...many(3, (i) => res("K", "Karelin", "RUS", 1988 + 4 * i, 1, "Olympic Games", 1)),
  res("K", "Karelin", "RUS", 2000, 1, "Olympic Games", 2),
  ...many(9, (i) => res("K", "Karelin", "RUS", 1989 + i, 2, "World Championship", 1)),
  ...many(12, (i) => res("K", "Karelin", "RUS", 1987 + i, 3, "European Championship", 1, { continent: "EUR" })),
];
// Lőrincz Tamás: Oly G1 S1, Worlds G1 S2 B1, EB G4 S1 B3  -> 48.0 in the proposal
const lorincz = [
  res("L", "Lőrincz Tamás", "HUN", 2021, 1, "Olympic Games", 1), res("L", "Lőrincz Tamás", "HUN", 2012, 1, "Olympic Games", 2),
  res("L", "Lőrincz Tamás", "HUN", 2019, 2, "World Championship", 1), res("L", "Lőrincz Tamás", "HUN", 2017, 2, "World Championship", 2),
  res("L", "Lőrincz Tamás", "HUN", 2018, 2, "World Championship", 2), res("L", "Lőrincz Tamás", "HUN", 2014, 2, "World Championship", 3),
  ...[2006, 2013, 2014, 2021].map((y) => res("L", "Lőrincz Tamás", "HUN", y, 3, "European Championship", 1)),
  res("L", "Lőrincz Tamás", "HUN", 2011, 3, "European Championship", 2),
  ...[2008, 2009, 2010].map((y) => res("L", "Lőrincz Tamás", "HUN", y, 3, "European Championship", 3)),
];

// 1) proposal numbers reproduce
{
  const sc = R.scoreRows([...karelin, ...lorincz]);
  assert.strictEqual(sc[0].name, "Karelin"); assert.strictEqual(sc[0].points, 123);
  assert.strictEqual(sc.find((x) => x.person_id === "L").points, 48);
}

// 2) youth, veteran and "other" results never enter the senior world list
{
  const junk = [
    ...many(30, (i) => res("J", "Junior Hero", "XXX", 2000 + i, 2, "World Championship", 1, { age_group: "u20" })),
    ...many(30, (i) => res("V", "Veteran Hero", "XXX", 2000 + i, 2, "World Championship Veterans", 1, { age_group: "veteran", vet_cat: "C" })),
    ...many(60, (i) => res("O", "Ranking Hero", "XXX", 2000 + (i % 15), 5, "Ranking Series", 1)),
    ...many(10, (i) => res("K", "Karelin", "RUS", 1990 + i, 6, "Golden Grand Prix Ivan Yarygin", 1)),
  ];
  const boards = R.leaderboards([...karelin, ...lorincz, ...junk]);
  const sw = boards.find((b) => b.list === "senior_world");
  assert.deepStrictEqual(sw.entries.map((e) => e.person_id), ["K", "L"]);
  assert.strictEqual(sw.entries[0].points, 123);
  assert.deepStrictEqual(boards.map((b) => b.key), ["senior_world:senior", "senior_other:senior", "youth:youth", "veteran:veteran"]);
  // Ranking series: 60 wins x 2 pts, own list only
  assert.strictEqual(boards.find((b) => b.list === "senior_other").entries[0].person_id, "O");
  // Even with absurd custom weights, other lists stay out of the senior world list
  const cfg = { pts: { rankingSeries: [15, 15, 15], otherIntl: [15, 15, 15], world: [15, 15, 15] } };
  const sw2 = R.leaderboards([...karelin, ...junk], cfg).find((b) => b.list === "senior_world");
  assert.deepStrictEqual(sw2.entries.map((e) => e.person_id), ["K"]);
  assert.strictEqual(sw2.custom, true);
}

// 3) advanced panel: hierarchy enforced, custom flag, URL round trip
{
  const { config, fixes } = R.normalizeConfig({ pts: { world: [12, 4, 2.5], continental: [9, 9, 9], rankingSeries: [5, 1, 1] } });
  assert.deepStrictEqual(config.pts.world, [10, 4, 2.5]);          // world gold capped at Olympic gold
  assert.deepStrictEqual(config.pts.continental, [9, 4, 2.5]);     // silver/bronze <= gold and <= world
  assert.deepStrictEqual(config.pts.rankingSeries, [3, 1, 1]);     // RS <= continental games
  assert.ok(fixes.length >= 3);
  assert.strictEqual(R.isCustom(), false);
  assert.strictEqual(R.isCustom(config), true);
  const enc = R.encodeConfig(config);
  assert.deepStrictEqual(R.decodeConfig(enc), config);
  assert.strictEqual(R.encodeConfig(R.DEFAULT_CONFIG), "");
  assert.ok(R.describeCustom(config, "hu").some((s) => s.startsWith("Világbajnokság: 10")));
  // garbage in URL -> default
  assert.strictEqual(R.isCustom(R.decodeConfig("@@@")), false);
}

// 4) continent strength and decay
{
  const pan = many(6, (i) => res("P", "Pan Guy", "CUB", 2000 + i, 3, "Pan American Championship", 1, { continent: "AME" }));
  const sc = R.scoreRows(pan);
  // 4 x 3 + 2 x 1.5, times GR PAN 0.5
  assert.strictEqual(sc[0].points, 7.5);
  const fs = R.scoreRows(pan.map((r) => ({ ...r, style: "Freestyle" })));
  assert.strictEqual(fs[0].points, 12);   // FS PAN 0.8
}

// 5) competition cards
{
  const rows = [...karelin, ...lorincz, res("X", "Fourth Man", "SWE", 2000, 2, "World Championship", 4), res("X", "Fourth Man", "SWE", 2001, 1, "Olympic Games", 5)];
  const out = R.competitionCards(rows, null, Object.keys(R.COMP_CARDS), { refYear: 2021 });
  const c = out[0].cards;
  assert.strictEqual(c.medalTable[0].g, 24);
  assert.strictEqual(c.worldTitles[0].value, 9);
  assert.strictEqual(c.titleStreak[0].name, "Karelin"); assert.strictEqual(c.titleStreak[0].value, 12);
  assert.strictEqual(c.eternalFourth[0].name, "Fourth Man");
  assert.strictEqual(c.nations[0].nation, "RUS");
  assert.strictEqual(c.currentForm[0].name, "Lőrincz Tamás");
  assert.strictEqual(c.olympicLegends[0].points, 36);
  assert.ok(c.dominance.length === 2);
}

// 6) bout cards + coverage
{
  const b = (i, a, bb, w, ap, bp, extra) => ({ event_id: "B" + Math.floor(i / 5), date: `2017-01-${String(1 + i).padStart(2, "0")}`, order: i, style: "Greco-Roman",
    age_group: "senior", level: 2, weight_label: "130", a_person: a, b_person: bb, a_name: a, b_name: bb, winner: w, a_pts: ap, b_pts: bp, ...(extra || {}) });
  const bouts = [];
  for (let i = 0; i < 25; i++) bouts.push(b(i, "A", "Z" + (i % 4), "a", 5, i % 3 ? 1 : 0, { win_type: i % 5 ? "VPO" : "VFA", round: i % 5 === 4 ? "final" : "qf", duration_s: 60 + i }));
  bouts.push(b(25, "A", "Z1", "b", 0, 3));
  bouts.push(b(26, "A", "Z1", "a", 4, 1));
  const out = R.boutCards(bouts, Object.keys(R.BOUT_CARDS), { minBouts: 20, minAvgBouts: 10, minEloBouts: 5, minFinals: 5 })[0].cards;
  assert.strictEqual(out.unbeatenStreak[0].value, 25);
  assert.strictEqual(out.winRatio[0].wins, 26);
  assert.strictEqual(out.winRatio[0].value, 96.3);              // real ratio in percent (26/27), no Wilson
  assert.strictEqual(out.winRatio[0].bouts, 27);
  assert.strictEqual(out.elo[0].person_id, "A");
  assert.strictEqual(out.finalsKing[0].finals, 5);
  assert.strictEqual(out.fastestWins[0].value, 60);
  assert.strictEqual(out.rivalries[0].name, "A – Z1");
  const pl = [res("A", "A", "X", 2017, 2, "World Championship", 1, { event_id: "B0" }), res("A", "A", "X", 2017, 2, "World Championship", 1, { event_id: "NOBOUTS", date: "2017-01-03" })];
  const cov = R.boutCoverage(pl, bouts);
  assert.strictEqual(cov.events, 2); assert.strictEqual(cov.eventsWithBouts, 1); assert.strictEqual(cov.eventShare, 0.5);
  // streak (Peter, 2026-12-25): ends at a loss or at an event entered but not won; a won event with missing bouts does not end it
  const streak = (pls) => R.boutCards(bouts, ["unbeatenStreak"], { placements: pls })[0].cards.unbeatenStreak[0];
  const at = (ev, rank, date) => res("A", "A", "X", 2017, 2, "World Championship", rank, { event_id: ev, ...(date ? { date } : {}) });
  assert.strictEqual(streak(pl).value, 25);                                              // NOBOUTS was won
  assert.strictEqual(streak([at("B0", 1), at("NOBOUTS", 2, "2017-01-03")]).value, 22);   // entered, not won, no bouts: cut at its date
  assert.strictEqual(streak([at("B0", 2)]).value, 20);                                   // not won, loss not recorded: cut after its last bout
  assert.strictEqual(streak([at("B0", 2)]).gapCuts, 1);
}

// 7) field size only when n_entries present, clamped to 0.9..1.1
{
  const rows = [res("F", "Big Field", "X", 2018, 2, "World Championship", 1, { n_entries: 64 }), res("G", "Small Field", "Y", 2019, 2, "World Championship", 1, { n_entries: 4 })];
  const sc = R.scoreRows(rows, { fieldSize: true });
  assert.strictEqual(sc[0].points, 7.7); assert.strictEqual(sc[1].points, 6.3);
  assert.strictEqual(R.scoreRows(rows)[0].points, 7);
}

// 8) youth: one list, age factor inside; cross-age; drill-down; athlete page
{
  const rows = [
    res("Y1", "U23 Champ", "HUN", 2019, 2, "World Championship", 1, { age_group: "u23" }),
    res("Y2", "Cadet Champ", "HUN", 2019, 2, "World Championship", 1, { age_group: "u17" }),
    res("K", "Karelin", "RUS", 1985, 2, "World Championship", 1, { age_group: "u20" }),
    ...karelin,
    res("K", "Karelin", "RUS", 2010, 2, "World Championship Veterans", 2, { age_group: "veteran", vet_cat: "A" }),
  ];
  const boards = R.leaderboards(rows);
  const y = boards.find((b) => b.list === "youth");
  assert.deepStrictEqual(y.entries.map((e) => [e.person_id, e.points]), [["Y1", 7], ["K", 5.6], ["Y2", 4.2]]);
  assert.strictEqual(boards.find((b) => b.list === "senior_world").entries[0].points, 123);   // unchanged by youth/veteran
  const ca = R.crossAge(rows);
  assert.strictEqual(ca.length, 1); assert.deepStrictEqual(ca[0].path, ["youth", "senior_world", "veteran"]);
  assert.strictEqual(ca[0].senior.points, 123); assert.strictEqual(ca[0].youth.points, 5.6);
  assert.strictEqual(R.drill(rows, { person_id: "K", tier: "world", medal: 0, list: "senior_world" }).length, 9);
  assert.strictEqual(R.drill(rows, { nation: "HUN", list: "youth" }).length, 2);
  const prof = R.athleteProfile(rows, [], "K");
  assert.deepStrictEqual(prof.lists.map((l) => [l.list, l.rank]), [["senior_world", 1], ["youth", 2], ["veteran", 1]]);
  assert.strictEqual(prof.results.length, rows.filter((r) => r.person_id === "K").length);
  // custom youth factors must keep older >= younger
  const { config } = R.normalizeConfig({ youthAge: { u17: 1, u20: 0.5 } });
  assert.deepStrictEqual(config.youthAge, { u23: 1, u20: 0.5, u17: 0.5, u15: 0.4 });
}

// 9) weighting logic is always describable, and follows custom settings
{
  const hu = R.weightingNotes("senior_world", null, "hu");
  assert.ok(hu[0].text.includes("Olimpia 10/6/4") && hu[0].text.includes("Világbajnokság 7/4/2,5"));
  assert.ok(R.weightingNotes("youth", null, "en").some((x) => x.text.includes("U20 0.8")));
  assert.ok(R.weightingNotes("senior_world", { pts: { world: [8, 4, 2.5] } }, "en")[0].text.includes("World Championships 8/4/2.5"));
  for (const k of [...Object.keys(R.COMP_CARDS), ...Object.keys(R.BOUT_CARDS)]) assert.ok(R.cardMethod(k, "hu") && R.cardMethod(k, "en"), k);
}

// 10) duplicate guard and other disciplines (Peter's findings: beach "world title", grappling Gi + NoGi)
{
  const beach = res("RA", "Ritter Árpád", "HUN", 2010, 2, "World Championship", 1, { style: "Beach Wrestling", weight_label: "M 85.0" });
  const gi = res("TA", "Tóth Alexa", "HUN", 2022, 2, "World Championship", 1, { style: "Grappling with Gi", weight_label: "W 58.0" });
  const nogi = res("TA", "Tóth Alexa", "HUN", 2022, 2, "World Championship", 1, { style: "NoGi-Grappling", weight_label: "W 58.0" });
  const fs = res("RA", "Ritter Árpád", "HUN", 2005, 2, "World Championship", 2, { style: "Freestyle", weight_label: "74 kg" });
  const dup = { ...fs }, dupWorse = { ...fs, rank: 5 };
  const boards = R.leaderboards([beach, gi, nogi, fs, dup, dupWorse]);
  assert.strictEqual(boards.length, 1);
  assert.deepStrictEqual(boards[0].entries.map((e) => [e.name, e.points, e.golds, e.silvers]), [["Ritter Árpád", 4, 0, 1]]);
  const mt = R.competitionCards([beach, gi, nogi, fs, dup], null, ["medalTable", "worldTitles"])[0].cards;
  assert.strictEqual(mt.medalTable[0].s, 1); assert.strictEqual(mt.worldTitles.length, 0);
  const chk = R.dataChecks([beach, gi, nogi, fs, dup, { ...fs, person_id: "T", name: "Team X", is_team: 1 }]);
  assert.deepStrictEqual(chk.otherDisciplines, { "Beach Wrestling": 1, "Grappling with Gi": 1, "NoGi-Grappling": 1 });
  assert.strictEqual(chk.duplicatesRemoved, 1); assert.strictEqual(chk.teams, 1);
  const b = { event_id: 1, date: "2017-01-01", style: "Greco-Roman", age_group: "senior", level: 2, weight_label: "77", round: "final", a_person: "A", b_person: "B", winner: "a", a_pts: 3, b_pts: 1 };
  const bc = R.boutCards([b, { ...b }, { ...b, a_person: "B", b_person: "A", winner: "b", a_pts: 1, b_pts: 3 }], ["mostWins"])[0].cards.mostWins;
  assert.strictEqual(bc[0].value, 1);
}

// 11) old bouts: draws and missing scores; unconfirmed rows are counted
{
  const b = (i, w, ap, bp) => ({ event_id: "OLD", date: `1952-07-${String(10 + i).padStart(2, "0")}`, style: "Greco-Roman", age_group: "senior", level: 1, weight_label: "87 kg",
    a_person: "P", b_person: "Q" + i, a_name: "P", b_name: "Q" + i, winner: w, a_pts: ap, b_pts: bp, duration_s: "Fall" });
  const bouts = [b(0, "a", null, null), { ...b(1, null, null, null), win_type: "Draw" }, b(2, "a", 3, 0), b(3, "b", 1, 2), b(4, null, null, null)];
  const c = R.boutCards(bouts, ["unbeatenStreak", "mostWins", "fastestWins", "shutouts"], { minBouts: 1, minAvgBouts: 1 })[0].cards;
  assert.strictEqual(c.unbeatenStreak[0].value, 2);          // win, draw (keeps streak), win
  assert.strictEqual(c.mostWins[0].value, 2);
  assert.strictEqual(c.fastestWins.length, 0);                // "Fall" is not a time
  assert.strictEqual(c.shutouts[0].value, 1);                 // only bouts with a score count
  const wr = R.BOUT_CARDS.winRatio.run(bouts, { minBouts: 3 })[0];
  assert.strictEqual(wr.wins, 2); assert.strictEqual(wr.losses, 1);
  const prof = R.athleteProfile([res("P", "P", "X", 1952, 1, "Olympic Games", 1, { confirmed: 0, source: "wikipedia" })], bouts, "P");
  assert.deepStrictEqual([prof.boutRecord.wins, prof.boutRecord.losses, prof.boutRecord.draws, prof.boutRecord.unknown], [2, 1, 1, 1]);
  assert.strictEqual(prof.lists[0].entry.unconfirmed, 1);
}

console.log("all tests passed");

// 12) pre-1997 youth age groups: youth list, factor of an existing bracket
{
  const mk = (age) => ({ person_id: age, name: age, nation: "X", event_id: "E" + age, event_name: "World Championship", year: 1990, date: "1990-07-01", style: "Greco-Roman", age_group: age, level: 2, weight_label: "68", rank: 1 });
  for (const a of ["u18", "u16", "junior", "espoir", "cadet"]) assert.strictEqual(R.categorize(mk(a)).list, "youth");
  const pts = Object.fromEntries(R.scoreRows(["u20", "u17", "u15", "u18", "u16", "junior", "espoir", "cadet"].map(mk)).map((e) => [e.person_id, e.points]));
  assert.strictEqual(pts.u18, pts.u17); assert.strictEqual(pts.cadet, pts.u17); assert.strictEqual(pts.u16, pts.u15);
  assert.strictEqual(pts.junior, pts.u20); assert.strictEqual(pts.espoir, pts.u20);
  console.log("all tests passed");
}

// 13) points breakdown: items sum to the points, continental decay per item
{
  const rows = [];
  for (let i = 0; i < 6; i++) rows.push({ person_id: "K", name: "K", nation: "HUN", event_id: "C" + i, event_name: "European Championship", year: 2000 + i, date: `${2000 + i}-05-01`, style: "Greco-Roman", age_group: "senior", level: 3, continent: "EUR", weight_label: "74", rank: 1 });
  rows.push({ person_id: "K", name: "K", nation: "HUN", event_id: "W", event_name: "World Championship", year: 2003, date: "2003-09-01", style: "Greco-Roman", age_group: "senior", level: 2, weight_label: "74", rank: 2 });
  const p = R.scoreRows(rows, null, { breakdown: true })[0];
  assert.strictEqual(p.items.length, 7);
  assert.strictEqual(Math.round(p.items.reduce((s, x) => s + x.points, 0) * 10) / 10, p.points);
  assert.strictEqual(p.items.filter((x) => x.decay < 1).length, 2);
  assert.ok(!R.scoreRows(rows)[0].items);
  console.log("all tests passed");
}
