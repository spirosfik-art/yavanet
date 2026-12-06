// Μηνιαίος έλεγχος ταχύτητας και τεχνικής υγείας: yavanet.gr, sfproperties.gr, as-is.gr, yanaathens.com → Telegram.
// PageSpeed (κινητό), σπασμένες σελίδες από δείγμα του sitemap, robots/sitemap/llms.txt, λήξη SSL.
import tls from "node:tls";
import { notifyOwner } from "./lib.mjs";
const SITES = [
  { name: "yavanet.gr", home: "https://yavanet.gr/", extra: "https://yavanet.gr/a/sf-properties-guest-reviews-athens/" },
  { name: "sfproperties.gr", home: "https://sfproperties.gr/", extra: "https://sfproperties.gr/en/" },
  { name: "as-is.gr", home: "https://as-is.gr/" },
  { name: "yanaathens.com", home: "https://yanaathens.com/" },
];
const UA = { "user-agent": "Mozilla/5.0 (compatible; YavanetHealth/1.0)" };
async function psi(url) {
  const k = process.env.PSI_KEY ? `&key=${process.env.PSI_KEY}` : "";
  for (let i = 0; i < 3; i++) {
    try {
      const j = await (await fetch(`https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=${encodeURIComponent(url)}&strategy=mobile&category=performance&category=seo${k}`)).json();
      const L = j.lighthouseResult; if (!L) throw new Error(JSON.stringify(j).slice(0, 120));
      return { perf: Math.round(L.categories.performance.score * 100), seo: Math.round(L.categories.seo.score * 100), lcp: L.audits["largest-contentful-paint"].displayValue, cls: L.audits["cumulative-layout-shift"].displayValue };
    } catch (e) { await new Promise((r) => setTimeout(r, 8000)); if (i === 2) return { err: String(e.message).slice(0, 80) }; }
  }
}
// Το yavanet.gr κάνει challenge σε επισκέπτες εκτός IL/GR/CY (κανόνας Cloudflare) → 403 με cf-mitigated δεν είναι σφάλμα της σελίδας
const status = async (u) => { try { const r = await fetch(u, { headers: UA, redirect: "follow" }); return r.headers.get("cf-mitigated") ? 200 : r.status; } catch { return 0; } };
function sslDays(host) {
  return new Promise((res) => { const s = tls.connect(443, host, { servername: host, timeout: 10000 }, () => { const c = s.getPeerCertificate(); s.end(); res(Math.round((Date.parse(c.valid_to) - Date.now()) / 864e5)); }); s.on("error", () => res(-1)); s.on("timeout", () => { s.destroy(); res(-1); }); });
}
async function sitemapSample(home, n = 60) {
  try {
    let xml = await (await fetch(home + "sitemap.xml", { headers: UA })).text();
    const sub = [...xml.matchAll(/<sitemap>\s*<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
    if (sub.length) xml = (await Promise.all(sub.slice(0, 4).map(async (u) => (await fetch(u, { headers: UA })).text()))).join("");
    const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]).filter((u) => !/sitemap/.test(u));
    const pick = urls.sort(() => Math.random() - 0.5).slice(0, n);
    const bad = [];
    for (const u of pick) { const s = await status(u); if (s >= 400 || s === 0) bad.push(`${s} ${u}`); }
    return { total: urls.length, checked: pick.length, bad };
  } catch (e) { return { err: String(e.message).slice(0, 80) }; }
}
const lines = ["🩺 Μηνιαίος έλεγχος sites"];
const warn = [];
for (const S of SITES) {
  const host = new URL(S.home).host;
  const [p, sm, ssl, rob, llms] = [await psi(S.home), await sitemapSample(S.home), await sslDays(host), await status(S.home + "robots.txt"), await status(S.home + "llms.txt")];
  const p2 = S.extra ? await psi(S.extra) : null;
  const f = (x) => x ? (x.err ? "—" : `${x.perf}/100 (LCP ${x.lcp}, CLS ${x.cls}, SEO ${x.seo})`) : "";
  lines.push(`\n🌐 ${S.name}`, `• Ταχύτητα κινητό: ${f(p)}${p2 ? `\n• Δεύτερη σελίδα: ${f(p2)}` : ""}`,
    `• Sitemap: ${sm.err ? "σφάλμα" : `${sm.total} σελίδες, έλεγχος ${sm.checked}, σπασμένες ${sm.bad.length}`}`, `• robots.txt ${rob} · llms.txt ${llms} · SSL λήγει σε ${ssl} μέρες`);
  if (p && !p.err && p.perf < 60) warn.push(`${S.name}: αργό στο κινητό (${p.perf}/100)`);
  if (sm.bad && sm.bad.length) warn.push(`${S.name}: ${sm.bad.length} σπασμένες σελίδες, π.χ. ${sm.bad.slice(0, 3).join(" · ")}`);
  if (ssl >= 0 && ssl < 20) warn.push(`${S.name}: το SSL λήγει σε ${ssl} μέρες`);
  if (rob >= 400) warn.push(`${S.name}: λείπει το robots.txt`);
}
lines.push(warn.length ? "\n⚠️ Θέλουν προσοχή:\n" + warn.map((w) => "• " + w).join("\n") : "\n✅ Όλα εντάξει.");
const msg = lines.join("\n");
console.log(msg);
for (const l of warn) console.log("::warning::" + l);
await notifyOwner(msg);
