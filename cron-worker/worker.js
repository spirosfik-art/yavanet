// Ακριβές ρολόι για τις αυτοματοποιήσεις: το cron του GitHub καθυστερεί ώρες ή χάνει εκτελέσεις.
// Τρέχει κάθε 5 λεπτά στο Cloudflare, κοιτάζει την ώρα Αθήνας (σωστά και με θερινή ώρα) και ξεκινά ό,τι έχει έρθει η ώρα του.
const REPO = "spirosfik-art/yavanet";
const DAILY = [
  // Δεκ 2026: σταμάτησαν τα αυτόματα reels, carousels και ig-batch (μόνο επιλεγμένα reels χειροκίνητα).
  // [ώρα Αθήνας "HH:MM", ημέρες (0=Κυρ … 6=Σάβ) ή null για όλες, workflow, inputs]
  ["08:25", null, "ig-stories.yml", { kind: "morning", publish: "yes", sched: "1" }],
  ["12:50", null, "ig-stories.yml", { kind: "topic", publish: "yes", sched: "1" }],
  ["20:40", null, "ig-stories.yml", { kind: "evening", publish: "yes", sched: "1" }],
  // 3D reel «בונים את יוון»: φτιάχνεται Δευ/Τετ/Παρ και στέλνεται στο Telegram· ανεβαίνει μόνο με έγκριση
  ["10:20", [1, 3, 5], "build3d.yml", { notify: "yes" }],
  // 17/12/2026: ξανά 1 reel την ημέρα αυτόματα (από οδηγό του site), βράδυ που πάει καλύτερα
  ["19:05", null, "meta.yml", { task: "reel", mode: "guide" }],
];
function athens(d) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Athens", hour: "2-digit", minute: "2-digit", hour12: false, weekday: "short" }).formatToParts(d).map((x) => [x.type, x.value]));
  return { h: +p.hour % 24, m: +p.minute, wd: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(p.weekday) };
}
function due(d) {
  const t = athens(d), hm = `${String(t.h).padStart(2, "0")}:${String(t.m - (t.m % 5)).padStart(2, "0")}`, out = [];
  for (const [at, days, wf, inputs] of DAILY) if (at === hm && (!days || days.includes(t.wd))) out.push([wf, inputs]);
  const m5 = t.m - (t.m % 5);
  if (m5 === 15 && t.h >= 7 && t.h <= 22) out.push(["ig-stories.yml", { kind: "alerts", publish: "yes", sched: "1" }]);
  if ((m5 === 5 || m5 === 35) && t.h >= 7 && t.h <= 23) out.push(["meta.yml", { task: "comments" }]);
  if (m5 % 10 === 0 && t.h >= 7) out.push(["instant-social.yml", {}]);
  return out;
}
async function dispatch(env, wf, inputs) {
  const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/dispatches`, {
    method: "POST",
    headers: { authorization: `Bearer ${env.GH_TOKEN}`, accept: "application/vnd.github+json", "user-agent": "yavanet-cron", "content-type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs }),
  });
  if (r.status !== 204 && env.TELEGRAM_BOT_TOKEN) {
    const txt = `⚠️ yavanet-cron: δεν ξεκίνησε το ${wf} ${JSON.stringify(inputs)} (HTTP ${r.status}) ${(await r.text()).slice(0, 200)}`;
    await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ chat_id: env.TELEGRAM_OWNER_CHAT_ID, text: txt }) });
  }
  return r.status;
}
export default {
  async scheduled(event, env, ctx) {
    for (const [wf, inputs] of due(new Date(event.scheduledTime))) ctx.waitUntil(dispatch(env, wf, inputs));
  },
  async fetch(req, env) {
    const u = new URL(req.url);
    if (u.pathname === "/ok") { // έγκριση 3D reel από το Telegram: ένα πάτημα → δημοσίευση
      const r = u.searchParams.get("r") || "", k = u.searchParams.get("k") || "";
      const h = [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${env.GH_TOKEN}:b3d:${r}`)))].map((x) => x.toString(16).padStart(2, "0")).join("").slice(0, 20);
      const page = (t) => new Response(`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><body style="font:600 22px system-ui;text-align:center;padding:60px 20px;background:#0B3A5B;color:#fff">${t}</body>`, { headers: { "content-type": "text/html; charset=utf-8" } });
      if (!r || k !== h) return page("⚠️ Ο σύνδεσμος δεν ισχύει");
      const st = await dispatch(env, "meta.yml", { task: "publish-b3d" });
      return page(st === 204 ? "✅ Εγκρίθηκε!<br><br>Το 3D reel ανεβαίνει σε Instagram και Facebook σε 2–3 λεπτά." : "⚠️ Κάτι δεν πήγε καλά (" + st + ")");
    }
    const now = new Date();
    return new Response(JSON.stringify({ athens: athens(now), due_now: due(now) }), { headers: { "content-type": "application/json" } });
  },
};
