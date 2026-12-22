// Wrestat Cloudflare Worker: a statikus oldalt az ASSETS szolgálja ki; a Worker az /api/* és a versenyzői/versenycímek kéréseit kapja.
//  GET /hu/versenyzo/…, /en/athlete/…, /hu/verseny/…, /en/event/… – kész tartalmú oldalak a keresőknek (worker/seo.mjs, adatok: dist/_seo/).
//  POST /api/contact  – kapcsolati űrlap: csapdamező, minimális kitöltési idő, Turnstile, IP-alapú korlát, majd email a készítőnek.
//  POST /api/notify   – a heti GitHub Actions futás értesítője (Bearer NOTIFY_TOKEN), email a készítőnek.
// A címzett cím csak a send_email binding beállításában szerepel (a deploy a GitHub secretből írja be), az oldalon soha.

import * as S from "./seo.mjs";

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" } });
const clip = (s, n) => String(s ?? "").replace(/\r/g, "").slice(0, n);
const FROM = { email: "noreply@wrestat.com", name: "Wrestat" };

async function contact(req, env) {
  let b;
  try { b = await req.json(); } catch { return json({ ok: false, error: "invalid" }, 400); }
  const ip = req.headers.get("cf-connecting-ip") || "";
  if (b.website || !(Number(b.elapsed) >= 3000)) return json({ ok: false, error: "spam" }, 400);
  const email = clip(b.email, 200).trim(), message = clip(b.message, 5000).trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || message.length < 10) return json({ ok: false, error: "invalid" }, 400);
  if (env.CONTACT_LIMIT) {
    const { success } = await env.CONTACT_LIMIT.limit({ key: "c:" + ip });
    if (!success) return json({ ok: false, error: "rate" }, 429);
  }
  const fd = new FormData();
  fd.append("secret", env.TURNSTILE_SECRET || "");
  fd.append("response", clip(b.token, 4096));
  if (ip) fd.append("remoteip", ip);
  const tv = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: fd }).then(r => r.json()).catch(() => ({}));
  if (!tv.success) return json({ ok: false, error: "spam" }, 400);
  const name = clip(b.name, 200).trim(), subject = clip(b.subject, 120).trim();
  const text = `Új üzenet a wrestat.com kapcsolati űrlapjáról\n\nNév: ${name}\nE-mail: ${email}\nTéma: ${subject}\nNyelv: ${clip(b.lang, 5)}\nOrszág (Cloudflare): ${req.cf?.country || "?"}\n\n${message}\n`;
  try {
    await env.MAIL.send({ to: env.MAIL_TO, from: FROM, replyTo: email, subject: `[Wrestat] ${subject || "Üzenet"} – ${name || email}`, text });
  } catch (e) {
    console.log("mail error", e && e.code, e && e.message);
    return json({ ok: false, error: "server" }, 502);
  }
  return json({ ok: true });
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
      if (kind === "e" && j.V[id]) page = S.eventPage(lang, id, j.V[id], j.N);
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
    if (req.method === "POST" && pathname === "/api/notify") return notify(req, env);
    if (pathname.startsWith("/api/")) return json({ ok: false }, 404);
    if ((req.method === "GET" || req.method === "HEAD") && /^\/(hu\/verseny(zo)?|en\/(athlete|event))\//.test(pathname)) return seoPage(req, env, url);
    return env.ASSETS.fetch(req);
  },
};
