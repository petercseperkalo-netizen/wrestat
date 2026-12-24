/*
 * Wrestling DB – rangsormotor / ranking engine
 * Works in the browser (window.WrestlingRankings) and in Node (module.exports).
 *
 * Core rule (Peter, 2026-12-19): results of different categories are NEVER mixed.
 *   senior_world  – Olympic Games, senior World Ch., senior continental Ch.
 *   senior_other  – multi-sport games, Ranking Series, World Cup, other international (own scale)
 *   youth         – U23 / U20 / U17 / U15 in ONE list (age-group factor inside, see cfg.youthAge)
 *   veteran       – veteran World / continental Ch., one list
 * Nothing scored in one category can lift anybody in another one.
 *
 * Placement row (input):
 *   {person_id, name, nation, event_id, event_name, year, date, style, age_group,
 *    level (1..6 as in build_db.py), weight_label, rank, confirmed,
 *    continent?, vet_cat?, n_entries?, birth_year?, birth_date? ("YYYY-MM-DD" or "YYYY")}
 * Bout row (input):
 *   {event_id, date, year?, style, age_group, level, event_name?, weight_label, round?, order?,
 *    a_person, b_person, a_name?, b_name?, a_nation?, b_nation?, winner:'a'|'b',
 *    a_pts, b_pts, win_type?, duration_s?}
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.WrestlingRankings = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ------------------------------------------------------------------ config
  const DEFAULT_CONFIG = Object.freeze({
    v: 1,
    pts: {
      olympic: [10, 6, 4],        // S
      world: [7, 4, 2.5],         // A
      continental: [3, 2, 1],     // B  (× continent strength)
      contGames: [3, 2, 1],       // senior_other: European/Asian/Pan American/African Games (× strength)
      rankingSeries: [2, 1.5, 1], // senior_other
      otherIntl: [1, 0.5, 0.25],  // senior_other: World Cup, other tournaments, other games
      youthOlympic: [10, 6, 4],   // youth: Youth Olympic Games
    },
    youthAge: { u23: 1.0, u20: 0.8, u17: 0.6, u15: 0.4 }, // youth list: older age groups weigh more
    place45: 0,                   // points for 4th–5th place, relative to a world gold (scaled per tier)
    decay: { after: 4, factor: 0.5 }, // continental medals beyond the 4th count this much
    fieldSize: false,             // field-size multiplier (needs n_entries)
    contStrength: {
      GR: { EUR: 1.0, ASI: 0.7, PAN: 0.5, AFR: 0.3, OCE: 0.3 },
      FS: { EUR: 1.0, ASI: 0.9, PAN: 0.8, AFR: 0.3, OCE: 0.3 },
      WW: { EUR: 1.0, ASI: 1.0, PAN: 0.8, AFR: 0.3, OCE: 0.3 },
    },
  });

  const clone = (o) => JSON.parse(JSON.stringify(o));
  const r1 = (x) => Math.round(x * 100) / 100;

  // Hierarchy constraints for the advanced panel: higher tier >= lower tier, gold >= silver >= bronze.
  const TIER_CHAINS = [
    ["olympic", "world", "continental"],
    ["contGames", "rankingSeries", "otherIntl"],
    ["youthOlympic", "world"],
  ];
  const LIMITS = { pts: [0, 15], place45: [0, 2], decayAfter: [2, 10], decayFactor: [0, 1], strength: [0.2, 1] };

  function clamp(x, lo, hi) { x = Number(x); if (!isFinite(x)) x = lo; return Math.min(hi, Math.max(lo, x)); }
  function step(x, s) { return Math.round(Math.round(x / s) * s * 1e6) / 1e6; }

  /** Clamp every value into its range and enforce the hierarchy. Returns {config, fixes[]}. */
  function normalizeConfig(cfg) {
    const c = mergeConfig(cfg);
    const fixes = [];
    for (const k of Object.keys(c.pts)) {
      c.pts[k] = c.pts[k].map((v) => step(clamp(v, ...LIMITS.pts), 0.25));
      for (let i = 1; i < 3; i++) if (c.pts[k][i] > c.pts[k][i - 1]) { fixes.push(`${k}[${i}]`); c.pts[k][i] = c.pts[k][i - 1]; }
    }
    for (const chain of TIER_CHAINS)
      for (let j = 1; j < chain.length; j++)
        for (let i = 0; i < 3; i++) {
          const hi = c.pts[chain[j - 1]][i];
          if (c.pts[chain[j]][i] > hi) { fixes.push(`${chain[j]}[${i}]>${chain[j - 1]}`); c.pts[chain[j]][i] = hi; }
        }
    c.place45 = clamp(c.place45, ...LIMITS.place45);
    // youth age factors: 0.1..1, and an older age group never weighs less than a younger one
    const ya = ["u23", "u20", "u17", "u15"];
    ya.forEach((k, i) => { let v = step(clamp(c.youthAge[k], 0.1, 1), 0.05); if (i && v > c.youthAge[ya[i - 1]]) { fixes.push(`youthAge.${k}`); v = c.youthAge[ya[i - 1]]; } c.youthAge[k] = v; });
    c.decay.after = Math.round(clamp(c.decay.after, ...LIMITS.decayAfter));
    c.decay.factor = clamp(c.decay.factor, ...LIMITS.decayFactor);
    c.fieldSize = !!c.fieldSize;
    for (const s of Object.keys(c.contStrength))
      for (const k of Object.keys(c.contStrength[s])) c.contStrength[s][k] = clamp(c.contStrength[s][k], ...LIMITS.strength);
    return { config: c, fixes };
  }

  function mergeConfig(cfg) {
    const c = clone(DEFAULT_CONFIG);
    if (!cfg) return c;
    if (cfg.pts) for (const k of Object.keys(c.pts)) if (Array.isArray(cfg.pts[k])) c.pts[k] = cfg.pts[k].slice(0, 3).map(Number);
    if (cfg.place45 != null) c.place45 = Number(cfg.place45);
    if (cfg.youthAge) Object.assign(c.youthAge, cfg.youthAge);
    if (cfg.decay) Object.assign(c.decay, cfg.decay);
    if (cfg.fieldSize != null) c.fieldSize = cfg.fieldSize;
    if (cfg.contStrength) for (const s of Object.keys(c.contStrength)) Object.assign(c.contStrength[s], cfg.contStrength[s] || {});
    return c;
  }

  /** Differences from the default config (empty object = default scoring). */
  function configDiff(cfg) {
    const c = normalizeConfig(cfg).config, d = DEFAULT_CONFIG, out = {};
    for (const k of Object.keys(d.pts)) if (c.pts[k].some((v, i) => v !== d.pts[k][i])) (out.pts = out.pts || {})[k] = c.pts[k];
    if (c.place45 !== d.place45) out.place45 = c.place45;
    if (Object.keys(d.youthAge).some((k) => c.youthAge[k] !== d.youthAge[k])) out.youthAge = c.youthAge;
    if (c.decay.after !== d.decay.after || c.decay.factor !== d.decay.factor) out.decay = c.decay;
    if (c.fieldSize !== d.fieldSize) out.fieldSize = c.fieldSize;
    for (const s of Object.keys(d.contStrength))
      for (const k of Object.keys(d.contStrength[s]))
        if (c.contStrength[s][k] !== d.contStrength[s][k]) (((out.contStrength = out.contStrength || {})[s] = out.contStrength[s] || {})[k] = c.contStrength[s][k]);
    return out;
  }
  const isCustom = (cfg) => Object.keys(configDiff(cfg)).length > 0;

  /** Human-readable list of changed weights, for the "Custom scoring" banner. */
  function describeCustom(cfg, lang) {
    const t = I18N[lang] || I18N.hu, d = configDiff(cfg), out = [];
    for (const [k, v] of Object.entries(d.pts || {})) out.push(`${t.tier[k]}: ${v.join(" / ")}`);
    if (d.place45 != null) out.push(`${t.place45}: ${d.place45}`);
    if (d.youthAge) out.push(`${t.youthAge}: ` + Object.entries(d.youthAge).map(([k, v]) => `${k.toUpperCase()} ${v}`).join(", "));
    if (d.decay) out.push(`${t.decay}: ${d.decay.after} → ${Math.round(d.decay.factor * 100)}%`);
    if (d.fieldSize != null) out.push(`${t.fieldSize}: ${d.fieldSize ? t.on : t.off}`);
    for (const [s, m] of Object.entries(d.contStrength || {})) for (const [k, v] of Object.entries(m)) out.push(`${t.strength} ${s} ${k}: ${v}`);
    return out;
  }

  // URL encoding: base64url of the diff only, so links stay short and default links stay clean.
  function b64e(s) {
    const b = typeof btoa === "function" ? btoa(unescape(encodeURIComponent(s))) : Buffer.from(s, "utf8").toString("base64");
    return b.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function b64d(s) {
    s = s.replace(/-/g, "+").replace(/_/g, "/");
    return typeof atob === "function" ? decodeURIComponent(escape(atob(s))) : Buffer.from(s, "base64").toString("utf8");
  }
  function encodeConfig(cfg) { const d = configDiff(cfg); return Object.keys(d).length ? b64e(JSON.stringify(d)) : ""; }
  function decodeConfig(str) { try { return str ? normalizeConfig(JSON.parse(b64d(str))).config : mergeConfig(); } catch (e) { return mergeConfig(); } }

  // ------------------------------------------------------------------ classification
  const YOUTH = ["u23", "u20", "u17", "u15", "u18", "u16", "junior", "espoir", "cadet"];
  // Age groups of older events (DB export 2026-12-20): Worlds before 1997 carry their real age limit (u18, u16);
  // European Championships before 1997 only the name (junior, espoir, cadet). They take the factor of an existing
  // bracket, never a higher one than their age limit allows: u18 and cadet = U17, u16 = U15, junior and espoir = U20.
  const YOUTH_ALIAS = { u18: "u17", u16: "u15", cadet: "u17", junior: "u20", espoir: "u20" };
  // Only the three Olympic styles are ranked. Beach wrestling, grappling, pankration etc. are other UWW
  // disciplines: they return null and never enter any list (a beach world title is not a wrestling world title).
  function styleKey(style) {
    const s = String(style || "").toLowerCase().trim();
    if (s === "greco-roman" || s === "greco roman" || s === "gr") return "GR";
    if (s === "freestyle" || s === "fs") return "FS";
    if (s === "female wrestling" || s === "women's wrestling" || s === "women" || s === "ww") return "WW";
    return null;
  }

  /**
   * Duplicate guard: one result per person per event per weight class (best place kept).
   * Returns the cleaned rows; `report` (optional object) receives counts.
   */
  function dedupe(rows, report) {
    const best = new Map(); let removed = 0;
    for (const r of rows) {
      const k = r.person_id + "|" + r.event_id + "|" + (r.division_id != null ? "d" + r.division_id : r.weight_label);
      const cur = best.get(k);
      if (!cur) { best.set(k, r); continue; }
      removed++;
      const rk = (x) => (typeof x.rank === "number" ? x.rank : 999);
      if (rk(r) < rk(cur)) best.set(k, r);
    }
    if (report) report.duplicatesRemoved = (report.duplicatesRemoved || 0) + removed;
    return removed ? [...best.values()] : rows;
  }
  function dedupeBouts(bouts, report) {
    const seen = new Set(), out = [];
    for (const b of bouts) {
      const pair = [b.a_person, b.b_person].sort().join("-");
      const k = b.bout_id != null ? "id|" + b.bout_id : b.event_id + "|" + b.weight_label + "|" + b.round + "|" + (b.match_no != null ? b.match_no : "") + "|" + pair + "|" + b.date;
      if (seen.has(k)) continue; seen.add(k); out.push(b);
    }
    if (report) report.boutDuplicatesRemoved = (report.boutDuplicatesRemoved || 0) + bouts.length - out.length;
    return out.length === bouts.length ? bouts : out;
  }

  /** Data checks shown to the visitor: what was left out and why. */
  function dataChecks(rows, bouts) {
    const rep = { otherDisciplines: {}, teams: 0, duplicatesRemoved: 0, boutDuplicatesRemoved: 0, multiMedalSameEvent: [] };
    for (const r of rows) {
      if (!styleKey(r.style)) rep.otherDisciplines[r.style] = (rep.otherDisciplines[r.style] || 0) + 1;
      if (r.is_team) rep.teams++;
    }
    const clean = dedupe(rows.filter((r) => styleKey(r.style) && !r.is_team), rep);
    if (bouts) dedupeBouts(bouts, rep);
    const m = new Map();
    for (const r of clean) if (r.rank >= 1 && r.rank <= 3) { const k = r.person_id + "|" + r.event_id; m.set(k, (m.get(k) || []).concat(r)); }
    for (const v of m.values()) if (v.length > 1) rep.multiMedalSameEvent.push({ warn: v[0].age_group === "senior" && v[0].level <= 3, person_id: v[0].person_id, name: v[0].name, event_id: v[0].event_id, event_name: v[0].event_name, year: v[0].year, weights: v.map((x) => x.weight_label) });
    return rep;
  }
  const CONT_RX = [["EUR", /europe/i], ["ASI", /asia/i], ["PAN", /pan ?american|south american|central american|bolivarian/i], ["AFR", /africa/i], ["OCE", /oceania/i]];
  function continentOf(row) {
    if (row.continent) return row.continent === "AME" ? "PAN" : row.continent;
    const n = row.event_name || "";
    for (const [k, rx] of CONT_RX) if (rx.test(n)) return k;
    return null;
  }
  const isYOG = (row) => /youth olympic/i.test(row.event_name || "");
  const isContGames = (row) => row.level === 4 && /^(european|asian|pan american|all african|african) games/i.test(row.event_name || "");
  const isRankingSeries = (row) => /ranking series|^rs - |grand prix/i.test(row.event_name || "");
  const isFinal = (b) => b.stage ? b.stage === "final" : /^(final|finals|final 1-2|gold)$/i.test(String(b.round || "").trim());

  /** Category of a result: {list, group} or null when the row does not count anywhere. */
  function categorize(row) {
    if (row.is_team || (row.style_group && row.style_group !== "olympic") || !styleKey(row.style) || /^team$/i.test(String(row.weight_label || "").trim())) return null;
    const age = String(row.age_group || "").toLowerCase();
    if (age === "senior") {
      if (row.level >= 1 && row.level <= 3) return { list: "senior_world", group: "senior" };
      if (row.level >= 4) return { list: "senior_other", group: "senior" };
      return null;
    }
    if (YOUTH.includes(age)) {
      if (row.level === 2 || row.level === 3 || isYOG(row)) return { list: "youth", group: "youth" };
      return null;
    }
    if (age === "veteran") {
      if (row.level === 2 || row.level === 3) return { list: "veteran", group: "veteran" };
      return null;
    }
    return null;
  }

  /** Scoring tier of a result inside its category. */
  function tierOf(row, cat) {
    if (cat.list === "senior_other") {
      if (isContGames(row)) return "contGames";
      if (isRankingSeries(row)) return "rankingSeries";
      return "otherIntl";
    }
    if (cat.list === "youth" && isYOG(row)) return "youthOlympic";
    if (row.level === 1) return "olympic";
    if (row.level === 2) return "world";
    if (row.level === 3) return "continental";
    return null;
  }

  const LIST_ORDER = ["senior_world", "senior_other", "youth", "veteran"];
  const GROUP_ORDER = ["senior", "youth", "veteran"];

  /** Split rows into the never-mixed categories. Returns [{list, group, key, rows}] in display order. */
  function partition(rows) {
    rows = dedupe(rows);
    const m = new Map();
    for (const r of rows) {
      const c = categorize(r);
      if (!c) continue;
      const key = c.list + ":" + c.group;
      if (!m.has(key)) m.set(key, { list: c.list, group: c.group, key, rows: [] });
      m.get(key).rows.push(r);
    }
    const gi = (g) => { const i = GROUP_ORDER.indexOf(g); return i < 0 ? 99 : i; };
    return [...m.values()].sort((a, b) => LIST_ORDER.indexOf(a.list) - LIST_ORDER.indexOf(b.list) || gi(a.group) - gi(b.group));
  }

  // ------------------------------------------------------------------ scoring
  function medalIndex(rank) { return rank === 1 ? 0 : rank === 2 ? 1 : rank === 3 ? 2 : -1; }

  function fieldMultiplier(row, medianN, cfg) {
    if (!cfg.fieldSize || !row.n_entries || !medianN) return 1;
    return clamp(Math.pow(row.n_entries / medianN, 0.25), 0.9, 1.1);
  }
  function median(xs) { if (!xs.length) return 0; const s = xs.slice().sort((a, b) => a - b); const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; }

  function strengthFor(row, tier, cfg) {
    if (tier !== "continental" && tier !== "contGames") return 1;
    const cont = continentOf(row);
    const tbl = cfg.contStrength[styleKey(row.style)] || {};
    return cont && tbl[cont] != null ? tbl[cont] : 1;
  }

  function youthFactor(row, cat, cfg) {
    if (cat.list !== "youth") return 1;
    const a = String(row.age_group || "").toLowerCase(), f = cfg.youthAge[YOUTH_ALIAS[a] || a];
    return f != null ? f : 1;
  }

  function tiebreak(a, b) {
    const g = (p, t) => (p.medals[t] ? p.medals[t][0] : 0);
    return b.points - a.points ||
      (g(b, "olympic") + g(b, "youthOlympic")) - (g(a, "olympic") + g(a, "youthOlympic")) ||
      g(b, "world") - g(a, "world") ||
      b.totalMedals - a.totalMedals ||
      a.lastMedalYear - b.lastMedalYear ||
      String(a.name).localeCompare(String(b.name));
  }

  /**
   * Score one category's rows. Returns ranked athlete entries:
   * {rank, person_id, name, nations[], points, medals:{tier:[g,s,b]}, tierPoints:{tier:pts}, totalMedals,
   *  firstYear, lastYear, lastMedalYear, golds, silvers, bronzes, confirmedOnly}
   * opts.onlyTiers: restrict to some tiers (e.g. ['olympic'] for the Olympic legends card).
   */
  // several cards of one list score the same rows with the same config: compute once
  const scoreMemo = new WeakMap();
  function scoreRows(rows, cfg, opts) {
    if (opts || !rows || typeof rows !== "object") return scoreRowsRaw(rows, cfg, opts);
    if (!scoreMemo.has(rows)) scoreMemo.set(rows, new Map());
    const m = scoreMemo.get(rows), k = cfg && typeof cfg === "object" ? cfg : String(cfg);
    if (!m.has(k)) m.set(k, scoreRowsRaw(rows, cfg));
    return m.get(k).map((e) => ({ ...e }));
  }
  function scoreRowsRaw(rows, cfg, opts) {
    cfg = normalizeConfig(cfg).config; opts = opts || {};
    rows = dedupe(rows);
    const medN = median(rows.map((r) => r.n_entries).filter(Boolean));
    const people = new Map();
    const sorted = rows.slice().sort((a, b) => String(a.date || a.year).localeCompare(String(b.date || b.year)));
    for (const r of sorted) {
      const cat = categorize(r); if (!cat) continue;
      const tier = tierOf(r, cat); if (!tier || (opts.onlyTiers && !opts.onlyTiers.includes(tier))) continue;
      let p = people.get(r.person_id);
      if (!p) {
        p = { person_id: r.person_id, name: r.name, nations: [], points: 0, medals: {}, tierPoints: {}, totalMedals: 0,
              golds: 0, silvers: 0, bronzes: 0, firstYear: r.year, lastYear: r.year, lastMedalYear: 0, firstMedalYear: 0, contPts: [], allConfirmed: true };
        people.set(r.person_id, p);
      }
      if (r.nation && !p.nations.includes(r.nation)) p.nations.push(r.nation);
      p.lastYear = Math.max(p.lastYear, r.year); p.firstYear = Math.min(p.firstYear, r.year);
      const unconf = r.confirmed === false || r.confirmed === 0;
      if (unconf) p.allConfirmed = false;
      const mi = medalIndex(r.rank);
      let pts = 0;
      const tbl = cfg.pts[tier];
      if (mi >= 0) {
        pts = tbl[mi];
        (p.medals[tier] = p.medals[tier] || [0, 0, 0])[mi]++;
        p.totalMedals++; p[["golds", "silvers", "bronzes"][mi]]++;
        p.lastMedalYear = Math.max(p.lastMedalYear, r.year);
        p.firstMedalYear = p.firstMedalYear ? Math.min(p.firstMedalYear, r.year) : r.year;
      } else if ((r.rank === 4 || r.rank === 5) && cfg.place45 > 0) {
        pts = cfg.place45 * (tbl[0] / cfg.pts.world[0]);
      }
      if (!pts) continue;
      if (unconf) p.unconfirmed = (p.unconfirmed || 0) + 1;
      const base = pts, strength = strengthFor(r, tier, cfg), field = fieldMultiplier(r, medN, cfg), youth = youthFactor(r, cat, cfg);
      pts *= strength * field * youth;
      const item = opts.breakdown ? { row: r, tier, rank: r.rank, base, strength, field, youth, decay: 1, points: pts } : null;
      if (item) (p.items = p.items || []).push(item);
      // continental medals: the best `decay.after` count in full, the rest at `decay.factor` (order-independent)
      if (tier === "continental" && mi >= 0) { p.contPts.push({ pts, item }); continue; }
      p.points += pts; p.tierPoints[tier] = (p.tierPoints[tier] || 0) + pts;
    }
    for (const p of people.values()) {
      const c = p.contPts.sort((a, b) => b.pts - a.pts).reduce((s, v, i) => {
        const f = i < cfg.decay.after ? 1 : cfg.decay.factor;
        if (v.item) { v.item.decay = f; v.item.points = v.pts * f; }
        return s + v.pts * f;
      }, 0);
      if (c) { p.points += c; p.tierPoints.continental = (p.tierPoints.continental || 0) + c; }
    }
    const out = [...people.values()].filter((p) => p.points > 0);
    // breakdown: item points are unrounded, so their sum rounds to exactly p.points
    for (const p of out) { p.points = r1(p.points); for (const k in p.tierPoints) p.tierPoints[k] = r1(p.tierPoints[k]); delete p.contPts; }
    out.sort(tiebreak);
    assignRanks(out, (p) => p.points);
    return out;
  }

  function assignRanks(arr, val) {
    let prev = null, rank = 0;
    arr.forEach((x, i) => { const v = val(x); if (i === 0 || v !== prev) rank = i + 1; x.rank = rank; prev = v; });
    return arr;
  }

  /** The four never-mixed leaderboards for the current filter. */
  function leaderboards(rows, cfg) {
    const custom = isCustom(cfg);
    return partition(rows).map((p) => ({ list: p.list, group: p.group, key: p.key, custom, entries: scoreRows(p.rows, cfg) }));
  }

  // ------------------------------------------------------------------ competition cards
  function byPerson(rows) {
    const m = new Map();
    for (const r of rows) { if (!m.has(r.person_id)) m.set(r.person_id, []); m.get(r.person_id).push(r); }
    return m;
  }
  const chrono = (a, b) => String(a.date || a.year).localeCompare(String(b.date || b.year));
  const top = (arr, n) => arr.slice(0, n || arr.length);
  const ident = (rs) => ({ person_id: rs[0].person_id, name: rs[0].name, nations: [...new Set(rs.map((r) => r.nation).filter(Boolean))] });

  /** Whole years and days between two "YYYY-MM-DD" dates. */
  function ageAt(birth, date) {
    const [by, bm, bd] = birth.split("-").map(Number), [y, m, d] = date.split("-").map(Number);
    const years = y - by - (m < bm || (m === bm && d < bd) ? 1 : 0);
    return { years, days: Math.round((Date.UTC(y, m - 1, d) - Date.UTC(by + years, bm - 1, bd)) / 864e5) };
  }
  /**
   * Age range at an event. A birth date given as a year, or an event dated YYYY-01-01 (day unknown), only allows a range;
   * min and max are then the lowest and highest possible age.
   */
  function ageRange(birth, date) {
    if (!birth || !date) return null;
    const by = birth.length === 4, ey = /-01-01$/.test(date), y = date.slice(0, 4);
    return { min: ageAt(by ? birth + "-12-31" : birth, date), max: ageAt(by ? birth + "-01-01" : birth, ey ? y + "-12-31" : date), exact: !by && !ey };
  }
  // dir 1: oldest first, ranked by the lowest possible age; dir -1: youngest first, ranked by the highest possible age,
  // so an imprecise date never puts anyone ahead of an athlete whose exact age is known.
  function ageCard(rows, dir) {
    const best = new Map();
    for (const r of rows) {
      if (medalIndex(r.rank) < 0 || r.age_group !== "senior" || r.age_hold) continue; // age_hold: doubtful result (namesake, wrong age group), see age_card_holds.csv
      const a = ageRange(r.birth_date, r.date); if (!a) continue;
      const k = dir > 0 ? a.min : a.max, key = k.years + k.days / 367, c = best.get(r.person_id);
      if (!c || (key - c.key) * dir > 0 || (key === c.key && r.rank < c.row.rank)) best.set(r.person_id, { key, a, k, row: r });
    }
    const out = [...best.values()].map(({ key, a, k, row: r }) => ({ person_id: r.person_id, name: r.name, nations: [r.nation], value: k.years, days: a.exact ? k.days : null,
      minAge: a.min.years, maxAge: a.max.years, exact: a.exact, key, year: r.year, event_id: r.event_id, weight: r.weight_label, medal: r.rank }));
    out.sort((x, y) => (y.key - x.key) * dir || x.medal - y.medal || x.name.localeCompare(y.name));
    return assignRanks(out, (x) => x.key);
  }

  const COMP_CARDS = {
    points: { defaultOn: true, run: (rows, cfg) => scoreRows(rows, cfg).map((e) => ({ ...e, value: e.points })) },
    medalTable: {
      defaultOn: true,
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          const m = [0, 0, 0]; rs.forEach((r) => { const i = medalIndex(r.rank); if (i >= 0) m[i]++; });
          if (m[0] + m[1] + m[2]) out.push({ ...ident(rs), g: m[0], s: m[1], b: m[2], value: m[0] + m[1] + m[2] });
        }
        out.sort((a, b) => b.g - a.g || b.s - a.s || b.b - a.b || a.name.localeCompare(b.name));
        return assignRanks(out, (x) => x.g * 1e6 + x.s * 1e3 + x.b);
      },
    },
    nations: {
      defaultOn: true,
      run: (rows, cfg) => {
        // A nation's points = sum of its athletes' points (results with that nation).
        const byNat = new Map();
        for (const r of rows) { if (!r.nation) continue; if (!byNat.has(r.nation)) byNat.set(r.nation, []); byNat.get(r.nation).push(r); }
        const out = [];
        for (const [nat, rs] of byNat) {
          const sc = scoreRows(rs.map((r) => ({ ...r, person_id: "N:" + nat, name: nat })), { ...cfg, decay: { after: 1e9, factor: 1 } });
          if (sc.length) out.push({ nation: nat, name: nat, value: sc[0].points, g: sc[0].golds, s: sc[0].silvers, b: sc[0].bronzes });
        }
        out.sort((a, b) => b.value - a.value || b.g - a.g);
        return assignRanks(out, (x) => x.value);
      },
    },
    olympicLegends: {
      run: (rows, cfg) => scoreRows(rows, cfg, { onlyTiers: ["olympic", "youthOlympic"] }).map((e) => ({ ...e, value: e.points })),
    },
    worldTitles: {
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          const n = rs.filter((r) => r.level === 2 && r.rank === 1).length;
          if (n) out.push({ ...ident(rs), value: n, years: rs.filter((r) => r.level === 2 && r.rank === 1).map((r) => r.year).sort() });
        }
        out.sort((a, b) => b.value - a.value || a.name.localeCompare(b.name));
        return assignRanks(out, (x) => x.value);
      },
    },
    dominance: {
      // points per active year (first to last medal), denominator at least 3 years
      run: (rows, cfg) => {
        const out = scoreRows(rows, cfg).map((e) => {
          const span = Math.max(3, e.lastMedalYear - (e.firstMedalYear || e.lastMedalYear) + 1);
          return { ...e, span, value: r1(e.points / span) };
        });
        out.sort((a, b) => b.value - a.value || b.points - a.points);
        return assignRanks(out, (x) => x.value);
      },
    },
    titleStreak: {
      // consecutive golds in the world-level events (Olympics/Worlds, YOG) the athlete entered
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          // one row per event: whoever won any weight class there won the event (1906: two titles and an unplaced start at one Games)
          const per = new Map(); for (const r of rs) if (r.level === 1 || r.level === 2 || isYOG(r)) { const c = per.get(r.event_id); if (!c || (r.rank || 999) < (c.rank || 999)) per.set(r.event_id, r); }
          const ev = [...per.values()].sort(chrono);
          let best = 0, cur = 0, from = null, bestFrom = null, bestTo = null;
          for (const r of ev) {
            if (r.rank === 1) { if (!cur) from = r.year; cur++; if (cur > best) { best = cur; bestFrom = from; bestTo = r.year; } }
            else cur = 0;
          }
          if (best) out.push({ ...ident(rs), value: best, from: bestFrom, to: bestTo });
        }
        out.sort((a, b) => b.value - a.value || a.from - b.from);
        return assignRanks(out, (x) => x.value);
      },
    },
    careerSpan: {
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          const ys = rs.filter((r) => medalIndex(r.rank) >= 0).map((r) => r.year);
          if (!ys.length) continue;
          const span = Math.max(...ys) - Math.min(...ys);
          out.push({ ...ident(rs), value: span, from: Math.min(...ys), to: Math.max(...ys), medalYears: new Set(ys).size });
        }
        out.sort((a, b) => b.value - a.value || b.medalYears - a.medalYears);
        return assignRanks(out, (x) => x.value);
      },
    },
    weightKings: {
      // best athlete per weight class (by points within that class)
      run: (rows, cfg) => {
        const byW = new Map();
        for (const r of rows) { const w = r.weight_label || "?"; if (!byW.has(w)) byW.set(w, []); byW.get(w).push(r); }
        const out = [];
        for (const [w, rs] of byW) { const sc = scoreRows(rs, cfg); if (sc.length) out.push({ weight: w, ...sc[0], value: sc[0].points }); }
        const kg = (w) => parseFloat(String(w).replace(/[^\d.]/g, "")) || 999;
        out.sort((a, b) => kg(a.weight) - kg(b.weight));
        return out;
      },
    },
    versatility: {
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          const med = rs.filter((r) => medalIndex(r.rank) >= 0);
          if (!med.length) continue;
          const weights = new Set(med.map((r) => String(r.weight_label || "?").replace(/\.0 kg$/, " kg"))), styles = new Set(med.map((r) => styleKey(r.style)));
          const value = weights.size + styles.size - 1;
          if (value > 1) out.push({ ...ident(rs), value, weights: [...weights], styles: [...styles], medals: med.length });
        }
        out.sort((a, b) => b.value - a.value || b.medals - a.medals);
        return assignRanks(out, (x) => x.value);
      },
    },
    grandSlam: {
      // champion at all three world-level tiers: Olympics (YOG in the youth list), World Ch., continental Ch.
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          const g = rs.filter((r) => r.rank === 1);
          const og = g.filter((r) => r.level === 1 || isYOG(r)), wc = g.filter((r) => r.level === 2 && !isYOG(r)), cc = g.filter((r) => r.level === 3 && !isYOG(r));
          if (!og.length || !wc.length || !cc.length) continue;
          out.push({ ...ident(rs), value: og.length + wc.length + cc.length, og: og.length, wc: wc.length, cc: cc.length,
            from: Math.min(...g.map((r) => r.year)), to: Math.max(...g.map((r) => r.year)) });
        }
        out.sort((a, b) => b.value - a.value || b.og - a.og || b.wc - a.wc || a.name.localeCompare(b.name));
        return assignRanks(out, (x) => x.value);
      },
    },
    twoStyles: {
      // medals in both Greco-Roman and freestyle; the caller passes the rows of both styles.
      // value = the list's points earned in the two styles together (each style scored with its own weights)
      run: (rows, cfg) => {
        const gr = rows.filter((r) => styleKey(r.style) === "GR"), fs = rows.filter((r) => styleKey(r.style) === "FS");
        const pts = (rs) => new Map(scoreRows(rs, cfg).map((e) => [e.person_id, e.points]));
        const pg = pts(gr), pf = pts(fs), out = [];
        for (const rs of byPerson(rows).values()) {
          const med = rs.filter((r) => medalIndex(r.rank) >= 0);
          const mg = med.filter((r) => styleKey(r.style) === "GR").length, mf = med.filter((r) => styleKey(r.style) === "FS").length;
          if (!mg || !mf) continue;
          const id = rs[0].person_id, a = pg.get(id) || 0, b = pf.get(id) || 0;
          out.push({ ...ident(rs), value: r1(a + b), gr: mg, fs: mf, grPts: r1(a), fsPts: r1(b), gd: med.filter((r) => r.rank === 1).length });
        }
        out.sort((a, b) => b.value - a.value || b.gd - a.gd || a.name.localeCompare(b.name));
        return assignRanks(out, (x) => x.value);
      },
    },
    // Oldest / youngest senior medallists: one entry per athlete (their oldest / youngest medal). Senior lists only:
    // youth and veteran events are age-bound (Peter, 2026-12-23). Needs birth_date ("YYYY-MM-DD", or "YYYY" if only the year is known).
    oldestMedalists: { run: (rows) => ageCard(rows, 1), needs: "birth_date" },
    youngestMedalists: { run: (rows) => ageCard(rows, -1), needs: "birth_date" },
    ageRecords: {
      // youngest champions (value = age at title); needs birth_year
      run: (rows) => {
        const out = [];
        for (const r of rows) if (r.rank === 1 && r.birth_year) out.push({ person_id: r.person_id, name: r.name, nations: [r.nation], value: r.year - r.birth_year, year: r.year, event: r.event_name });
        out.sort((a, b) => a.value - b.value);
        return assignRanks(out, (x) => x.value);
      },
      needs: "birth_year",
    },
    eternalFourth: {
      run: (rows) => {
        const out = [];
        for (const rs of byPerson(rows).values()) {
          if (rs.some((r) => medalIndex(r.rank) >= 0)) continue;
          const n = rs.filter((r) => r.rank === 4 || r.rank === 5).length;
          if (n) out.push({ ...ident(rs), value: n });
        }
        out.sort((a, b) => b.value - a.value || a.name.localeCompare(b.name));
        return assignRanks(out, (x) => x.value);
      },
    },
    currentForm: {
      // points of the last 4 years (one Olympic cycle), relative to opts.refYear or the newest year in the data
      run: (rows, cfg, opts) => {
        const ref = (opts && opts.refYear) || rows.reduce((m, r) => Math.max(m, +r.year || 0), 0);
        return scoreRows(rows.filter((r) => r.year > ref - 4), cfg).map((e) => ({ ...e, value: e.points, from: ref - 3, to: ref }));
      },
    },
  };

  /** Run competition cards per category. cards = list of card ids (default: the defaultOn ones). */
  function competitionCards(rows, cfg, cards, opts) {
    cards = cards || Object.keys(COMP_CARDS).filter((k) => COMP_CARDS[k].defaultOn);
    const custom = isCustom(cfg);
    return partition(rows).map((p) => {
      const want = opts && opts.status ? Object.keys(COMP_CARDS) : cards.filter((c) => COMP_CARDS[c]);
      const full = Object.fromEntries(want.map((c) => [c, COMP_CARDS[c].run(p.rows, cfg, opts)]));
      return { list: p.list, group: p.group, key: p.key, custom, status: statusOf(full),
        cards: Object.fromEntries(cards.filter((c) => full[c]).map((c) => [c, top(full[c], opts && opts.limit)])) };
    });
  }

  // ------------------------------------------------------------------ bout cards
  const FINISH = /^(VFA|VIN|VSU|VSU1|VFO|VCA|FALL|TF|TECH)/i;
  function wilsonLower(w, n, z) { if (!n) return 0; z = z || 1.96; const p = w / n; return (p + z * z / (2 * n) - z * Math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n); }
  // qualif comes after the pool rounds (1.1–1.9; Olympics 2004) and before the round of 64; placing bouts before the medal bouts.
  const ROUND_ORDER = { qualif: 1.95, r64: 2, r32: 3, r16: 4, qf: 5, sf: 6, repechage: 7, classification: 7.99, bronze: 8, final: 9 };
  // Round rank inside one event. Pool rounds ("a | round 2", "Round 3", "repechage 1"), placing bouts ("final 3-4",
  // "Final 3-5") and "gold" are mapped too; anything unknown falls back to the sheet's match number.
  function roundRank(r) {
    r = String(r || "").trim().toLowerCase();
    if (ROUND_ORDER[r]) return ROUND_ORDER[r];
    let m = /^(?:[a-z] \| )?round (\d+)$/.exec(r); if (m) return 1 + Math.min(+m[1], 9) / 10;   // pool / old Olympic rounds
    if (/^[a-z] \| pool$/.test(r)) return 1;   // pool bout, round unknown
    if (/^classification/.test(r)) return ROUND_ORDER.classification;
    m = /^repechage\D*(\d+)?/.exec(r); if (m) return 7 + (+m[1] || 0) / 10;
    if (/^final 1-2$|^gold/.test(r)) return 9;
    if (/^final \d/.test(r) || /bronze/.test(r)) return 8;
    return 0;
  }
  // DB export since 2026-12-19 22:53: stage (qualif/r64/…/final, pool, round) + round_no; the raw round text stays in round
  const stageRank = (b) => b.stage ? (ROUND_ORDER[b.stage] || ((b.stage === "pool" || b.stage === "round") ? 1 + Math.min(+b.round_no || 0, 9) / 10 : roundRank(b.round))) : roundRank(b.round);
  const roundIx = (b) => b.order || stageRank(b) * 1e5 + (+b.match_no || 0);
  const boutChrono = (a, b) => String(a.date).localeCompare(String(b.date)) || roundIx(a) - roundIx(b);

  /**
   * Minimum data per never-mixed list (Peter, 2026-12-19: senior 20, youth 15, veteran 10 bouts). Elo uses the same
   * bout minimum as the win ratio; point averages half of it; finals: 5/5/4/3. A number in opts overrides every list.
   */
  const BOUT_MINIMUMS = {
    senior_world: { minBouts: 20, minEloBouts: 20, minAvgBouts: 10, minFinals: 5 },
    senior_other: { minBouts: 20, minEloBouts: 20, minAvgBouts: 10, minFinals: 5 },
    youth: { minBouts: 15, minEloBouts: 15, minAvgBouts: 8, minFinals: 4 },
    veteran: { minBouts: 10, minEloBouts: 10, minAvgBouts: 5, minFinals: 3 },
  };
  /** A card shows a ranking only with at least this many entries; otherwise it is switched off for that list. */
  const MIN_CARD_ENTRIES = 3;
  function minimumsFor(list, opts) {
    const base = BOUT_MINIMUMS[list] || BOUT_MINIMUMS.senior_world, o = {};
    for (const k of Object.keys(base)) { const v = opts && opts[k]; o[k] = v && typeof v === "object" ? (v[list] || base[k]) : (v || base[k]); }
    return o;
  }

  /** Each bout seen from both sides: {pid, opp, won, pf, pa, ...}. */
  const isNum = (x) => x !== null && x !== undefined && x !== "" && isFinite(+x);
  /**
   * The one definition of a bout's outcome, used by every card, the athlete page and the bout lists: "a" | "b" | "draw" | null.
   * No winner is a draw only when the source says so. Both disqualified / both forfeited (2DSQ, 2VFO, 2VIN) at 0-0 is not
   * a draw, and an unknown winner stays unknown: these bouts are listed but left out of every bout statistic.
   * The same holds when both sides are linked to one person (an identity error in the data): we cannot tell who won.
   */
  const outcome = (b) => (b.a_person != null && b.a_person === b.b_person) ? null : (b.winner === "a" || b.winner === "b") ? b.winner : /^(tie|draw|döntetlen|=)/i.test(String(b.win_type || b.result_raw || "").trim()) ? "draw" : null;
  const isDraw = (b) => outcome(b) === "draw";
  const known = (b) => outcome(b) !== null;
  /** One athlete's record over a list of bouts: {w, l, d, x (no result), n (all)}. */
  function boutRecord(bouts, pid) {
    const r = { w: 0, l: 0, d: 0, x: 0, n: bouts.length };
    for (const b of bouts) { const o = outcome(b); if (!o) r.x++; else if (o === "draw") r.d++; else if ((o === "a" ? b.a_person : b.b_person) === pid) r.w++; else r.l++; }
    return r;
  }
  // sides/perAthlete/elo are computed once per bouts array (all cards of one list share it)
  const memo = (fn) => { const m = new WeakMap(); return (arr, ...x) => { if (x.length && x[0] !== undefined) return fn(arr, ...x); if (!m.has(arr)) m.set(arr, fn(arr)); return m.get(arr); }; };
  const sides = memo(function sides(bouts) {
    const out = [];
    for (const b of bouts.filter(known).sort(boutChrono)) {
      // winner null = draw (old Olympic bouts): neither won nor lost. Missing scores stay null, not 0.
      const draw = b.winner !== "a" && b.winner !== "b", aw = b.winner === "a", hasPts = isNum(b.a_pts) && isNum(b.b_pts);
      out.push({ b, pid: b.a_person, name: b.a_name, nation: b.a_nation, opp: b.b_person, oppName: b.b_name, won: aw, lost: !draw && !aw, draw, hasPts, pf: hasPts ? +b.a_pts : null, pa: hasPts ? +b.b_pts : null });
      out.push({ b, pid: b.b_person, name: b.b_name, nation: b.b_nation, opp: b.a_person, oppName: b.a_name, won: !draw && !aw, lost: aw, draw, hasPts, pf: hasPts ? +b.b_pts : null, pa: hasPts ? +b.a_pts : null });
    }
    return out;
  });
  const perAthlete = memo(function perAthlete(bouts) {
    const m = new Map();
    for (const s of sides(bouts)) { if (!m.has(s.pid)) m.set(s.pid, { person_id: s.pid, name: s.name, nations: new Set(), list: [] }); const a = m.get(s.pid); a.list.push(s); if (s.nation) a.nations.add(s.nation); if (!a.name && s.name) a.name = s.name; }
    for (const a of m.values()) a.nations = [...a.nations];
    return m;
  });
  const idOf = (a) => ({ person_id: a.person_id, name: a.name, nations: a.nations });

  const elo = memo(function elo(bouts, K) {
    K = K || 32;
    const r = new Map(), peak = new Map(), n = new Map(), giant = new Map();
    const get = (p) => (r.has(p) ? r.get(p) : 1500);
    for (const b of bouts.filter(known).sort(boutChrono)) {
      const ra = get(b.a_person), rb = get(b.b_person);
      const ea = 1 / (1 + Math.pow(10, (rb - ra) / 400));
      const sa = b.winner === "a" ? 1 : b.winner === "b" ? 0 : 0.5;
      if (sa && rb - ra >= 100) giant.set(b.a_person, (giant.get(b.a_person) || 0) + 1);
      if (sa === 0 && ra - rb >= 100) giant.set(b.b_person, (giant.get(b.b_person) || 0) + 1);
      r.set(b.a_person, ra + K * (sa - ea)); r.set(b.b_person, rb + K * ((1 - sa) - (1 - ea)));
      for (const p of [b.a_person, b.b_person]) { n.set(p, (n.get(p) || 0) + 1); peak.set(p, Math.max(peak.get(p) || 0, r.get(p))); }
    }
    return { rating: r, peak, n, giant };
  });

  const BOUT_CARDS = {
    unbeatenStreak: {
      defaultOn: true,
      run: (bouts, opts) => {
        // Peter, 2026-12-25: a streak ends at a recorded loss, or at an event the athlete entered but did not win.
        // An event won with bouts missing from the data does not end it. breaks: person_id -> [{event_id,date}] (streakBreaks).
        const breaks = (opts && opts.streakBreaks) || (opts && opts.placements && breakMap(streakBreaks(opts.placements, bouts))) || new Map();
        const out = [];
        for (const a of perAthlete(bouts).values()) {
          const mine = breaks.get(a.person_id) || [], here = new Set(a.list.map((s) => s.b.event_id));
          const at = new Set(mine.filter((e) => here.has(e.event_id)).map((e) => e.event_id));               // cut after the last known bout there
          const g = mine.filter((e) => !here.has(e.event_id)).map((e) => String(e.date)).sort();              // none of the bouts known: cut at its date
          const last = new Map(); a.list.forEach((s, i) => { if (at.has(s.b.event_id)) last.set(s.b.event_id, i); });
          let best = 0, cur = 0, start = null, bs = null, be = null, gi = 0, cut = 0, run = [], ids = [];
          a.list.forEach((s, i) => {
            while (gi < g.length && g[gi] < String(s.b.date)) { if (cur) cut++; cur = 0; gi++; }
            if (s.won) { if (!cur) { start = s.b.date; run = []; } cur++; run.push(s.b.bout_id); if (cur > best) { best = cur; bs = start; be = s.b.date; ids = run.slice(); } }
            else if (s.lost) cur = 0;
            else if (cur) run.push(s.b.bout_id);
            if (last.get(s.b.event_id) === i) { if (cur) cut++; cur = 0; }
          });
          if (!best) continue;
          out.push({ ...idOf(a), value: best, from: bs, to: be, gapCuts: cut, ids });
        }
        out.sort((x, y) => y.value - x.value || String(x.from).localeCompare(String(y.from)));
        return assignRanks(out, (x) => x.value);
      },
    },
    winRatio: {
      defaultOn: true,
      run: (bouts, opts) => {
        const min = (opts && opts.minBouts) || 20, out = [];
        for (const a of perAthlete(bouts).values()) {
          const dec = a.list.filter((s) => !s.draw), n = dec.length, w = dec.filter((s) => s.won).length;
          const d = a.list.length - n;
          if (n >= min) out.push({ ...idOf(a), wins: w, losses: n - w, draws: d, bouts: n + d, ratio: r1(w / n), value: Math.round(1000 * w / n) / 10 });
        }
        // Order by the real ratio (Peter, 2026-12-19); equal ratio: more decided bouts first.
        out.sort((x, y) => y.wins / (y.wins + y.losses) - x.wins / (x.wins + x.losses) || (y.wins + y.losses) - (x.wins + x.losses));
        return assignRanks(out, (x) => x.value);
      },
    },
    mostWins: {
      run: (bouts) => {
        const out = [...perAthlete(bouts).values()].map((a) => ({ ...idOf(a), value: a.list.filter((s) => s.won).length, bouts: a.list.length })).filter((x) => x.value);
        out.sort((x, y) => y.value - x.value || x.bouts - y.bouts);
        return assignRanks(out, (x) => x.value);
      },
    },
    avgScored: {
      run: (bouts, opts) => avgCard(bouts, opts, (s) => s.pf, true),
    },
    avgConceded: {
      run: (bouts, opts) => avgCard(bouts, opts, (s) => s.pa, false),
    },
    avgMargin: {
      run: (bouts, opts) => avgCard(bouts, opts, (s) => s.pf - s.pa, true, (s) => s.won),
    },
    finisher: {
      run: (bouts) => {
        const out = [];
        for (const a of perAthlete(bouts).values()) {
          const wins = a.list.filter((s) => s.won), fin = wins.filter((s) => FINISH.test(s.b.win_type || ""));
          if (fin.length) out.push({ ...idOf(a), value: fin.length, falls: fin.filter((s) => /^(VFA|VIN|FALL)/i.test(s.b.win_type)).length, ratio: r1(fin.length / wins.length) });
        }
        out.sort((x, y) => y.value - x.value || y.ratio - x.ratio);
        return assignRanks(out, (x) => x.value);
      },
    },
    shutouts: {
      run: (bouts) => {
        const out = [];
        for (const a of perAthlete(bouts).values()) {
          let n = 0, cur = 0, best = 0;
          for (const s of a.list) { if (!s.hasPts) continue; if (s.won && s.pa === 0) { n++; cur++; best = Math.max(best, cur); } else cur = 0; }
          if (n) out.push({ ...idOf(a), value: n, longest: best });
        }
        out.sort((x, y) => y.value - x.value || y.longest - x.longest);
        return assignRanks(out, (x) => x.value);
      },
    },
    elo: {
      defaultOn: true,
      run: (bouts, opts) => {
        const e = elo(bouts), min = (opts && opts.minEloBouts) || 10, ath = perAthlete(bouts), out = [];
        for (const [p, pk] of e.peak) if (e.n.get(p) >= min) out.push({ ...idOf(ath.get(p)), value: Math.round(pk), current: Math.round(e.rating.get(p)), bouts: e.n.get(p) });
        out.sort((x, y) => y.value - x.value);
        return assignRanks(out, (x) => x.value);
      },
    },
    giantKiller: {
      run: (bouts) => {
        const e = elo(bouts), ath = perAthlete(bouts), out = [];
        for (const [p, n] of e.giant) out.push({ ...idOf(ath.get(p)), value: n });
        out.sort((x, y) => y.value - x.value);
        return assignRanks(out, (x) => x.value);
      },
    },
    rivalries: {
      run: (bouts) => {
        const m = new Map();
        for (const b of bouts) {
          const [x, y] = [b.a_person, b.b_person].sort();
          const k = x + "|" + y;
          if (!m.has(k)) m.set(k, { a: x, b: y, aName: null, bName: null, aWins: 0, bWins: 0 });
          const r = m.get(k), wid = b.winner === "a" ? b.a_person : b.b_person;
          r.aName = r.aName || (x === b.a_person ? b.a_name : b.b_name); r.bName = r.bName || (y === b.a_person ? b.a_name : b.b_name);
          if (!known(b)) continue;
          if (b.winner !== "a" && b.winner !== "b") r.draws = (r.draws || 0) + 1; else if (wid === x) r.aWins++; else r.bWins++;
        }
        const out = [...m.values()].map((r) => ({ ...r, name: `${r.aName} – ${r.bName}`, value: r.aWins + r.bWins + (r.draws || 0) })).filter((r) => r.value > 1);
        out.sort((x, y) => y.value - x.value);
        return assignRanks(out, (x) => x.value);
      },
    },
    finalsKing: {
      run: (bouts, opts) => {
        const min = (opts && opts.minFinals) || 5, out = [];
        for (const a of perAthlete(bouts).values()) {
          const f = a.list.filter((s) => isFinal(s.b));
          if (f.length >= min) { const w = f.filter((s) => s.won).length; out.push({ ...idOf(a), value: r1(w / f.length), won: w, finals: f.length }); }
        }
        out.sort((x, y) => y.value - x.value || y.won - x.won);
        return assignRanks(out, (x) => x.value);
      },
    },
    fastestWins: {
      run: (bouts) => {
        const out = [];
        for (const s of sides(bouts)) if (s.won && isNum(s.b.duration_s) && +s.b.duration_s > 0) out.push({ person_id: s.pid, name: s.name, nations: [s.nation], value: s.b.duration_s, opponent: s.oppName, date: s.b.date, event: s.b.event_name });
        out.sort((x, y) => x.value - y.value);
        return assignRanks(out, (x) => x.value);
      },
      needs: "duration_s",
    },
  };

  function avgCard(bouts, opts, f, desc, filt) {
    const min = (opts && opts.minAvgBouts) || 10, out = [];
    for (const a of perAthlete(bouts).values()) {
      const l = a.list.filter((s) => s.hasPts && (!filt || filt(s)));
      if (l.length >= min) out.push({ ...idOf(a), value: r1(l.reduce((s, x) => s + f(x), 0) / l.length), bouts: l.length });
    }
    out.sort((x, y) => (desc ? y.value - x.value : x.value - y.value) || y.bouts - x.bouts);
    return assignRanks(out, (x) => x.value);
  }

  /** Run bout cards per never-mixed category. */
  function boutCards(bouts, cards, opts) {
    bouts = dedupeBouts(bouts);
    cards = cards || Object.keys(BOUT_CARDS).filter((k) => BOUT_CARDS[k].defaultOn);
    const parts = new Map();
    for (const b of bouts) {
      const c = categorize(b); if (!c) continue;
      const key = c.list + ":" + c.group;
      if (!parts.has(key)) parts.set(key, { list: c.list, group: c.group, key, bouts: [] });
      parts.get(key).bouts.push(b);
    }
    const gi = (g) => { const i = GROUP_ORDER.indexOf(g); return i < 0 ? 99 : i; };
    return [...parts.values()]
      .sort((a, b) => LIST_ORDER.indexOf(a.list) - LIST_ORDER.indexOf(b.list) || gi(a.group) - gi(b.group))
      .map((p) => {
        const o = { ...(opts || {}), ...minimumsFor(p.list, opts) };
        const inList = (r) => { const c = categorize(r); return c && c.list === p.list; };
        if (opts && opts.breakRows) o.streakBreaks = breakMap(opts.breakRows.filter(inList));
        else if (opts && opts.placements && !opts.streakBreaks) o.streakBreaks = breakMap(streakBreaks(opts.placements.filter(inList), p.bouts));
        const want = opts && opts.status ? Object.keys(BOUT_CARDS) : cards.filter((c) => BOUT_CARDS[c]);
        const full = Object.fromEntries(want.map((c) => [c, BOUT_CARDS[c].run(p.bouts, o)]));
        return { list: p.list, group: p.group, key: p.key, minimums: minimumsFor(p.list, opts), bouts: p.bouts.length,
          status: statusOf(full),
          cards: Object.fromEntries(cards.filter((c) => full[c]).map((c) => [c, top(full[c], opts && opts.limit)])) };
      });
  }
  /** {card: {entries, ok}}: ok = the card has a real ranking (at least MIN_CARD_ENTRIES entries) in this list. */
  function statusOf(full) {
    return Object.fromEntries(Object.entries(full).map(([c, arr]) => [c, { entries: arr.length, ok: arr.length >= MIN_CARD_ENTRIES }]));
  }
  /** Cards that make sense for at least one visible list: {card: true/false}. parts = boutCards/competitionCards output with status. */
  function cardAvailability(parts) {
    const out = {};
    for (const p of parts || []) for (const [c, s] of Object.entries(p.status || {})) out[c] = !!(out[c] || s.ok);
    return out;
  }

  /** Coverage: how many of the (filtered) events / divisions have bout data. */
  function boutCoverage(placements, bouts) {
    const withBouts = new Set(bouts.map((b) => b.event_id));
    const divKey = (x) => x.event_id + "|" + x.weight_label;
    const divWithBouts = new Set(bouts.map(divKey));
    const events = new Map(), divs = new Set();
    for (const r of placements) { events.set(r.event_id, r); divs.add(divKey(r)); }
    const byLevel = {};
    for (const [id, r] of events) {
      const k = r.level; byLevel[k] = byLevel[k] || { events: 0, withBouts: 0 };
      byLevel[k].events++; if (withBouts.has(id)) byLevel[k].withBouts++;
    }
    const nEv = events.size, nEvB = [...events.keys()].filter((id) => withBouts.has(id)).length;
    const nDivB = [...divs].filter((d) => divWithBouts.has(d)).length;
    return { events: nEv, eventsWithBouts: nEvB, eventShare: nEv ? r1(nEvB / nEv) : 0,
             divisions: divs.size, divisionsWithBouts: nDivB, divisionShare: divs.size ? r1(nDivB / divs.size) : 0, byLevel };
  }

  /**
   * Events that end an unbeaten streak although no loss is recorded: the athlete entered (has a placement, or a bout in a
   * weight class whose winner is known) but did not win. Without a placement, a recorded win in the final counts as winning. One row per athlete and event, with the event's own fields.
   */
  function streakBreaks(placements, bouts) {
    const k = (p, e) => p + "|" + e, div = (x) => x.event_id + "|" + (x.division_id ?? x.weight_label), won = new Set(), lost = new Set(), placed = new Set(placements.map((r) => k(r.person_id, r.event_id))), decided = new Set(), rows = new Map();
    for (const r of placements) if (r.rank === 1) { won.add(k(r.person_id, r.event_id)); decided.add(div(r)); }
    for (const s of sides(bouts)) { if (s.lost) lost.add(k(s.pid, s.b.event_id)); if (s.won && isFinal(s.b) && !placed.has(k(s.pid, s.b.event_id))) won.add(k(s.pid, s.b.event_id)); }
    const add = (p, x) => { const i = k(p, x.event_id); if (p != null && !won.has(i) && !lost.has(i) && !rows.has(i)) rows.set(i, { person_id: p, event_id: x.event_id, event_name: x.event_name, date: x.date || String(x.year), year: x.year, style: x.style, style_group: x.style_group, age_group: x.age_group, level: x.level, continent: x.continent }); };
    for (const r of placements) add(r.person_id, r);
    for (const s of sides(bouts)) if (decided.has(div(s.b))) add(s.pid, s.b);
    return [...rows.values()];
  }
  function breakMap(rows) { const m = new Map(); for (const r of rows) { if (!m.has(r.person_id)) m.set(r.person_id, []); m.get(r.person_id).push({ event_id: r.event_id, date: r.date }); } return m; }

  // ------------------------------------------------------------------ drill-down, athlete page, cross-age
  /**
   * Rows behind any number on the page. q: {person_id, nation, list, tier, medal (0 gold,1 silver,2 bronze),
   * rank, weight_label, event_id, year}. Newest first.
   */
  function drill(rows, q) {
    q = q || {};
    return rows.filter((r) => {
      const c = categorize(r);
      if (q.list && (!c || c.list !== q.list)) return false;
      if (q.tier && (!c || tierOf(r, c) !== q.tier)) return false;
      if (q.medal != null && medalIndex(r.rank) !== q.medal) return false;
      if (q.medals && medalIndex(r.rank) < 0) return false;
      if (q.rank != null && r.rank !== q.rank) return false;
      for (const k of ["person_id", "nation", "weight_label", "event_id", "year"]) if (q[k] != null && r[k] !== q[k]) return false;
      return true;
    }).sort((a, b) => chrono(b, a));
  }

  /** Bouts behind a number: q {person_id, opponent, event_id, won (true/false), round}. Newest first. */
  function drillBouts(bouts, q) {
    q = q || {};
    return bouts.filter((b) => {
      const inA = b.a_person === q.person_id, inB = b.b_person === q.person_id;
      if (q.person_id != null && !inA && !inB) return false;
      if (q.opponent != null && !((inA && b.b_person === q.opponent) || (inB && b.a_person === q.opponent))) return false;
      if (q.won != null && q.person_id != null && (b.winner === (inA ? "a" : "b")) !== q.won) return false;
      if (q.event_id != null && b.event_id !== q.event_id) return false;
      if (q.round != null && String(b.round).toLowerCase() !== q.round) return false;
      return true;
    }).sort((a, b) => boutChrono(b, a));
  }

  /**
   * Everything about one athlete: their place in each never-mixed list, all results, bout record.
   * allRows should be the unfiltered data so the athlete's rank is the real one.
   */
  function athleteProfile(allRows, bouts, person_id, cfg) {
    const mine = allRows.filter((r) => r.person_id === person_id);
    if (!mine.length) return null;
    const lists = [];
    for (const p of partition(allRows)) {
      if (!p.rows.some((r) => r.person_id === person_id)) continue;
      const board = scoreRows(p.rows, cfg), e = board.find((x) => x.person_id === person_id);
      lists.push({ list: p.list, group: p.group, key: p.key, rank: e ? e.rank : null, of: board.length, entry: e || null });
    }
    const my = (bouts || []).filter((b) => b.a_person === person_id || b.b_person === person_id);
    const rec = { bouts: my.length, wins: 0, losses: 0, draws: 0, pf: 0, pa: 0 };
    for (const b of my) { const a = b.a_person === person_id; if (!known(b)) { rec.unknown = (rec.unknown || 0) + 1; continue; } if (b.winner !== "a" && b.winner !== "b") rec.draws++; else ((b.winner === "a") === a ? rec.wins++ : rec.losses++); rec.pf += +(a ? b.a_pts : b.b_pts) || 0; rec.pa += +(a ? b.b_pts : b.a_pts) || 0; }
    const ys = mine.map((r) => r.year);
    return { ...ident(mine), firstYear: Math.min(...ys), lastYear: Math.max(...ys), lists,
      results: mine.slice().sort((a, b) => chrono(b, a)), boutRecord: rec,
      ageGroups: [...new Set(mine.map((r) => String(r.age_group).toLowerCase()))] };
  }

  /**
   * Athletes with medals in more than one of youth / senior world-level / veteran.
   * The scores stay separate (never added up); sorted by senior points, then youth points.
   */
  function crossAge(rows, cfg) {
    const boards = {};
    for (const p of partition(rows)) if (p.list !== "senior_other") boards[p.list] = new Map(scoreRows(p.rows, cfg).map((e) => [e.person_id, e]));
    const ids = new Set(); for (const m of Object.values(boards)) for (const k of m.keys()) ids.add(k);
    const out = [];
    for (const id of ids) {
      const parts = {};
      for (const [l, m] of Object.entries(boards)) { const e = m.get(id); if (e && e.totalMedals) parts[l] = { rank: e.rank, points: e.points, g: e.golds, s: e.silvers, b: e.bronzes }; }
      if (Object.keys(parts).length < 2) continue;
      const any = ["senior_world", "youth", "veteran"].map((l) => boards[l] && boards[l].get(id)).find(Boolean);
      out.push({ person_id: id, name: any.name, nations: any.nations, youth: parts.youth || null, senior: parts.senior_world || null, veteran: parts.veteran || null,
        path: ["youth", "senior_world", "veteran"].filter((l) => parts[l]) });
    }
    out.sort((a, b) => ((b.senior && b.senior.points) || 0) - ((a.senior && a.senior.points) || 0) || ((b.youth && b.youth.points) || 0) - ((a.youth && a.youth.points) || 0));
    return assignRanks(out, (x) => ((x.senior && x.senior.points) || 0) * 1e4 + ((x.youth && x.youth.points) || 0));
  }

  /**
   * Plain-language weighting logic of one list, from the config in use (default or custom).
   * Shown visibly wherever weighted points appear. Returns [{label, text}].
   */
  function weightingNotes(list, cfg, lang) {
    cfg = normalizeConfig(cfg).config;
    const t = I18N[lang] || I18N.hu, w = t.wn, n = (x) => String(x).replace(".", lang === "hu" ? "," : ".");
    const trip = (k) => `${t.tier[k]} ${cfg.pts[k].map(n).join("/")}`;
    const str = (s) => Object.entries(cfg.contStrength[s]).map(([k, v]) => `${k === "PAN" ? "AME" : k} ${n(v)}`).join(" · ");
    const out = [];
    if (list === "senior_world" || list === "youth" || list === "veteran") {
      const tiers = list === "youth" ? ["youthOlympic", "world", "continental"] : list === "veteran" ? ["world", "continental"] : ["olympic", "world", "continental"];
      out.push({ label: w.medals, text: tiers.map(trip).join(" · ") });
      out.push({ label: w.strength, text: `${w.gr}: ${str("GR")}; ${w.fs}: ${str("FS")}; ${w.ww}: ${str("WW")}` });
      out.push({ label: w.decay, text: w.decayText(cfg.decay.after, Math.round(cfg.decay.factor * 100)) });
      if (list === "youth") { out.push({ label: w.youth, text: Object.entries(cfg.youthAge).map(([k, v]) => `${k.toUpperCase()} ${n(v)}`).join(" · ") }); out.push({ label: w.oldYouth, text: w.oldYouthText }); }
    } else if (list === "senior_other") {
      out.push({ label: w.medals, text: ["contGames", "rankingSeries", "otherIntl"].map(trip).join(" · ") });
      out.push({ label: w.strength, text: w.strengthGames });
    }
    if (cfg.place45 > 0) out.push({ label: w.place45, text: n(cfg.place45) });
    if (cfg.fieldSize) out.push({ label: w.field, text: w.fieldText });
    out.push({ label: w.tie, text: w.tieText });
    return out;
  }
  /** One-line method of a card (how its value is computed), for the card footer. */
  function cardMethod(card, lang) { const m = (I18N[lang] || I18N.hu).method; return m[card] || ""; }

  // ------------------------------------------------------------------ i18n
  const I18N = {
    hu: {
      list: { senior_world: "Felnőtt világversenyek", senior_other: "Felnőtt egyéb nemzetközi versenyek", youth: "Utánpótlás", veteran: "Veterán" },
      group: { senior: "Felnőtt", youth: "Utánpótlás", veteran: "Veterán" }, age: { u23: "U23", u20: "U20", u17: "U17", u15: "U15", u18: "U18", u16: "U16", junior: "Junior (1997 előtt)", espoir: "Espoir (1997 előtt)", cadet: "Kadet (1997 előtt)", senior: "Felnőtt", veteran: "Veterán" },
      listNote: { senior_other: "Nem világverseny: kontinentális játékok, Ranking Series, világkupa és egyéb tornák, saját pontskálán." },
      custom: "Egyedi pontozás", customNote: "Ez a rangsor a látogató által módosított súlyokkal készült, nem a hivatalos pontrendszerrel.", reset: "Visszaállítás alapra",
      tier: { olympic: "Olimpia", world: "Világbajnokság", continental: "Kontinensbajnokság", contGames: "Kontinentális játékok", rankingSeries: "Ranking Series", otherIntl: "Egyéb nemzetközi verseny", youthOlympic: "Ifjúsági Olimpia" },
      place45: "4–5. hely pontja", youthAge: "Utánpótlás korosztály-szorzók", decay: "Csökkenő érték a kontinensérmeknél", fieldSize: "Mezőnyméret-szorzó", strength: "Kontinens-erősség", on: "be", off: "ki",
      cards: {
        points: "Összesített pontrangsor", medalTable: "Éremtábla", nations: "Országok rangsora", olympicLegends: "Olimpiai legendák", worldTitles: "Világbajnoki címek",
        dominance: "Dominancia", titleStreak: "Címsorozat", careerSpan: "Hosszú pálya", weightKings: "Súlycsoport-uralkodók", versatility: "Több súlycsoportban sikeres", grandSlam: "Mindent megnyert", twoStyles: "Két fogásnem mestere", oldestMedalists: "Legidősebb érmesek", youngestMedalists: "Legfiatalabb érmesek",
        ageRecords: "Legfiatalabb bajnokok", eternalFourth: "Örök negyedik", currentForm: "Aktuális forma",
        unbeatenStreak: "Leghosszabb veretlenségi sorozat", winRatio: "Győzelmi arány", mostWins: "Legtöbb győzelem", avgScored: "Támadógép", avgConceded: "Fal",
        avgMargin: "Pontkülönbség", finisher: "Befejező", shutouts: "Kapott pont nélkül", elo: "Erő-rangsor (Elo)", giantKiller: "Óriásölő", rivalries: "Nagy párharcok",
        finalsKing: "Döntők királya", fastestWins: "Leggyorsabb győzelmek",
      },
      incomplete: "hiányos mérkőzésadat",
      wn: { medals: "Érempontok (arany/ezüst/bronz)", strength: "Kontinens-erősség szorzó", gr: "kötött", fs: "szabad", ww: "női",
        decay: "Sok kontinensérem", decayText: (a, f) => `a legjobb ${a} kontinensérem teljes értékű, a többi ${f}%`,
        youth: "Korosztály-szorzó", oldYouth: "1997 előtti korosztályok", oldYouthText: "U18 és kadet: az U17 szorzója; U16: az U15 szorzója; junior és espoir (Eb, korhatár nem ismert): az U20 szorzója", place45: "4–5. hely pontja (VB-arany arányában)", field: "Mezőnyméret-szorzó", fieldText: "0,9–1,1 a nevezői létszám szerint, csak ahol ismert",
        strengthGames: "kontinentális játékoknál ugyanaz, mint a kontinensbajnokságnál", tie: "Holtverseny", tieText: "több olimpiai arany, majd VB-arany, majd összes érem, majd a korábbi utolsó érem",
        title: "Súlyozási logika", subjective: "Ezek a súlyok szakmai becslésen alapulnak, nem mért értékek." },
      method: { points: "Súlyozott pontszám a fenti súlyozási logika szerint.", medalTable: "Súlyozás nélkül: arany, majd ezüst, majd bronz.", nations: "Az ország versenyzőinek súlyozott pontjai összesen (a csökkenő érték itt nem érvényes).",
        olympicLegends: "Csak az olimpiai (ifjúsági olimpiai) érmek súlyozott pontja.", worldTitles: "VB-aranyak száma, súlyozás nélkül.", dominance: "Súlyozott pont osztva az aktív évek számával (első és utolsó érem között, legalább 3).",
        titleStreak: "Egymást követő aranyak azokon az olimpiákon és VB-ken, ahol elindult. Súlyozás nélkül.", careerSpan: "Évek az első és az utolsó érem között. Súlyozás nélkül.", weightKings: "Súlycsoportonként a legtöbb súlyozott pont.",
        versatility: "Érmes súlycsoportok és fogásnemek száma. Súlyozás nélkül.", oldestMedalists: "Életkor a legidősebben szerzett éremnél, a verseny napján. Súlyozás nélkül.", youngestMedalists: "Életkor a legfiatalabban szerzett éremnél, a verseny napján. Súlyozás nélkül.", grandSlam: "Olimpiai, világ- és kontinensbajnoki arany is; az érték a három verseny aranyainak összege. Súlyozás nélkül.", twoStyles: "Kötöttfogásban és szabadfogásban is érem; az érték a két fogásnem pontjainak összege a lista pontrendszere szerint.", ageRecords: "Életkor a cím évében. Súlyozás nélkül.", eternalFourth: "4–5. helyek száma érem nélkül. Súlyozás nélkül.", currentForm: "Az utolsó 4 év súlyozott pontja.",
        unbeatenStreak: "Egymás utáni győzelmek a meglévő mérkőzésadatokban (döntetlen nem szakítja meg). A sorozat rögzített vereségnél szakad meg, vagy olyan versenynél, amelyen a versenyző indult, de nem nyerte meg.", winRatio: "Győzelmek aránya az eldöntött mérkőzésekből (döntetlen és ismeretlen kimenetel nélkül), csak a minimális mérkőzésszám felett. Holtversenynél a több mérkőzés áll elöl.", mostWins: "Győzelmek száma.", avgScored: "Szerzett pont mérkőzésenként.",
        avgConceded: "Kapott pont mérkőzésenként (kevesebb a jobb).", avgMargin: "Átlagos pontkülönbség a győzelmeknél.", finisher: "Tussal vagy technikai fölénnyel nyert mérkőzések.", shutouts: "Győzelmek kapott pont nélkül.",
        elo: "Elo-érték (kezdő 1500, K=32): erősebb ellenfél legyőzése többet ér. A csúcsérték számít.", giantKiller: "Győzelmek legalább 100 Elo-ponttal erősebb ellenfél ellen.", rivalries: "Egymás elleni mérkőzések száma.", finalsKing: "Megnyert döntők aránya.", fastestWins: "Győzelem ideje." },
    },
    en: {
      list: { senior_world: "Senior world-level events", senior_other: "Senior other international events", youth: "Youth", veteran: "Veterans" },
      group: { senior: "Senior", youth: "Youth", veteran: "Veterans" }, age: { u23: "U23", u20: "U20", u17: "U17", u15: "U15", u18: "U18", u16: "U16", junior: "Junior (before 1997)", espoir: "Espoir (before 1997)", cadet: "Cadet (before 1997)", senior: "Senior", veteran: "Veterans" },
      listNote: { senior_other: "Not world-level: continental games, Ranking Series, World Cup and other tournaments, on their own points scale." },
      custom: "Custom scoring", customNote: "This ranking uses weights changed by the visitor, not the official points system.", reset: "Reset to default",
      tier: { olympic: "Olympic Games", world: "World Championships", continental: "Continental Championships", contGames: "Continental games", rankingSeries: "Ranking Series", otherIntl: "Other international", youthOlympic: "Youth Olympic Games" },
      place45: "Points for 4th–5th", youthAge: "Youth age-group factors", decay: "Diminishing continental medals", fieldSize: "Field-size multiplier", strength: "Continent strength", on: "on", off: "off",
      cards: {
        points: "Overall points", medalTable: "Medal table", nations: "Nations", olympicLegends: "Olympic legends", worldTitles: "World titles",
        dominance: "Dominance", titleStreak: "Title streak", careerSpan: "Longevity", weightKings: "Weight-class kings", versatility: "Successful in several weight classes", grandSlam: "Won it all", twoStyles: "Master of both styles", oldestMedalists: "Oldest medallists", youngestMedalists: "Youngest medallists",
        ageRecords: "Youngest champions", eternalFourth: "Forever fourth", currentForm: "Current form",
        unbeatenStreak: "Longest unbeaten streak", winRatio: "Win ratio", mostWins: "Most wins", avgScored: "Scoring machine", avgConceded: "The wall",
        avgMargin: "Winning margin", finisher: "Finisher", shutouts: "Shutouts", elo: "Power rating (Elo)", giantKiller: "Giant killer", rivalries: "Great rivalries",
        finalsKing: "King of finals", fastestWins: "Fastest wins",
      },
      incomplete: "incomplete bout data",
      wn: { medals: "Medal points (gold/silver/bronze)", strength: "Continent strength factor", gr: "Greco", fs: "freestyle", ww: "women",
        decay: "Many continental medals", decayText: (a, f) => `the best ${a} continental medals count in full, the rest at ${f}%`,
        youth: "Age-group factor", oldYouth: "Age groups before 1997", oldYouthText: "U18 and cadet: the U17 factor; U16: the U15 factor; junior and espoir (European Championships, age limit unknown): the U20 factor", place45: "Points for 4th–5th (relative to a world gold)", field: "Field-size factor", fieldText: "0.9–1.1 by number of entries, only where known",
        strengthGames: "same as for continental championships at continental games", tie: "Ties", tieText: "more Olympic golds, then world golds, then total medals, then earlier last medal",
        title: "Weighting logic", subjective: "These weights are expert estimates, not measured values." },
      method: { points: "Weighted points, using the weighting logic above.", medalTable: "No weighting: gold, then silver, then bronze.", nations: "Sum of the nation's athletes' weighted points (no diminishing value here).",
        olympicLegends: "Weighted points of Olympic (Youth Olympic) medals only.", worldTitles: "Number of world titles, no weighting.", dominance: "Weighted points divided by active years (first to last medal, at least 3).",
        titleStreak: "Consecutive golds at the Olympics and Worlds the athlete entered. No weighting.", careerSpan: "Years between first and last medal. No weighting.", weightKings: "Most weighted points per weight class.",
        versatility: "Weight classes and styles with a medal. No weighting.", oldestMedalists: "Age at the medal won when oldest, on the event date. No weighting.", youngestMedalists: "Age at the medal won when youngest, on the event date. No weighting.", grandSlam: "Olympic, world and continental gold; the value is the sum of those golds. No weighting.", twoStyles: "Medals in both Greco-Roman and freestyle; the value is the points of the two styles under the list scoring.", ageRecords: "Age in the year of the title. No weighting.", eternalFourth: "4th–5th places without a medal. No weighting.", currentForm: "Weighted points of the last 4 years.",
        unbeatenStreak: "Consecutive wins in the bout data available (a draw does not end it). It ends at a recorded loss, or at an event the athlete entered but did not win.", winRatio: "Share of wins among decided bouts (draws and unknown outcomes left out), only above the minimum number of bouts. On equal ratio, more bouts rank higher.", mostWins: "Number of wins.", avgScored: "Points scored per bout.",
        avgConceded: "Points conceded per bout (fewer is better).", avgMargin: "Average margin in wins.", finisher: "Wins by fall or technical superiority.", shutouts: "Wins without conceding.",
        elo: "Elo rating (start 1500, K=32): beating stronger opponents is worth more. Peak value counts.", giantKiller: "Wins over opponents rated at least 100 Elo higher.", rivalries: "Bouts between the two.", finalsKing: "Share of finals won.", fastestWins: "Time of the win." },
    },
  };

  return {
    DEFAULT_CONFIG, LIMITS, TIER_CHAINS, I18N, COMP_CARDS, BOUT_CARDS,
    normalizeConfig, mergeConfig, configDiff, isCustom, describeCustom, encodeConfig, decodeConfig,
    categorize, tierOf, partition, continentOf, styleKey,
    scoreRows, leaderboards, competitionCards, boutCards, outcome, boutRecord, isFinal, boutCoverage, streakBreaks, cardAvailability, BOUT_MINIMUMS, MIN_CARD_ENTRIES, minimumsFor, roundRank, wilsonLower, elo,
    ageAt, ageRange, drill, drillBouts, athleteProfile, crossAge, medalIndex, weightingNotes, cardMethod, dedupe, dedupeBouts, dataChecks,
  };
});
