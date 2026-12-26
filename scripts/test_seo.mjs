// Ellenőrzés: az alkalmazás (index.html) és a keresőbarát oldalak (worker/seo.mjs) ugyanazokat a webcímeket képezik-e,
// és minden oldaltérképbeli cím megtalálható-e az adatdarabokban. Használat: node scripts/test_seo.mjs dist
import fs from "node:fs";
import assert from "node:assert";
import * as S from "../worker/seo.mjs";
const D = process.argv[2], html = fs.readFileSync(D + "/index.html", "utf8"), rd = f => JSON.parse(fs.readFileSync(`${D}/${f}`, "utf8"));
const src = [/const PT=.*?;\n/, /const slug=.*?;\n/, /function nice\(n\)\{.*\}\n/].map(re => { const m = re.exec(html); assert(m, "nincs meg: " + re); return m[0] }).join("");
const C = new Function(src + "return {PT,slug,nice}")();
assert.deepStrictEqual(C.PT, S.PATHS);
const { ath, ev } = rd("data.json");
for (const id in ath) assert.strictEqual(C.slug(C.nice(ath[id].n)), S.slug(S.nice(ath[id].n)));
const cache = new Map(), shard = (k, n) => { const f = `_seo/${k}/${n}.json`; if (!cache.has(f)) cache.set(f, rd(f)); return cache.get(f) };
let n = 0; const seen = new Set();
for (const f of fs.readdirSync(D + "/sitemaps")) for (const [, u] of fs.readFileSync(`${D}/sitemaps/${f}`, "utf8").matchAll(/<loc>https:\/\/wrestat\.com([^<]*)<\/loc>/g)) {
  assert(!seen.has(u), "ismétlődő cím: " + u); seen.add(u); n++;
  const m = /^\/(hu|en)\/(versenyzo|athlete|verseny|event)\/(\d+)/.exec(u);
  if (!m) { assert(fs.existsSync(D + (u.endsWith("/") ? u + "index.html" : u + ".html")), u); continue }
  const [, l, k, id] = m, isA = k === "versenyzo" || k === "athlete", j = shard(isA ? "a" : "e", Math.floor(id / (isA ? S.ATHLETE_SHARD : S.EVENT_SHARD)));
  const p = isA ? S.athletePage(l, +id, j.A[id], j.E) : S.eventPage(l, +id, j.V[id], j.N);
  assert.strictEqual(p.path, u); assert(!p.noindex, u);
  assert(!/\b(undefined|NaN|null)\b/.test(p.title + p.desc) && !/>(undefined|NaN|null)</.test(p.html), u);
}
let mv = 0; // átirányítások: a cél létező adatlap, és nem irányít tovább
for (const f of fs.readdirSync(D + "/_seo/a")) { const j = rd("_seo/a/" + f); for (const o in j.M || {}) { const [t, nm] = j.M[o], k = shard("a", Math.floor(t / S.ATHLETE_SHARD)); assert(!j.A[o] && k.A[t]?.n === nm && !k.M?.[t], "hibás átirányítás: " + o); mv++ } }
for (const f of fs.readdirSync(D + "/_seo/e")) { const j = rd("_seo/e/" + f); for (const o in j.M || {}) { const [t, e] = j.M[o], k = shard("e", Math.floor(t / S.EVENT_SHARD)); assert(k.V[t] && !j.V[o] && !k.M?.[t], "hibás átirányítás (verseny): " + o); assert.deepStrictEqual(k.V[t].e, e); mv++ } }
console.log(`SEO-ellenőrzés rendben: ${n} cím, ${mv} átirányítás`);
