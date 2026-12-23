// Konzisztencia-teszt: a rangsorkártyák, a kártyáról nyíló listák, a versenyzői adatlap és az adatbázis-export számai egyeznek-e.
// Minden építéskor lefut (scripts/build_site.sh); eltérésnél hibával leáll, így hibás számokkal nem települ az oldal.
// Az oldal SAJÁT függvényeit futtatja az index.html-ből (selB, recB, recRows, medRows …), nem másolatokat.
// Használat: node scripts/test_consistency.mjs DIST_DIR EXPORT_DIR
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import readline from "node:readline";
import { createRequire } from "node:module";
const [dist, exp] = process.argv.slice(2).map((p) => path.resolve(p));
const R = createRequire(import.meta.url)(path.join(dist, "rankings.js"));
const J = (f) => JSON.parse(fs.readFileSync(path.join(dist, f), "utf8"));
const html = fs.readFileSync(path.join(dist, "index.html"), "utf8");
const D = J("data.json"), FULL = J("res/boutfull.json"), RES = {};
for (const f of fs.readdirSync(path.join(dist, "res"))) if (/^\d{4}\.json$/.test(f)) RES[f.slice(0, 4)] = J("res/" + f);

const fails = new Map(); let checked = 0;
const check = (ok, type, msg) => { checked++; if (ok) return; if (!fails.has(type)) fails.set(type, []); fails.get(type).push(msg()); };

// --- az oldal függvényei ---
function fn(name) {
  const i = html.indexOf(`function ${name}(`); if (i < 0) throw new Error(`HIBA: az index.html-ből hiányzik a(z) ${name} függvény`);
  let d = 0; for (let k = html.indexOf("{", i); k < html.length; k++) { if (html[k] === "{") d++; else if (html[k] === "}" && !--d) return html.slice(i, k + 1); }
  throw new Error("nem zárt függvény: " + name);
}
const line = (start) => { const i = html.indexOf(start); if (i < 0) throw new Error("HIBA: az index.html-ből hiányzik: " + start); return html.slice(i, html.indexOf("\n", i)); };
const inYSrc = (/const inY=[^;]*;/.exec(html) || [])[0]; if (!inYSrc) throw new Error("HIBA: az index.html-ből hiányzik az inY függvény");
const ctx = vm.createContext({ D, WrestlingRankings: R, Map, Set, String, Number });
vm.runInContext([line("const LK="), line("const LISTC="), line("const BORD="), inYSrc, ...["listOf", "bucketOf", "selB", "recB", "recRows", "lvlOk", "medRows"].map(fn),
  "globalThis.P={selB,recB,recRows,medRows,bucketOf,LK,KL}"].join("\n"), ctx);
const { selB, recB, recRows, medRows, bucketOf, LK } = ctx.P;

// --- ami az oldalon egy versenyzőnél látszik: mérkőzések (athB) és helyezések (PB) ---
const BB = new Map(), PB = new Map(), have = new Set();
const put = (m, p, x) => { if (!m.has(p)) m.set(p, []); m.get(p).push(x); };
const addP = (p, e, w, rk, n) => { const k = p + "|" + e + "|" + w; if (have.has(k)) return; have.add(k); put(PB, p, [p, e, w, rk, n]); };
for (const r of [...D.pl, ...D.mr]) addP(...r);
for (const y in RES) for (const k in RES[y]) {
  const i = k.indexOf("|"), eid = +k.slice(0, i), w = k.slice(i + 1);
  for (const r of RES[y][k].r) if (typeof r[1] === "number") addP(r[1], eid, w, r[0], r[2]);
  for (const b of RES[y][k].b) for (const p of new Set([b[1], b[3]])) if (typeof p === "number" && (D.by[p] || []).includes(+y)) put(BB, p, [eid, w, ...b]);
}
const name = (p) => (D.ath[p] || {}).n + " (" + p + ")";
const list = (p, s) => recB(selB(p, s, BB.get(p) || []), p);
const S = (r) => `${r.w}–${r.l}, döntetlen ${r.d}, eredmény nélkül ${r.x}`;

// --- 1. kártya = a kártyáról nyíló lista (minden bejegyzés, nem csak a top 10) ---
const same = (card, e, r) => card === "winRatio" ? r.w === e.w && r.l === e.l : card === "mostWins" ? r.w === e.v && r.n - r.x === e.bo
  : card === "elo" ? r.n - r.x === e.bo : card === "finalsKing" ? r.w === e.w && r.n - r.x === e.fi : r.w === e.v && r.l === 0;
