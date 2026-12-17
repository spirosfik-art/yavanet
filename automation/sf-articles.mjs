// S.F. Properties (sfproperties.gr): αυτόματο εβδομαδιαίο άρθρο-οδηγός σε ελληνικά, αγγλικά και εβραϊκά.
// Παίρνει το επόμενο θέμα από το automation/sf-topics.json (με ελεγμένα στοιχεία), γράφει το άρθρο ΜΟΝΟ από αυτά τα στοιχεία,
// ελέγχει ότι δεν εμφανίζονται αριθμοί που δεν υπάρχουν στα στοιχεία, και το προσθέτει στο sf-data/articles.json.
// Ο worker του sfproperties.gr το δημοσιεύει στα /odigoi/<slug>/, /en/guides/<slug>/, /he/guides/<slug>/.
// node automation/sf-articles.mjs [--dry] [--slug=<slug>]
import path from "node:path";
import fs from "node:fs";
import { ROOT, log, readJSON, writeJSON, hasAI, claude, parseJSON, missingNumbers, notifyOwner } from "./lib.mjs";

const OUT = path.join(ROOT, "sf-data/articles.json");
const TOPICS = readJSON(path.join(ROOT, "automation/sf-topics.json"), []);
const DRY = process.argv.includes("--dry");
let FORCE = (process.argv.find((a) => a.startsWith("--slug=")) || "").slice(7);
const LANGS = { el: "Greek", en: "English", he: "Hebrew" };
const KEY = "5f3e9a1c7b2d4e8fa6c0b19d2e7f4a63";

const SYS = (lang) => `You are the editor of the S.F. Properties website, a real-estate agency in Athens, Greece (sales, rentals, villas, property management).
Write a helpful, well-structured guide article in ${LANGS[lang]} for people who want to buy, rent or invest in property in Greece.
STRICT RULES:
- Use ONLY the facts provided. Do not add any other numbers, percentages, amounts, dates, laws or names. You may explain the facts in plain words.
- No prices of specific properties. No promises of returns. No legal advice: say that the rules are confirmed with a lawyer for each case.
- Natural, native ${LANGS[lang]}; clear, warm, professional; short paragraphs. Write about 600–900 words.
- Write numbers with digits exactly as in the facts.
${lang === "he" ? "- Hebrew: write place names in Hebrew letters with the Latin name in brackets the first time.\n" : ""}- End with a short paragraph inviting the reader to contact S.F. Properties (WhatsApp or the form) for a private presentation.
Return ONLY JSON: {"title":"(max 65 characters)","desc":"(meta description, max 155 characters)","lead":"(one-paragraph intro)","sections":[{"h2":"...","paras":["..."],"bullets":["..."]}],"faq":[{"q":"question","a":"answer"}]}
Use 4–6 sections; "bullets" may be an empty array; 3–4 FAQ items.`;

const allText = (a) => [a.title, a.desc, a.lead, ...(a.sections || []).flatMap((s) => [s.h2, ...(s.paras || []), ...(s.bullets || [])]), ...(a.faq || []).flat()].join("\n");
const BAD = { el: /[\u0590-\u05FF\u0600-\u06FF\u0400-\u04FF\u3040-\u9FFF\uAC00-\uD7AF]/, en: /[\u0370-\u03FF\u0590-\u05FF\u0600-\u06FF\u0400-\u04FF\u3040-\u9FFF\uAC00-\uD7AF]/, he: /[\u0370-\u03FF\u1F00-\u1FFF\u0600-\u06FF\u0400-\u04FF\u3040-\u9FFF\uAC00-\uD7AF]/ };
const NEED = { el: /[\u0370-\u03FF]/g, he: /[\u0590-\u05FF]/g };
// Ελληνικά ονόματα/διεύθυνση που επιτρέπονται και στα en/he (η επίσημη διεύθυνση γράφεται στα ελληνικά)
const OK_GR = /Π\.\s?Π\.\s?Γερμανού|Γερμανού|Φιλοθέη|Σπύρ(?:ος|ου) Φίκια[ς]?|Σπυρίδων(?:ος)?|Φίκια[ς]?|ΓΕΜΗ|Αργυρούπολη/g;
const cleanFor = (lang, t) => !BAD[lang].test(lang === "el" ? t : t.replace(OK_GR, "")) && (!NEED[lang] || (t.match(NEED[lang]) || []).length > t.replace(/\s/g, "").length * 0.4);
const valid = (a) => a && typeof a.title === "string" && typeof a.lead === "string" && Array.isArray(a.sections) && a.sections.length >= 3 && Array.isArray(a.faq);

