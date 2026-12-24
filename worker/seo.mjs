// Keresőbarát (szerveroldali) tartalom: útvonalak, címek, leírások és HTML-töredékek magyarul és angolul.
// Ugyanezt használja az építő (scripts/build_seo.mjs: kezdőlap, menüpontok, oldaltérkép) és a Worker (versenyzői és versenyoldalak).
// Az oldalon futó alkalmazás útvonalai (site/static/index.html: PT, slug) ezekkel egyeznek; a scripts/test_seo.mjs ellenőrzi.
export const ORIGIN = "https://wrestat.com";
export const PATHS = {
  hu: { athlete: "versenyzo", event: "verseny", rankings: "rangsorok", events: "versenyek", cross: "korosztalyok", bouts: "merkozesek", fun: "erdekessegek", sources: "forrasok", guide: "utmutato", contact: "kapcsolat" },
  en: { athlete: "athlete", event: "event", rankings: "rankings", events: "events", cross: "age-groups", bouts: "bouts", fun: "curiosities", sources: "sources", guide: "guide", contact: "contact" },
};
export const VIEWS = ["rankings", "events", "cross", "bouts", "fun", "sources", "guide", "contact"];
export const ATHLETE_SHARD = 100, EVENT_SHARD = 10;

export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export function nice(n) { if (!n) return ""; if (n.includes(",")) { const [f, g] = n.split(/,\s*/); return (g ? g + " " : "") + f } return n.replace(/\b([A-Z])([A-Z]+)\b/g, (m, a, b) => a + b.toLowerCase()) }
export const slug = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
export const homePath = l => `/${l}/`;
export const viewPath = (l, v) => v === "home" ? homePath(l) : `/${l}/${PATHS[l][v]}`;
const idSlug = (id, s) => s ? `${id}-${s}` : String(id);
export const athletePath = (l, id, name) => `/${l}/${PATHS[l].athlete}/${idSlug(id, slug(nice(name)))}`;
export const eventPath = (l, id, e) => `/${l}/${PATHS[l].event}/${idSlug(id, slug(e[1].slice(0, 4) + " " + (starName(e) || e[0])))}`;