let noProfile = new Set();
const compare = (card, e, s, tag) => {
  const r = list(e.p, { ...s, finals: card === "finalsKing", ...(card === "unbeatenStreak" ? { ids: (e.ids || []).join(","), from: e.f, to: e.t } : {}) });
  check(same(card, e, r), `${tag}: ${card}`, () => `${name(e.p)} ${s.style}/${s.cat}: kártya ${JSON.stringify({ ...e, ids: undefined, c: undefined })}, lista ${S(r)}`);
};
for (const k in FULL) { const [style, l] = k.split(":"); for (const card in FULL[k]) for (const e of FULL[k][card]) { if (e.p == null) { noProfile.add(k + e.n); continue; } compare(card, e, { style, cat: LK[l] }, "kártya ≠ lista"); } }

// --- 2. a kártyán látszó top 10 = a teljes lista eleje ---
for (const k in FULL) for (const card in FULL[k]) check(JSON.stringify((D.lists[k][card] || []).map((e) => [e.p ?? null, e.v])) === JSON.stringify(FULL[k][card].slice(0, 10).map((e) => [e.p ?? null, e.v])), "top 10 ≠ teljes lista", () => k + " " + card);

// --- 3. adatlap = adatbázis-export (független számlálás), és az adatlap részei kiadják az összesent ---
const raw = new Map(), B = [];
for await (const l of readline.createInterface({ input: fs.createReadStream(path.join(exp, "bouts.jsonl")) })) {
  const b = JSON.parse(l); if (b.style_group !== "olympic") continue; B.push(b); const c = R.categorize(b), st = R.styleKey(b.style);
  for (const [p, me] of b.a_person === b.b_person ? [[b.a_person, "a"]] : [[b.a_person, "a"], [b.b_person, "b"]]) {
    if (!D.ath[p]) continue; const k = p + "|" + st + "|" + (c ? LK[c.list] : "x"); let r = raw.get(k); if (!r) raw.set(k, r = [0, 0, 0]);
    if (b.a_person === b.b_person) r[2]++; else if (b.winner === me) r[0]++; else if (b.winner === "a" || b.winner === "b") r[1]++; else r[2]++;
  }
}
let shown = 0;
for (const [p, all] of BB) {
  const rows = recRows(p, all), tot = recB(all, p), sum = (f) => rows.reduce((a, x) => a + x.r[f], 0);
  check(["w", "l", "d", "x", "n"].every((f) => sum(f) === tot[f]), "adatlap: a listák összege ≠ összesen", () => `${name(p)} összesen ${S(tot)}`);
  for (const x of rows) { shown++; const d = raw.get(p + "|" + x.st + "|" + x.c) || [0, 0, 0];
    check(d[0] === x.r.w && d[1] === x.r.l && d[2] === x.r.d + x.r.x, "adatlap ≠ adatbázis", () => `${name(p)} ${x.st}/${x.c}: adatlap ${S(x.r)}, adatbázis ${d.join("–")}`); }
}
check(shown === raw.size, "adatlapról hiányzó lista", () => `${raw.size} versenyző–lista pár az adatbázisban, ${shown} az adatlapokon`);

// --- 4. évszűrővel számolt kártyák = lista (a böngészőben futó számítás, mintaidőszakok) ---
const rowsBy = (st) => B.filter((b) => R.styleKey(b.style) === st);
for (const st of ["FS", "GR", "WW"]) { const bs = rowsBy(st); for (const [y0, y1] of [[2017, 2020], [1896, 1999]]) {
  const sub = bs.filter((b) => +b.date.slice(0, 4) >= y0 && +b.date.slice(0, 4) <= y1);
  for (const part of R.boutCards(sub, ["winRatio", "elo", "finalsKing"], {})) for (const card in part.cards) for (const x of part.cards[card]) if (D.ath[x.person_id])
    compare(card, { p: x.person_id, v: x.value, bo: x.bouts, w: card === "winRatio" ? x.wins : x.won, l: x.losses, fi: x.finals }, { style: st, cat: LK[part.list], from: y0 + "-01-01", to: y1 + "-12-31" }, `évszűrő ${y0}–${y1}`);
} }