// Σειρά μοντέλων: αν το ένα είναι υπερφορτωμένο, δοκιμάζουμε το επόμενο
const MODELS = (process.env.SF_MODELS || "gemini-flash-latest,gemini-flash-lite-latest").split(",").map((x) => x.trim()).filter(Boolean);
const MANUAL = readJSON(path.join(ROOT, "automation/sf-articles-manual.json"), []);
const GAP_DAYS = Number(process.env.SF_GAP_DAYS || 6);
async function write(topic, lang) {
  const src = topic.facts.join("\n") + "\nYear: " + new Date().getFullYear();
  for (let attempt = 1; attempt <= 6; attempt++) {
    let a;
    process.env.GEMINI_MODEL = MODELS[Math.floor((attempt - 1) / 2) % MODELS.length];
    try { a = parseJSON(await claude({ system: SYS(lang), prompt: JSON.stringify({ topic: topic.topic, facts: topic.facts }), maxTokens: 9000, temperature: 0.4 })); }
    catch (e) {
      log(lang, "σφάλμα:", e.message.slice(0, 160), "(προσπάθεια", attempt + ")");
      if (/όριο|429|quota|rate/i.test(e.message)) await new Promise((r) => setTimeout(r, 65000)); // όριο ανά λεπτό: περιμένουμε
      continue;
    }
    if (a && Array.isArray(a.faq)) a.faq = a.faq.map((f) => Array.isArray(f) ? f : [f && f.q, f && f.a]).filter((f) => f[0] && f[1]);
    if (!valid(a)) { log(lang, "μη έγκυρο JSON (προσπάθεια", attempt + ")"); continue; }
    if (!cleanFor(lang, allText(a))) { log(lang, "λάθος γράμματα/γλώσσα (προσπάθεια", attempt + ")"); continue; }
    const bad = missingNumbers(allText(a), src);
    if (bad.length) { log(lang, "αριθμοί εκτός στοιχείων:", bad.join(", "), "(προσπάθεια", attempt + ")"); continue; }
    a.title = a.title.slice(0, 90); a.desc = String(a.desc || a.lead).slice(0, 170);
    return a;
  }
  return null;
}

