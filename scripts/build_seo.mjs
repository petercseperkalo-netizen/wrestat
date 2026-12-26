// Keresőbarát oldalak építése a kész dist/ mappából (az adatbázist nem érinti).
//  - dist/index.html, dist/{hu,en}/… : kezdőlap és menüpontok kész tartalommal; dist/404.html
//  - dist/_seo/: sablon + darabolt adatok, ebből adja ki a Worker a versenyzői és versenyoldalakat
//  - dist/robots.txt, dist/sitemap.xml és dist/sitemaps/*.xml
// Használat: node scripts/build_seo.mjs dist
import fs from "node:fs";
import path from "node:path";
import * as S from "../worker/seo.mjs";
const D = process.argv[2]; if (!D) throw new Error("dist mappa kell");
const rd = f => JSON.parse(fs.readFileSync(path.join(D, f), "utf8"));
const wr = (f, s) => { const p = path.join(D, f); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, s) };
const data = rd("data.json"), A = data.ath, EV = data.ev;

// ---------- sablon ----------
let tpl = fs.readFileSync(path.join(D, "index.html"), "utf8");
const once = (re, to) => { const n = (tpl.match(new RegExp(re.source, re.flags.replace("g", "") + "g")) || []).length; if (n !== 1) throw new Error(`a sablonban ${n} találat (1 kell): ${re}`); tpl = tpl.replace(re, () => to) };
once(/<html lang="hu"/, '<html lang="<!--SEO:LANG-->"');
once(/<title>Wrestat<\/title>/, '<base href="/">\n<!--SEO:HEAD-->');
once(/<meta name="claude:search"[^>]*>\n?/, "");
once(/<nav class="main" id="nav"><\/nav>/, '<nav class="main" id="nav"><!--SEO:NAV--></nav>');
once(/<nav id="tabbar" aria-label="Fő menü"><\/nav>/, '<nav id="tabbar" aria-label="Fő menü"><!--SEO:TAB--></nav>');
once(/(?<=<div class="loading" id="ld">[^<]*<\/div>)(?=<\/main>)/, "<!--SEO:VIEW-->");
once(/<\/head>/, "<style>.seo a{color:var(--acc)}.seo h2{font-size:22px;margin:22px 0 8px}.seo .seot{overflow-x:auto}.seo table{border-collapse:collapse;width:100%}.seo th,.seo td{text-align:left;padding:8px 10px 8px 0;border-bottom:1px solid var(--line);vertical-align:top}.seo .nr{list-style:none}.seo li{margin:3px 0}#view>.loading:not(:last-child){padding:14px;min-height:0}</style></head>");
wr("_seo/template.txt", tpl);

// ---------- versenyzők és versenyek összegyűjtése a teljes eredménylistákból ----------
const ath = new Map(), evs = new Map();
const at = id => { let a = ath.get(id); if (!a) ath.set(id, a = { n: A[id].n, c: A[id].c.filter(Boolean), r: [], w: [0, 0, 0] }); return a };
for (const f of fs.readdirSync(path.join(D, "res")).filter(f => /^\d{4}\.json$/.test(f)).sort()) {
  const Y = rd("res/" + f);
  for (const k in Y) {
    const i = k.indexOf("|"), eid = +k.slice(0, i), w = k.slice(i + 1); if (!EV[eid]) continue;
    if (!evs.has(eid)) evs.set(eid, { e: EV[eid], d: {} });
    if (Y[k].r.length) evs.get(eid).d[w] = Y[k].r;
    for (const [rank, p, nat] of Y[k].r) if (typeof p === "number" && A[p]) at(p).r.push([eid, w, rank, nat]);
    for (const b of Y[k].b) for (const [p, side] of [[b[1], "a"], [b[3], "b"]]) if (typeof p === "number" && A[p]) { const s = at(p).w; s[0]++; if (b[5] === "a" || b[5] === "b") s[b[5] === side ? 1 : 2]++ }
  }
}
for (const [id, a] of ath) if (!a.r.length) ath.delete(id);
for (const [id, v] of evs) if (!Object.keys(v.d).length) evs.delete(id);
const photos = new Map((fs.existsSync(path.join(D, "img/ph/photos.json")) ? rd("img/ph/photos.json") : []).map(p => [p.id, `${p.key}.${p.ext || "jpg"}`]));

