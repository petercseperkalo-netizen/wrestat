// Wrestat Cloudflare Worker: a statikus oldalt az ASSETS szolgálja ki; a Worker az /api/* és a versenyzői/versenycímek kéréseit kapja.
//  GET /hu/versenyzo/…, /en/athlete/…, /hu/verseny/…, /en/event/… – kész tartalmú oldalak a keresőknek (worker/seo.mjs, adatok: dist/_seo/).
//  POST /api/contact  – kapcsolati űrlap: csapdamező, minimális kitöltési idő, Turnstile, IP-alapú korlát, majd email a készítőnek.
//  POST /api/submit   – eredménylista vagy fotó beküldése: ugyanaz a szűrés, a fájlok e-mail-mellékletként mennek a készítőnek.
//                       A Worker semmit nem tárol és semmit nem tesz ki az oldalra: ami kikerül, azt a készítő jóváhagyása után kézzel vesszük fel.
//  POST /api/notify   – a heti GitHub Actions futás értesítője (Bearer NOTIFY_TOKEN), email a készítőnek.
// A címzett cím csak a send_email binding beállításában szerepel (a deploy a GitHub secretből írja be), az oldalon soha.

import * as S from "./seo.mjs";

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const clip = (s, n) => String(s ?? "").replace(/\r/g, "").slice(0, n);
const FROM = { email: "noreply@wrestat.com", name: "Wrestat" };

const line = (s, n) => clip(s, n).replace(/[\x00-\x1f\x7f]+/g, " ").trim();
const validEmail = s => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(s);

async function limited(req, env) {
  if (!env.CONTACT_LIMIT) return false;
  const { success } = await env.CONTACT_LIMIT.limit({ key: "c:" + (req.headers.get("cf-connecting-ip") || "") });
  return !success;
}
async function human(req, env, token) {
  const ip = req.headers.get("cf-connecting-ip") || "", fd = new FormData();
  fd.append("secret", env.TURNSTILE_SECRET || "");
  fd.append("response", clip(token, 4096));
  if (ip) fd.append("remoteip", ip);
  const tv = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: fd }).then(r => r.json()).catch(() => ({}));
  return !!tv.success;
}
async function mail(env, msg) {
  try {
    await env.MAIL.send({ to: env.MAIL_TO, from: FROM, ...msg });
    return json({ ok: true });
  } catch (e) {
    console.log("mail error", e && e.code, e && e.message);
    return json({ ok: false, error: "server" }, 502);
  }
}

async function contact(req, env) {
  let b;
  try { b = await req.json(); } catch { return json({ ok: false, error: "invalid" }, 400); }
  if (!b || b.website || !(Number(b.elapsed) >= 3000)) return json({ ok: false, error: "spam" }, 400);
  const email = clip(b.email, 200).trim(), message = clip(b.message, 5000).trim();
  if (!validEmail(email) || message.length < 10) return json({ ok: false, error: "invalid" }, 400);
  if (await limited(req, env)) return json({ ok: false, error: "rate" }, 429);
  if (!await human(req, env, b.token)) return json({ ok: false, error: "spam" }, 400);
  const name = line(b.name, 200), subject = line(b.subject, 120);
  const text = `Új üzenet a wrestat.com kapcsolati űrlapjáról\n\nNév: ${name}\nE-mail: ${email}\nTéma: ${subject}\nNyelv: ${line(b.lang, 5)}\nOrszág (Cloudflare): ${req.cf?.country || "?"}\n\n${message}\n`;
  return mail(env, { replyTo: email, subject: `[Wrestat] ${subject || "Üzenet"} – ${name || email}`, text });
}

// Korlátok: azonosak a site/static/index.html UP_* értékeivel. 10 MB melléklet base64-ben kb. 14 MB, a Cloudflare és a Gmail 25 MB-os határa alatt.
const UP_MAX = 10 * 1024 * 1024, UP_HEAD = 64 * 1024, UP_N = 5;
const UP_BLOCK = /\.(ade|adp|apk|appx|bat|cab|chm|cmd|com|cpl|dll|dmg|exe|hta|ins|iso|isp|jar|jse?|lib|lnk|mde|ms[cipt]|msix|nsh|pif|ps1|sc[rt]|shb|sys|vb[es]?|vhd|vxd|ws[cfh]|xll)$/i;
const UP_IMG = /\.(jpe?g|png|webp|heic|heif|gif|tiff?|bmp|avif)$/i;