const TX = {
  hu: {
    style: { FS: "szabadfogás", GR: "kötöttfogás", WW: "női birkózás" }, back: "Kezdőlap", nation: "Ország", year: "Év", event: "Verseny", weight: "Súlycsoport", rank: "Helyezés", name: "Versenyző",
    list: { senior_world: "felnőtt világverseny", senior_other: "felnőtt egyéb", youth: "utánpótlás", veteran: "veterán" },
    cat: { senior: "Felnőtt", veteran: "Veterán" }, vet: "Veterán", medals: ["arany", "ezüst", "bronz"], results: "Eredmények", alltime: "All-time helyezés",
  },
  en: {
    style: { FS: "freestyle", GR: "Greco-Roman", WW: "women's wrestling" }, back: "Home", nation: "Nation", year: "Year", event: "Event", weight: "Weight class", rank: "Place", name: "Athlete",
    list: { senior_world: "senior world-level", senior_other: "senior other", youth: "youth", veteran: "veterans" },
    cat: { senior: "Senior", veteran: "Veteran" }, vet: "Veteran", medals: ["gold", "silver", "bronze"], results: "Results", alltime: "All-time rank",
  },
};
const NAV = {
  hu: { home: "Kezdőlap", rankings: "Rangsorok", events: "Versenyek", cross: "Korosztályok", bouts: "Mérkőzések", fun: "Érdekességek", sources: "Források", guide: "Útmutató", contact: "Kapcsolat" },
  en: { home: "Home", rankings: "Rankings", events: "Events", cross: "Age groups", bouts: "Bouts", fun: "Curiosities", sources: "Sources", guide: "Guide", contact: "Contact" },
};
const VIEWTX = {
  hu: {
    home: ["Wrestat – birkózó eredmények és rangsorok 1896 óta", "Az újkori birkózás statisztikái 1896 óta: olimpiák, világ- és kontinensbajnokságok, utánpótlás- és veterán eredmények, rangsorok, versenyzői adatlapok.", "Az újkori birkózás statisztikái – 1896 óta"],
    rankings: ["Birkózó rangsorok: kötöttfogás, szabadfogás, női | Wrestat", "Minden idők birkózó rangsorai fogásnemenként: felnőtt világversenyek, utánpótlás, veterán. A pontozás és a súlyozás nyíltan feltüntetve.", "Birkózó rangsorok"],
    events: ["Birkózóversenyek eredményei 1896 óta | Wrestat", "Olimpiák, birkózó világbajnokságok és kontinensbajnokságok eredményei súlycsoportonként, 1896-tól máig.", "Birkózóversenyek eredményei"],
    cross: ["Birkózók több korosztály érmeseként | Wrestat", "Birkózók, akik több korosztályban is érmet nyertek világ- vagy kontinensbajnokságon: utánpótlás, felnőtt, veterán.", "Korosztályokon át"],
    bouts: ["Birkózó mérkőzések: veretlenségi sorozatok, győzelmi arány | Wrestat", "Veretlenségi sorozatok, győzelmi arány és Elo-alapú erő-rangsor a rögzített nemzetközi birkózómérkőzésekből.", "Mérkőzések"],
    fun: ["Érdekességek | Wrestat", "Különleges történetek és rekordok a birkózás világából: birkózók, akik egy másik sportágban is érmet szereztek világversenyen.", "Érdekességek"],
    sources: ["Források | Wrestat", "Honnan származnak a Wrestat birkózó eredményei: UWW-eredménylisták, versenykönyvek és további források.", "Források"],
    guide: ["Útmutató: így készülnek a rangsorok | Wrestat", "Hogyan használd a Wrestatot, és hogyan számoljuk a birkózó rangsorokat: pontértékek, szorzók, korosztályok.", "Útmutató"],
    contact: ["Kapcsolat | Wrestat", "Hiányzik egy nemzetközi birkózóverseny? Küldd el az eredménylistát bármilyen formátumban, vagy tölts fel fotót.", "Kapcsolat"],
  },
  en: {
    home: ["Wrestat – wrestling results and rankings since 1896", "Modern wrestling statistics since 1896: Olympics, World and continental championships, youth and veteran results, rankings and athlete profiles.", "Modern wrestling statistics – since 1896"],
    rankings: ["All-time wrestling rankings: Greco-Roman, freestyle, women | Wrestat", "All-time wrestling rankings by style: senior world-level, youth and veterans, with the scoring and weighting shown openly.", "Wrestling rankings"],
    events: ["Wrestling results by event since 1896 | Wrestat", "Results of the Olympic Games, World and continental wrestling championships by weight class, from 1896 to today.", "Wrestling results by event"],
    cross: ["Wrestlers with medals in several age groups | Wrestat", "Wrestlers who won World or continental medals in more than one age group: youth, senior, veteran.", "Across age groups"],
    bouts: ["Wrestling bouts: unbeaten streaks, win ratio | Wrestat", "Unbeaten streaks, win ratio and an Elo-style power ranking from recorded international wrestling bouts.", "Bouts"],
    fun: ["Curiosities | Wrestat", "Remarkable stories and records from the world of wrestling: wrestlers who also won a medal in another sport at a world-level event.", "Curiosities"],
    sources: ["Sources | Wrestat", "Where the wrestling results on Wrestat come from: UWW result sheets, final books and other sources.", "Sources"],
    guide: ["Guide: how the rankings work | Wrestat", "How to use Wrestat and how the wrestling rankings are scored: points, multipliers and age groups.", "Guide"],
    contact: ["Contact | Wrestat", "Is an international wrestling event missing? Send the results in any format, or upload a photo.", "Contact"],
  },
};
const HOMEBI = "Wrestat – birkózó eredmények és rangsorok / wrestling results since 1896";