// Indexelés: olimpikon, érmes vagy legalább 3 helyezéssel szereplő versenyző. A többinek is van oldala, de „noindex”:
// sok ezer egysoros oldal egy új domainnél a jó oldalak esélyét is rontaná.
// Szintén „noindex”, akinek csak U18-as vagy fiatalabb eredménye van, és az az utolsó 4 évből való (nagy eséllyel kiskorú).
const YOUNG = new Set(["u15", "u16", "u17", "u18", "cadet"]), last = data.stats.years[1];
let idx = 0, minor = 0;
for (const [id, a] of ath) {
  const worth = a.r.length >= 3 || a.r.some(r => (r[2] >= 1 && r[2] <= 3) || EV[r[0]][4] === 1);
  const young = a.r.every(r => YOUNG.has(EV[r[0]][3])) && a.r.some(r => +EV[r[0]][1].slice(0, 4) > last - 4);
  if (worth && young) minor++;
  if (!worth || young) a.x = 1; else idx++;
  if (data.rk[id]) a.k = data.rk[id];
  if (photos.has(id)) a.p = photos.get(id);
}
const shards = (m, size, make) => { const g = new Map(); for (const [id, v] of m) { const k = Math.floor(id / size); if (!g.has(k)) g.set(k, []); g.get(k).push([id, v]) } for (const [k, l] of g) make(k, l); return g.size };
const na = shards(ath, S.ATHLETE_SHARD, (k, l) => { const E = {}; for (const [, a] of l) for (const r of a.r) E[r[0]] = EV[r[0]]; wr(`_seo/a/${k}.json`, JSON.stringify({ A: Object.fromEntries(l), E })) });
const evM = new Map();
// Beolvasztott rekordok: régi azonosító -> [megmaradó azonosító, név]; a Worker ezekről a címekről 301-gyel a megmaradó adatlapra visz
let moved = 0, evMoved = 0; const mf = path.join(D, "merged.json");
if (fs.existsSync(mf)) {
  const g = new Map(), merged = rd("merged.json");
  for (const [o, t] of Object.entries(merged.a)) if (ath.has(t) && !ath.has(+o)) { const k = Math.floor(o / S.ATHLETE_SHARD); if (!g.has(k)) g.set(k, {}); g.get(k)[o] = [t, A[t].n]; moved++ }
  for (const [k, M] of g) { const f = `_seo/a/${k}.json`, j = fs.existsSync(path.join(D, f)) ? rd(f) : { A: {}, E: {} }; j.M = M; wr(f, JSON.stringify(j)) }
  // ugyanígy a kétszer szereplő versenyek: régi azonosító -> [megmaradó azonosító, a megmaradó verseny fejadatai]
  for (const [o, t] of Object.entries(merged.e)) if (evs.has(t) && !evs.has(+o)) { const k = Math.floor(o / S.EVENT_SHARD); if (!evM.has(k)) evM.set(k, {}); evM.get(k)[o] = [t, evs.get(t).e]; evMoved++ }
  fs.unlinkSync(mf);
}
const ne = shards(evs, S.EVENT_SHARD, (k, l) => { const N = {}; for (const [, v] of l) for (const w in v.d) for (const r of v.d[w]) if (typeof r[1] === "number" && A[r[1]]) N[r[1]] = A[r[1]].n; wr(`_seo/e/${k}.json`, JSON.stringify({ V: Object.fromEntries(l), N })) });

for (const [k, M] of evM) { const f = `_seo/e/${k}.json`, j = fs.existsSync(path.join(D, f)) ? rd(f) : { V: {}, N: {} }; j.M = M; wr(f, JSON.stringify(j)) }