// A törzs: 4 bájt fejhossz (big-endian) + JSON fej + a fájlok bájtjai sorban. Multipart helyett azért ez,
// mert az ingyenes csomag kérésenként 10 ms CPU-időt ad, és így a fájlokat nem kell végigolvasni.
async function submit(req, env) {
  const bad = (error, status = 400) => json({ ok: false, error }, status), max = 4 + UP_HEAD + UP_MAX;
  const cl = Number(req.headers.get("content-length"));
  if (!cl) return bad("invalid", 411);
  if (cl > max) return bad("size", 413);
  if (await limited(req, env)) return bad("rate", 429);
  let b, buf, at;
  try {
    buf = await req.arrayBuffer();
    if (buf.byteLength > max) return bad("size", 413);
    const n = new DataView(buf).getUint32(0);
    if (n > UP_HEAD) return bad("invalid");
    b = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
    at = 4 + n;
  } catch { return bad("invalid"); }
  if (!b || b.website || !(Number(b.elapsed) >= 3000)) return bad("spam");
  const photo = b.kind === "photo", email = clip(b.email, 200).trim(), about = line(b.about, 200), note = clip(b.message, 5000).trim();
  const files = Array.isArray(b.files) ? b.files : [];
  if ((!photo && b.kind !== "result") || !validEmail(email) || !about || files.length > UP_N || (!files.length && !note)) return bad("invalid");
  const attachments = [];
  for (const f of files) {
    const filename = line(f?.name, 150).replace(/[\/\\"<>:|?*]/g, "_"), size = Number(f?.size);
    if (!filename || !Number.isInteger(size) || size < 1 || at + size > buf.byteLength || UP_BLOCK.test(filename) || (photo && !UP_IMG.test(filename))) return bad("invalid");
    const type = /^[\w.+-]+\/[\w.+-]+$/.test(f.type || "") ? f.type : "application/octet-stream";
    attachments.push({ filename, type, disposition: "attachment", content: new Uint8Array(buf, at, size) });
    at += size;
  }
  if (at !== buf.byteLength) return bad("invalid");
  if (!await human(req, env, b.token)) return bad("spam");
  const what = photo ? "Fotó" : "Versenyeredmény", name = line(b.name, 200);
  const text = `Új beküldés a wrestat.com-ról: ${what}\n\n${photo ? "Versenyző" : "Verseny"}: ${about}\nForrás: ${line(b.source, 300) || "nincs megadva"}\nNév: ${name}\nE-mail: ${email}\nNyelv: ${line(b.lang, 5)}\nOrszág (Cloudflare): ${req.cf?.country || "?"}\nFájlok: ${attachments.map(a => a.filename).join(", ") || "nincs, lásd a megjegyzést"}\n\nMegjegyzés:\n${note || "–"}\n\nEz a beküldés nem jelent meg az oldalon, és magától nem is fog: csak a jóváhagyásod után kerülhet be.\nA melléklet ismeretlentől érkezett, óvatosan nyisd meg.\n`;
  return mail(env, { replyTo: email, subject: `[Wrestat] ${what}: ${about}`, text, ...(attachments.length && { attachments }) });
}

async function notify(req, env) {
  const auth = req.headers.get("authorization") || "";
  if (!env.NOTIFY_TOKEN || auth !== "Bearer " + env.NOTIFY_TOKEN) return json({ ok: false }, 401);
  let b;
  try { b = await req.json(); } catch { return json({ ok: false }, 400); }
  try {
    await env.MAIL.send({ to: env.MAIL_TO, from: FROM, subject: clip(b.subject, 200), text: clip(b.text, 100000) });
  } catch (e) {
    return json({ ok: false, error: String(e && (e.code || e.message)) }, 502);
  }
  return json({ ok: true });
}

// ---------- versenyzői és versenyoldalak ----------
let TPL = null; // a sablon verziónként állandó, az isolate élettartamára eltesszük
const asset = (env, url, p) => env.ASSETS.fetch(new Request(new URL(p, url)));
async function seoPage(req, env, url) {
  const m = /^\/(hu|en)\/([^/]+)\/(\d{1,9})(?:-[^/]*)?\/?$/.exec(url.pathname);
  const lang = url.pathname.startsWith("/hu/") ? "hu" : "en";
  let page = null;
  if (m) {
    const id = +m[3], kind = m[2] === S.PATHS[lang].athlete ? "a" : "e";
    const r = await asset(env, url, `/_seo/${kind}/${Math.floor(id / (kind === "a" ? S.ATHLETE_SHARD : S.EVENT_SHARD))}.json`);
    if (r.ok) {
      const j = await r.json();
      if (kind === "a" && j.A[id]) page = S.athletePage(lang, id, j.A[id], j.E);
      const to = kind === "a" && !page && j.M?.[id]; // beolvasztott rekord: a megmaradó versenyző adatlapjára
      if (to) return Response.redirect(new URL(S.athletePath(lang, to[0], to[1]) + url.search, url).href, 301);
      if (kind === "e" && j.V[id]) page = S.eventPage(lang, id, j.V[id], j.N);
      const ev = kind === "e" && !page && j.M?.[id]; // kétszer szereplő verseny: a megmaradó verseny oldalára
      if (ev) return Response.redirect(new URL(S.eventPath(lang, ev[0], ev[1]) + url.search, url).href, 301);
    }
  }
  if (page && url.pathname !== page.path) return Response.redirect(new URL(page.path + url.search, url).href, 301);
  if (!TPL) { const r = await asset(env, url, "/_seo/template.txt"); if (!r.ok) return new Response("Unavailable", { status: 503 }); TPL = await r.text(); }
  const html = S.fill(TPL, page || S.notFoundPage(lang));
  return new Response(req.method === "HEAD" ? null : html, { status: page ? 200 : 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=0, must-revalidate" } });
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), { pathname } = url;
    if (req.method === "POST" && pathname === "/api/contact") return contact(req, env);
    if (req.method === "POST" && pathname === "/api/submit") return submit(req, env);
    if (req.method === "POST" && pathname === "/api/notify") return notify(req, env);
    if (pathname.startsWith("/api/")) return json({ ok: false }, 404);
    if ((req.method === "GET" || req.method === "HEAD") && /^\/(hu\/verseny(zo)?|en\/(athlete|event))\//.test(pathname)) return seoPage(req, env, url);
    return env.ASSETS.fetch(req);
  },
};