// ---------- közös segédek ----------
const nf = (n, l) => String(n).replace(/\B(?=(\d{3})+$)/g, l === "hu" ? "\u00a0" : ",");
const AGE = { u23: "U23", u20: "U20", u18: "U18", u17: "U17", u16: "U16", u15: "U15", junior: "Junior", espoir: "Espoir", cadet: "Cadet" };
const ageLbl = (e, l) => e[8] && /[()]/.test(e[8]) ? e[8] : AGE[e[3]] || TX[l].cat[e[3]] || "";
function fmtW(w, l) { const [a, c] = String(w).split("~"); const kg = a.replace(/^Vet\s*[A-G]\s*/i, "").trim(); return (/^[+\-]?\d/.test(kg) ? kg + " kg" : kg) + (c ? ` · ${TX[l].vet} ${c}` : "") }
const listOf = e => e[3] === "senior" ? e[4] <= 3 ? "senior_world" : "senior_other" : e[3] === "veteran" ? "veteran" : "youth"; // mint az alkalmazás catOf-ja
const kgOf = w => parseFloat(String(w).split("~")[0].replace(/^Vet\s*[A-G]\s*/i, "").replace(/[^\d.]/g, "")) || 999;
const place = e => [e[6], e[7]].filter(Boolean).join(", ");
// a hivatalos versenynevek magyar megfelelője csak a pontosan ismert neveknél
const HUEV = { "Olympic Games": "Olimpia", "World Championship": "Világbajnokság", "European Championship": "Európa-bajnokság", "Asian Championship": "Ázsia-bajnokság", "Pan American Championship": "Pánamerikai bajnokság", "African Championship": "Afrika-bajnokság", "Oceania Championship": "Óceánia-bajnokság", "South American Championship": "Dél-amerikai bajnokság" };
// nem hivatalos korai vb-k és Eb-k, 1906 (Athén): csillag, mint az alkalmazás evName-jében
const starName = e => { if (e[0] === "Olympic Games" && e[4] === 6) return "Intercalated Games*"; const m = /^unoff\w+ (World|European) Championship$/i.exec(e[0]); return m && `Unofficial ${m[1]} Championship*` };
const HUSTAR = { "Intercalated Games*": "Athéni játékok*", "Unofficial World Championship*": "Nem hivatalos világbajnokság*", "Unofficial European Championship*": "Nem hivatalos Európa-bajnokság*" };
const evName = (e, l) => { const s = starName(e); return l === "hu" ? HUSTAR[s] || HUEV[e[0]] || e[0] : s || e[0] };
// a csillag magyarázata (rövidített változata az alkalmazás unoffNote-jának)
const STARNOTE = {
  hu: { "Intercalated Games*": "* Az UWW eredménytára olimpiaként tartja nyilván, a Nemzetközi Olimpiai Bizottság viszont nem ismeri el hivatalos olimpiának.", "Unofficial World Championship*": "* Az UWW az 1921 előtti világbajnokságokat nem tekinti hivatalosnak. Az első hivatalos világbajnokság az 1921-es helsinki volt.", "Unofficial European Championship*": "* Az UWW eredménytára nem hivatalos Európa-bajnokságként tartja nyilván; az első hivatalos az 1925-ös milánói volt." },
  en: { "Intercalated Games*": "* UWW's results database lists these as Olympic Games, but the International Olympic Committee does not recognise them as official.", "Unofficial World Championship*": "* UWW does not regard World Championships before 1921 as official. The first official one was held in Helsinki in 1921.", "Unofficial European Championship*": "* UWW's results database lists this event as an unofficial European Championship; the first official one was held in Milan in 1925." },
};
// 1992–2013-as veterán vb-k hiányos listái (az alkalmazás vetNote-jának párja)
const vetNote = (e, l) => {
  if (e[3] !== "veteran" || e[0] !== "World Championship") return "";
  const hu = l === "hu", y = +e[1].slice(0, 4), k = e[2] + y;
  if ((y >= 1992 && y <= 1994) || y === 2013) return hu ? "Hiányos eredménylista: súlycsoportonként csak a győztes ismert. Nem megerősített forrás." : "Incomplete results: only the winner of each weight class is known. Unconfirmed source.";
  if (k === "FS1995") return hu ? "Hiányos eredménylista: a D, E és F korcsoportban csak a lett versenyzők helyezése ismert. Nem megerősített forrás." : "Incomplete results: in age divisions D, E and F only the Latvian wrestlers' places are known. Unconfirmed source.";
  if (["FS1997", "GR2000", "FS2008", "GR2008", "FS2009"].includes(k)) return hu ? "Hiányos eredménylista: jórészt csak az érmesek ismertek. Nem megerősített forrás." : "Incomplete results: mostly only the medallists are known. Unconfirmed source.";
  return "";
};
const link = (h, t) => `<a href="${esc(h)}">${esc(t)}</a>`;
const styles = (st, l) => st.map(s => TX[l].style[s]).join(", ");
const json = o => JSON.stringify(o).replace(/</g, "\\u003c");
const crumbs = items => ({ "@context": "https://schema.org", "@type": "BreadcrumbList", itemListElement: items.map(([name, path], i) => ({ "@type": "ListItem", position: i + 1, name, item: ORIGIN + path })) });
const wrap = body => `<section class="band seo"><div class="wrap">${body}</div></section>`;
export const navHtml = l => {
  const a = v => `<a href="${viewPath(l, v)}" data-v="${v}"><span>${esc(NAV[l][v])}</span></a>`;
  return `<div class="nmain">${["home", "rankings", "events", "cross", "bouts"].map(a).join("")}</div><div class="nsub">${["sources", "guide", "contact"].map(a).join("")}</div>`;
};