// ---------- kezdőlap, menüpontok, 404 ----------
const top = { GR: [], FS: [], WW: [] };
for (const id in data.rk) if (ath.has(+id)) for (const [st, list, rk, , nat] of data.rk[id]) if (list === "senior_world" && rk) top[st].push([rk, +id, A[id].n, nat]);
for (const st in top) top[st].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
const major = [...evs].filter(([, v]) => v.e[3] === "senior" && v.e[4] <= 2).map(([id, v]) => [id, v.e]).sort((a, b) => b[1][1].localeCompare(a[1][1]));
const SD = { stats: data.stats, top, hun: data.hun.filter(id => ath.has(id)).map(id => [id, A[id].n]), ev: major };
wr("index.html", S.fill(tpl, S.viewPage("hu", "home", SD, true)));
for (const l of ["hu", "en"]) { wr(`${l}/index.html`, S.fill(tpl, S.viewPage(l, "home", SD))); for (const v of S.VIEWS) wr(S.viewPath(l, v).slice(1) + ".html", S.fill(tpl, S.viewPage(l, v, SD))) }
wr("404.html", S.fill(tpl, S.notFoundPage("en")));

// ---------- robots.txt és oldaltérkép ----------
// A nagy adatfájlokat a robotok nem tudják feldolgozni (a Googlebot fájlonként 2 MB-ig olvas); a tartalom a HTML-ben is benne van.
// Az AI-tanításra gyűjtő és a látogatót nem hozó, nagy forgalmú robotok ki vannak tiltva (a Cloudflare tűzfalszabálya is ezeket tiltja): minden versenyzői és versenyoldal egy Worker-kérés, és egy teljes letöltésük túllépi
// az ingyenes napi 100 000-es keretet. A keresőrobotok (Googlebot, Bingbot stb.) és a linkelőnézetek (facebookexternalhit) maradnak.
const BLOCKED_BOTS = ["ClaudeBot", "GPTBot", "CCBot", "meta-externalagent", "Bytespider", "MistralAI-Training", "meta-webindexer", "Epochal-Search", "SERankingBacklinksBot"];
wr("robots.txt", `User-agent: *\nDisallow: /api/\nDisallow: /data.json\nDisallow: /res/\nDisallow: /_seo/\n\n${BLOCKED_BOTS.map(b => `User-agent: ${b}\n`).join("")}Disallow: /\n\nSitemap: ${S.ORIGIN}/sitemap.xml\n`);
const files = [], LIM = 40000;
const map = (name, urls) => { for (let i = 0, n = 1; i < urls.length; i += LIM, n++) { const f = `sitemaps/${name}${urls.length > LIM ? "-" + n : ""}.xml`; wr(f, `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.slice(i, i + LIM).map(u => `<url><loc>${S.ORIGIN}${u}</loc></url>`).join("\n")}\n</urlset>\n`); files.push(f) } };
map("oldalak", ["/", ...["hu", "en"].flatMap(l => ["home", ...S.VIEWS].map(v => S.viewPath(l, v)))]);
for (const l of ["hu", "en"]) {
  map(`versenyek-${l}`, [...evs].map(([id, v]) => S.eventPath(l, id, v.e)));
  map(`versenyzok-${l}`, [...ath].filter(([, a]) => !a.x).map(([id, a]) => S.athletePath(l, id, a.n)));
}
wr("sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${files.map(f => `<sitemap><loc>${S.ORIGIN}/${f}</loc></sitemap>`).join("\n")}\n</sitemapindex>\n`);
console.log(`SEO: ${ath.size} versenyző (${idx} indexelhető, ${minor} friss U18-as érdemi eredménnyel, noindex), ${evs.size} verseny, ${na}+${ne} adatdarab, ${files.length} oldaltérkép, ${moved} átirányított régi versenyzői és ${evMoved} versenycím`);
