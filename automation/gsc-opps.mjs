// Εβδομαδιαία αναφορά Google Search Console → Telegram: τι ψάχνει ο κόσμος και μας βρίσκει.
// Κλειδί: secret GSC_SA_JSON (JSON λογαριασμού υπηρεσίας Google Cloud, με πρόσβαση «Περιορισμένη» στο Search Console).
import crypto from "node:crypto";

const raw = process.env.GSC_SA_JSON || "";
if (!raw.trim()) { console.log("::warning::GSC_SA_JSON δεν έχει οριστεί – παράλειψη"); process.exit(0); }
// Δεκτό: ολόκληρο το αρχείο JSON, ή μόνο το private key (με ή χωρίς BEGIN/END, με \n ως κείμενο)
const shape = { len: raw.length, json: raw.trim().startsWith("{"), email: raw.includes("client_email"), begin: raw.includes("BEGIN PRIVATE KEY"), escapedNL: raw.includes("\\n") };
console.log("::notice::secret shape " + JSON.stringify(shape));
let sa;
try { sa = JSON.parse(raw); } catch {
  let k = raw.trim().replace(/^"|",?$/g, "").replace(/\\n/g, "\n").replace(/-----(BEGIN|END) PRIVATE KEY-----/g, "").replace(/-+/g, "").replace(/\s+/g, "");
  sa = { client_email: process.env.GSC_SA_EMAIL || "yavanet-gsc@cool-agility-513018-j9.iam.gserviceaccount.com", private_key: `-----BEGIN PRIVATE KEY-----\n${k.match(/.{1,64}/g).join("\n")}\n-----END PRIVATE KEY-----\n` };
}
const b64 = (x) => Buffer.from(typeof x === "string" ? x : JSON.stringify(x)).toString("base64url");
const now = Math.floor(Date.now() / 1000);
const unsigned = b64({ alg: "RS256", typ: "JWT" }) + "." + b64({ iss: sa.client_email, scope: "https://www.googleapis.com/auth/webmasters.readonly", aud: "https://oauth2.googleapis.com/token", iat: now, exp: now + 3600 });
const jwt = unsigned + "." + crypto.sign("RSA-SHA256", Buffer.from(unsigned), sa.private_key).toString("base64url");
const tok = await (await fetch("https://oauth2.googleapis.com/token", { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: jwt }) })).json();
if (!tok.access_token) { console.log("::error::token: " + JSON.stringify(tok).slice(0, 300)); process.exit(1); }
const H = { authorization: "Bearer " + tok.access_token, "content-type": "application/json" };

// Ποιο property έχουμε (domain ή URL-prefix)
const sites = (await (await fetch("https://www.googleapis.com/webmasters/v3/sites", { headers: H })).json()).siteEntry || [];
const site = (sites.find((s) => s.siteUrl === "sc-domain:yavanet.gr") || sites.find((s) => /yavanet\.gr/.test(s.siteUrl)) || {}).siteUrl;
console.log("::notice::sites " + sites.map((s) => s.siteUrl).join(", "));
if (!site) { console.log("::error::Ο λογαριασμός " + sa.client_email + " δεν έχει πρόσβαση στο yavanet.gr στο Search Console. Βρέθηκαν: " + sites.map((s) => s.siteUrl).join(", ")); process.exit(1); }


// Ευκαιρίες: σελίδες στις θέσεις ~5–20 με αρκετές εμφανίσεις (28 μέρες) → content/gsc/opps.json
import fs from "node:fs";
const day = (d) => new Date(Date.now() - d * 864e5).toISOString().slice(0, 10);
async function opps(siteUrl) {
  const r = await fetch(`https://www.googleapis.com/webmasters/v3/sites/${encodeURIComponent(siteUrl)}/searchAnalytics/query`, { method: "POST", headers: H, body: JSON.stringify({ startDate: day(30), endDate: day(2), dimensions: ["page", "query"], rowLimit: 25000 }) });
  const rows = (await r.json()).rows || [];
  const P = {};
  for (const x of rows) {
    const [page, query] = x.keys; const p = (P[page] ||= { page, clicks: 0, impressions: 0, posw: 0, queries: [] });
    p.clicks += x.clicks; p.impressions += x.impressions; p.posw += x.position * x.impressions;
    p.queries.push({ q: query, i: x.impressions, c: x.clicks, pos: +x.position.toFixed(1) });
  }
  return Object.values(P).map((p) => ({ page: p.page, clicks: p.clicks, impressions: p.impressions, position: +(p.posw / p.impressions).toFixed(1), queries: p.queries.sort((a, b) => b.i - a.i).slice(0, 12) }))
    .filter((p) => p.position >= 4.5 && p.position <= 22 && p.impressions >= 15)
    .sort((a, b) => b.impressions - a.impressions);
}
const out = { date: day(0), sites: {} };
out.sites[site] = await opps(site);
const sf = sites.find((s) => /sfproperties/.test(s.siteUrl));
if (sf) out.sites[sf.siteUrl] = await opps(sf.siteUrl);
fs.mkdirSync("content/gsc", { recursive: true });
fs.writeFileSync("content/gsc/opps.json", JSON.stringify(out, null, 1));
for (const [s, list] of Object.entries(out.sites)) console.log(`::notice::${s}: ${list.length} ευκαιρίες · ${list.slice(0, 5).map((p) => p.page.replace(/^https?:\/\/[^/]+/, "") + " (" + p.position + ", " + p.impressions + ")").join(" | ")}`);