async function main2(data) { FORCE = (process.argv.find((a) => a.startsWith("--slug=")) || "").slice(7); return multi(data); }
async function main() {
  const data = readJSON(OUT, { articles: [] });
  data.articles = data.articles || [];
  // χειρόγραφα άρθρα (ελεγμένα) μπαίνουν πρώτα, αν δεν υπάρχουν ήδη
  let fresh = null;
  for (const m of MANUAL) if (!data.articles.some((a) => a.slug === m.slug)) { data.articles.push(m); fresh = m; }
  if (fresh && !FORCE) { await finish(data, fresh); return; }
  // προτεραιότητα (άρθρα για την ίδια την εταιρεία): έως 2 την ημέρα, χωρίς να περιμένουμε τις 6 μέρες
  if (!FORCE) {
    let pri = []; try { pri = fs.readFileSync(path.join(ROOT, "automation/sf-priority.txt"), "utf8").split("\n").map((x) => x.trim()).filter(Boolean); } catch {}
    const have = new Set(data.articles.map((a) => a.slug));
    const next = pri.filter((x) => !have.has(x)).slice(0, 2);
    if (next.length) { process.argv.push("--slug=" + next.join(",") + ","); return main2(data); }
  }
  const last = data.articles.map((a) => a.date).sort().pop();
  if (!FORCE && last && (Date.now() - Date.parse(last + "T00:00:00Z")) / 864e5 < GAP_DAYS) { log("τελευταίο άρθρο", last, "→ το επόμενο σε", GAP_DAYS, "μέρες"); return; }
  const done = new Set(data.articles.map((a) => a.slug));
  if (FORCE.includes(",")) return multi(data);
  const topic = FORCE ? TOPICS.find((t) => t.slug === FORCE) : TOPICS.find((t) => !done.has(t.slug));
  if (!topic) { log("δεν έμειναν θέματα – προσθέστε στο sf-topics.json"); try { await notifyOwner("📰 sfproperties.gr: τελείωσαν τα θέματα των άρθρων – χρειάζονται νέα στο sf-topics.json"); } catch {} return; }
  if (!hasAI()) { log("χωρίς AI key"); return; }
  log("θέμα:", topic.slug);
  const art = { slug: topic.slug, date: new Date().toISOString().slice(0, 10) };
  for (const lang of Object.keys(LANGS)) {
    const a = await write(topic, lang);
    if (!a) { log("απέτυχε η γλώσσα", lang, "→ ξαναδοκιμάζει αύριο"); return; }
    art[lang] = a;
  }
  if (DRY) { console.log(JSON.stringify(art, null, 2).slice(0, 4000)); return; }
  data.articles = [...data.articles.filter((a) => a.slug !== art.slug), art];
  await finish(data, art);
}
async function multi(data) {
  const made = [];
  for (const sl of FORCE.split(",").map((x) => x.trim()).filter(Boolean)) {
    const t = TOPICS.find((x) => x.slug === sl); if (!t || !hasAI()) continue;
    const art = { slug: t.slug, date: new Date().toISOString().slice(0, 10) }; let ok = true;
    for (const lang of Object.keys(LANGS)) { const a = await write(t, lang); if (!a) { ok = false; break; } art[lang] = a; }
    if (!ok) { log("απέτυχε:", sl); continue; }
    data.articles = [...data.articles.filter((a) => a.slug !== art.slug), art]; made.push(art); log("✓", sl);
    await new Promise((r) => setTimeout(r, 30000));
  }
  if (!made.length || DRY) return;
  data.updated = new Date().toISOString(); writeJSON(OUT, data);
  const urls = made.flatMap((art) => [`/odigoi/${art.slug}/`, `/en/guides/${art.slug}/`, `/he/guides/${art.slug}/`]).map((p) => "https://sfproperties.gr" + p);
  writeJSON(path.join(ROOT, "sf-data/last-article.json"), { slug: made.map((a) => a.slug).join(","), urls, key: KEY });
  try { await notifyOwner(`📰 ${made.length} νέα άρθρα στο sfproperties.gr:\n${made.map((a) => a.el.title).join("\n")}`); } catch {}
}
async function finish(data, art) {
  data.updated = new Date().toISOString();
  writeJSON(OUT, data);
  log("✓ γράφτηκε", art.slug);
  const urls = [`/odigoi/${art.slug}/`, `/en/guides/${art.slug}/`, `/he/guides/${art.slug}/`].map((p) => "https://sfproperties.gr" + p);
  // ειδοποίηση μηχανών αναζήτησης όταν το άρθρο θα είναι ήδη ορατό (ο worker κρατά cache) – το κάνει το workflow αργότερα
  writeJSON(path.join(ROOT, "sf-data/last-article.json"), { slug: art.slug, urls, key: KEY });
  try { await notifyOwner(`📰 Νέο άρθρο στο sfproperties.gr:\n${art.el.title}\n${urls.join("\n")}`); } catch {}
}
main().catch((e) => { console.error(e); process.exit(1); });