export const tabHtml = l => ["home", "rankings", "events", "cross", "bouts"].map(v => `<a href="${viewPath(l, v)}" data-v="${v}"><span>${esc(NAV[l][v])}</span></a>`).join("");

// ---------- versenyző: a = {n, c, r:[[eid, súly, hely, nemzet]], w:[mérkőzés, győzelem, vereség], k:[...], x:1 ha nem indexelendő, p: fotó} ----------
export function athletePage(l, id, a, E) {
  const t = TX[l], hu = l === "hu", name = nice(a.n), nat = a.c.join(", ");
  const rs = a.r.slice().sort((x, y) => E[y[0]][1].localeCompare(E[x[0]][1]));
  const med = [1, 2, 3].map(m => rs.filter(r => r[2] === m).length), any = med.some(Boolean);
  const st = ["GR", "FS", "WW"].filter(s => rs.some(r => E[r[0]][2] === s));
  const ys = rs.map(r => +E[r[0]][1].slice(0, 4)), y0 = Math.min(...ys), y1 = Math.max(...ys), span = !ys.length ? "" : y0 === y1 ? String(y0) : `${y0}–${y1}`;
  // az érmek listánként külön állnak, a korosztályok soha nem adódnak össze
  const medBy = ["senior_world", "senior_other", "youth", "veteran"].map(c => { const m = [1, 2, 3].map(k => rs.filter(r => r[2] === k && listOf(E[r[0]]) === c).length); return m.some(Boolean) ? `${t.list[c]}: ${m.map((n, i) => n ? `${n} ${t.medals[i]}` : "").filter(Boolean).join(", ")}` : "" }).filter(Boolean);
  const n = rs.length;
  const title = `${name}${nat ? ` (${nat})` : ""} – ${hu ? "birkózó eredményei" : "wrestling results"}${any ? hu ? ", érmei" : ", medals" : ""} | Wrestat`;
  const desc = hu
    ? `${name}${nat ? ` (${nat})` : ""} birkózó nemzetközi eredményei, ${span}: ${n} helyezés.${medBy.length ? ` Érmek – ${medBy.join("; ")}.` : ""} ${styles(st, l)[0]?.toUpperCase() ?? ""}${styles(st, l).slice(1)}.`
    : `International wrestling results of ${name}${nat ? ` (${nat})` : ""}, ${span}: ${n} placement${n === 1 ? "" : "s"}.${medBy.length ? ` Medals – ${medBy.join("; ")}.` : ""} ${styles(st, l)[0]?.toUpperCase() ?? ""}${styles(st, l).slice(1)}.`;
  const path = athletePath(l, id, a.n);
  let h = `<h1 class="h2">${esc(name)}</h1><p>${esc([nat, styles(st, l), span].filter(Boolean).join(" · "))}</p>`;
  if (a.p) h += `<p><img src="/img/ph/${esc(a.p)}" alt="${esc(name)}" width="160" height="200"></p>`;
  if (medBy.length) h += `<h2>${hu ? "Érmek listánként" : "Medals per list"}</h2><ul>${medBy.map(m => `<li>${esc(m)}</li>`).join("")}</ul>`;
  if (a.w && a.w[1] + a.w[2]) h += `<p>${hu ? `Rögzített mérkőzések: ${a.w[1]} győzelem, ${a.w[2]} vereség` : `Recorded bouts: ${a.w[1]} won, ${a.w[2]} lost`}</p>`;
  if (a.k && a.k.length) h += `<h2>${t.alltime}</h2><ul>${a.k.map(k => `<li>${esc(t.style[k[0]])}, ${esc(t.list[k[1]])}: ${[k[2] ? hu ? `nemzetközi ${k[2]}.` : `international #${k[2]}` : "", k[3] && k[4] ? hu ? `${esc(k[4])} ${k[3]}.` : `${esc(k[4])} #${k[3]}` : ""].filter(Boolean).join(" · ")}</li>`).join("")}</ul>`;
  h += `<h2>${t.results}</h2><div class="seot"><table><thead><tr><th>${t.rank}</th><th>${t.event}</th><th>${t.weight}</th></tr></thead><tbody>${rs.map(r => { const e = E[r[0]]; return `<tr><td>${r[2] ? r[2] + "." : "–"}</td><td>${link(eventPath(l, r[0], e), `${e[1].slice(0, 4)} ${evName(e, l)}${place(e) ? ", " + place(e) : ""}`)}<br><small>${esc(t.style[e[2]])} · ${esc(ageLbl(e, l))}</small></td><td>${esc(fmtW(r[1], l))}</td></tr>` }).join("")}</tbody></table></div>`;
  h += `<p>${link(viewPath(l, "rankings"), NAV[l].rankings)} · ${link(viewPath(l, "events"), NAV[l].events)}</p>`;
  const person = { "@context": "https://schema.org", "@type": "Person", name, url: ORIGIN + path, jobTitle: hu ? "birkózó" : "wrestler" };
  if (nat) person.nationality = a.c.length === 1 ? a.c[0] : a.c;
  if (a.p) person.image = `${ORIGIN}/img/ph/${a.p}`;
  return { lang: l, title, desc, path, alt: { hu: athletePath("hu", id, a.n), en: athletePath("en", id, a.n) }, noindex: !!a.x, image: null, ld: [person, crumbs([[t.back, homePath(l)], [name, path]])], html: wrap(h), type: "profile" };
}