// --- 5. éremkártyák = az érmekről nyíló lista, minden versenyzőre (a motor teljes listája az exportból számolva) ---
const PL = [];
for await (const l of readline.createInterface({ input: fs.createReadStream(path.join(exp, "placements.jsonl")) })) {
  const r = JSON.parse(l); if (r.style_group === "olympic" && !r.is_team && !/team/i.test(r.weight_label || "")) PL.push(r.age_group === "veteran" ? { ...r, vet_cat: null } : r);
}
const meds = (p, s) => medRows({ y0: null, y1: null, lvl: 0, ...s }, PB.get(p) || []), cnt = (rs) => [1, 2, 3].map((n) => rs.filter((r) => r[3] === n).length);
const MED = {
  medalTable: (x, s) => [[x.g, x.s, x.b], cnt(meds(x.person_id, s))], points: (x, s) => [[x.golds, x.silvers, x.bronzes], cnt(meds(x.person_id, s))],
  olympicLegends: (x, s) => [[x.golds, x.silvers, x.bronzes], cnt(meds(x.person_id, { ...s, lvl: 1 }))],
  currentForm: (x, s) => [[x.golds, x.silvers, x.bronzes], cnt(meds(x.person_id, { ...s, y0: x.from, y1: x.to }))],
  worldTitles: (x, s) => [[x.value], [cnt(meds(x.person_id, { ...s, lvl: 2 }))[0]]],
  titleStreak: (x, s) => [[x.value], [new Set(meds(x.person_id, { ...s, lvl: 9, y0: x.from, y1: x.to }).filter((r) => r[3] === 1).map((r) => r[1])).size]], // egy versenyen két súlyban is nyerhetett
  grandSlam: (x, s) => [[x.value], [cnt(meds(x.person_id, s))[0]]],
  versatility: (x, s) => [[x.value], [new Set(meds(x.person_id, s).map((r) => r[2])).size]],
};
for (const st of ["FS", "GR", "WW"]) for (const part of R.competitionCards(PL.filter((r) => R.styleKey(r.style) === st), null, Object.keys(MED))) for (const card in part.cards) for (const x of part.cards[card]) {
  const [a, b] = MED[card](x, { style: st, cat: LK[part.list] });
  check(a.join() === b.join(), `éremkártya ≠ lista: ${card}`, () => `${name(x.person_id)} ${st}/${part.list}: kártya ${a}, lista ${b}`);
}

// --- 6. életkor-kártyák: minden érték független számolással (az export születési és versenydátumából), csak felnőtt érmek, ma 18 év alatti nincs ---
{
  const best = new Map(), lim = new Date(); lim.setUTCFullYear(lim.getUTCFullYear() - 18);
  const yrs = (b, d) => { let n = +d.slice(0, 4) - +b.slice(0, 4); if (d.slice(5) < b.slice(5)) n--; return n; };
  const held = new Set(D.bh || []);
  const rowsA = PL.filter((r) => D.bd && D.bd[r.person_id]).map((r) => ({ ...r, birth_date: D.bd[r.person_id], age_hold: held.has(r.person_id + "|" + r.event_id) }));
  for (const r of rowsA) {
    const c = R.categorize(r); if (!c || r.age_group !== "senior" || !(r.rank >= 1 && r.rank <= 3) || held.has(r.person_id + "|" + r.event_id)) continue;
    const b = r.birth_date, lo = b.length === 4 ? b + "-12-31" : b, hi = b.length === 4 ? b + "-01-01" : b, d2 = /-01-01$/.test(r.date) ? r.date.slice(0, 4) + "-12-31" : r.date;
    const k = r.person_id + "|" + R.styleKey(r.style) + "|" + c.list, o = best.get(k) || [-1, 999];
    best.set(k, [Math.max(o[0], yrs(lo, r.date)), Math.min(o[1], yrs(hi, d2))]);
  }
  for (const [p, b] of Object.entries(D.bd || {})) check((b.length === 4 ? b + "-12-31" : b) <= lim.toISOString().slice(0, 10), "18 év alatti születési adata az oldalon", () => name(p));
  for (const st of ["FS", "GR", "WW"]) for (const part of R.competitionCards(rowsA.filter((r) => R.styleKey(r.style) === st), null, ["oldestMedalists", "youngestMedalists"])) for (const card in part.cards) {
    check(part.list.startsWith("senior") || !part.cards[card].length, "életkor-kártya nem felnőtt listán", () => part.list);
    if (part.list.startsWith("senior")) check(part.cards[card].length === [...best.keys()].filter((k) => k.endsWith("|" + st + "|" + part.list)).length, "életkor-kártya: hiányzó versenyző", () => st + part.list);
    for (const x of part.cards[card]) { const w = (best.get(x.person_id + "|" + st + "|" + part.list) || [])[card === "oldestMedalists" ? 0 : 1];
      check(w === x.value, `életkor ≠ dátumokból számolt: ${card}`, () => `${name(x.person_id)} ${st}/${part.list}: kártya ${x.value}, számolt ${w}`); }
  }
}

const nFail = [...fails.values()].reduce((a, x) => a + x.length, 0);
for (const [t, xs] of fails) { console.log(`KONZISZTENCIA HIBA – ${t}: ${xs.length}`); xs.slice(0, 5).forEach((x) => console.log("   " + x)); }
const self = B.filter((b) => b.a_person === b.b_person).length;
console.log(`Konzisztencia-teszt: ${checked} összevetés, ${nFail} eltérés; ${BB.size} versenyző mérkőzései. Tájékoztató: ${noProfile.size} kártyabejegyzésnek nincs adatlapja (csak mérkőzése van, helyezése nincs), ${self} mérkőzésnél mindkét fél ugyanaz a személy.`);
process.exit(nFail ? 1 : 0);