// ---------- verseny: v = {e:[...], d:{súly:[[hely, személy|név, nemzet]]}}, N: {személy: név} ----------
export function eventPage(l, id, v, N) {
  const t = TX[l], hu = l === "hu", e = v.e, y = e[1].slice(0, 4), nm = evName(e, l), pl = place(e), head = `${y} ${nm}`;
  const sub = [t.style[e[2]], ageLbl(e, l)].filter(Boolean).join(", ");
  const title = `${head}${pl ? `, ${pl}` : ""} (${sub}) – ${hu ? "birkózó eredmények" : "wrestling results"} | Wrestat`;
  const ws = Object.keys(v.d).sort((a, b) => (a.split("~")[1] || "").localeCompare(b.split("~")[1] || "") || kgOf(a) - kgOf(b));
  const desc = hu ? `${head}${pl ? `, ${pl}` : ""}: ${sub}. Dobogósok és teljes eredménylista ${ws.length} súlycsoportban.` : `${head}${pl ? `, ${pl}` : ""}: ${sub}. Medallists and full results in ${ws.length} weight class${ws.length === 1 ? "" : "es"}.`;
  const who = x => typeof x === "number" && N[x] ? link(athletePath(l, x, N[x]), nice(N[x])) : esc(nice(typeof x === "number" ? "?" : x || "?"));
  let h = `<h1 class="h2">${esc(head)}</h1><p>${esc([pl, e[1], sub].filter(Boolean).join(" · "))}</p>`;
  const note = STARNOTE[l][starName(e)] || vetNote(e, l);
  if (note) h += `<p>${esc(note)}</p>`;
  for (const w of ws) h += `<h2>${esc(fmtW(w, l))}</h2><ol class="seor">${v.d[w].map(r => `<li${r[0] ? ` value="${+r[0]}"` : ' class="nr"'}>${who(r[1])}${r[2] ? ` (${esc(r[2])})` : ""}</li>`).join("")}</ol>`;
  h += `<p>${link(viewPath(l, "events"), NAV[l].events)}</p>`;
  const path = eventPath(l, id, e);
  return { lang: l, title, desc, path, alt: { hu: eventPath("hu", id, e), en: eventPath("en", id, e) }, ld: [crumbs([[t.back, homePath(l)], [NAV[l].events, viewPath(l, "events")], [head, path]])], html: wrap(h), type: "article" };
}

// ---------- kezdőlap és menüpontok (építéskor készülnek): S = {stats, top:{stílus:[[hely, id, név, nemzet]]}, hun:[[id, név]], ev:[[id, e]]} ----------
export function viewPage(l, v, S, root = false) {
  const t = TX[l], hu = l === "hu", [title, desc, h1] = VIEWTX[l][v], s = S.stats;
  const tops = n => ["GR", "FS", "WW"].map(st => `<h2>${esc(t.style[st][0].toUpperCase() + t.style[st].slice(1))}</h2><ol class="seor">${S.top[st].filter(x => x[0] <= n).map(x => `<li value="${x[0]}">${link(athletePath(l, x[1], x[2]), nice(x[2]))}${x[3] ? ` (${esc(x[3])})` : ""}</li>`).join("")}</ol>`).join("");
  const evs = list => `<ul>${list.map(([id, e]) => `<li>${link(eventPath(l, id, e), `${e[1].slice(0, 4)} ${evName(e, l)}${place(e) ? ", " + place(e) : ""}`)} · ${esc(t.style[e[2]])}</li>`).join("")}</ul>`;
  let h = `<h1 class="h2">${esc(h1)}</h1><p>${esc(desc)}</p>`;
  if (v === "home") {
    h += `<p>${hu ? `${nf(s.placements, l)} helyezés, ${nf(s.athletes, l)} versenyző, ${nf(s.events, l)} verseny, ${nf(s.bouts, l)} mérkőzés, ${s.years[0]}–${s.years[1]}.` : `${nf(s.placements, l)} placements, ${nf(s.athletes, l)} athletes, ${nf(s.events, l)} events, ${nf(s.bouts, l)} bouts, ${s.years[0]}–${s.years[1]}.`}</p>`;
    h += tops(10) + `<h2>${hu ? "Magyar birkózók" : "Hungarian wrestlers"}</h2><ul>${S.hun.map(x => `<li>${link(athletePath(l, x[0], x[1]), nice(x[1]))}</li>`).join("")}</ul><h2>${hu ? "Legutóbbi világversenyek" : "Latest major events"}</h2>${evs(S.ev.slice(0, 12))}`;
  } else if (v === "rankings") h += `<p>${hu ? "Felnőtt világversenyek, összesített pont, az első 100 helyezett." : "Senior world-level events, overall points, top 100."}</p>` + tops(100);
  else if (v === "events") h += `<h2>${hu ? "Felnőtt olimpiák és világbajnokságok" : "Senior Olympic Games and World Championships"}</h2>` + evs(S.ev);
  const path = root ? "/" : viewPath(l, v);
  const ld = v === "home" ? [{ "@context": "https://schema.org", "@type": "WebSite", name: "Wrestat", alternateName: "wrestat.com", url: ORIGIN + "/" }] : [crumbs([[t.back, homePath(l)], [NAV[l][v], path]])];
  return { lang: l, title: root ? HOMEBI : title, desc: root ? `${desc} ${VIEWTX.en.home[1]}` : desc, path, alt: { hu: viewPath("hu", v), en: viewPath("en", v) }, xdef: v === "home" ? "/" : null, ld, html: wrap(h), type: "website" };
}
export function notFoundPage(l) {
  const hu = l === "hu";
  return { lang: l, title: `${hu ? "Nincs ilyen oldal" : "Page not found"} | Wrestat`, desc: "", path: null, noindex: true, ld: [], type: "website",
    html: wrap(`<h1 class="h2">${hu ? "Nincs ilyen oldal" : "Page not found"}</h1><p>${link(homePath(l), NAV[l].home)} · ${link(viewPath(l, "rankings"), NAV[l].rankings)} · ${link(viewPath(l, "events"), NAV[l].events)}</p>`) };
}

// ---------- beillesztés az alkalmazás HTML-jébe (a sablon jelölőit a build_seo.mjs teszi be) ----------
export function fill(tpl, p) {
  const u = x => esc(ORIGIN + x);
  let head = `<title>${esc(p.title)}</title>\n`;
  if (p.desc) head += `<meta name="description" content="${esc(p.desc)}">\n`;
  if (p.noindex) head += `<meta name="robots" content="noindex,follow">\n`;
  if (p.path) {
    head += `<link rel="canonical" href="${u(p.path)}">\n<link rel="alternate" hreflang="hu" href="${u(p.alt.hu)}">\n<link rel="alternate" hreflang="en" href="${u(p.alt.en)}">\n`;
    head += `<link rel="alternate" hreflang="x-default" href="${u(p.xdef || p.alt.en)}">\n`;
    head += `<meta property="og:site_name" content="Wrestat">\n<meta property="og:type" content="${p.type}">\n<meta property="og:title" content="${esc(p.title)}">\n<meta property="og:description" content="${esc(p.desc)}">\n<meta property="og:url" content="${u(p.path)}">\n<meta property="og:image" content="${ORIGIN}/img/hero.jpg">\n<meta property="og:locale" content="${p.lang === "hu" ? "hu_HU" : "en_US"}">\n<meta name="twitter:card" content="summary_large_image">\n`;
  }
  for (const o of p.ld) head += `<script type="application/ld+json">${json(o)}</script>\n`;
  // függvényes csere: a tartalomban lévő $ jelek ne számítsanak mintának
  return tpl.replace("<!--SEO:LANG-->", () => p.lang).replace("<!--SEO:HEAD-->", () => head).replace("<!--SEO:NAV-->", () => navHtml(p.lang)).replace("<!--SEO:TAB-->", () => tabHtml(p.lang)).replace("<!--SEO:VIEW-->", () => p.html);
}
