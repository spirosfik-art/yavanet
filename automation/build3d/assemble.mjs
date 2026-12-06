// Συναρμολόγηση reel «χτίζουμε σε 3D»: κείμενα (Chrome, εβραϊκά) πάνω στα 6 στάδια + κάρτα τέλους.
//   node assemble.mjs <dir με stage1..6.png> <outDir>
import fs from "node:fs"; import path from "node:path"; import { execFileSync } from "node:child_process"; import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const [src, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });

const STAGES = [
  { tag: "צורות", sub: "רק הצורות, בלי צבע", d: 2.6, hook: "בנינו סמטה יוונית<br>ב-6 שלבים 👇" },
  { tag: "צבע", sub: "צבע אחד לכל דבר", d: 1.9 },
  { tag: "חומרים", sub: "סיד, אבן ועץ", d: 1.9 },
  { tag: "אור", sub: "שמש של שעת זהב", d: 1.9 },
  { tag: "פרחים", sub: "בוגנוויליה ועציצים", d: 1.9 },
  { tag: "ערב", sub: "האורות נדלקים", d: 3.6 },
];
const END = 2.6, FPS = 30, X = 0.3;

const FONT = `<link href="https://fonts.googleapis.com/css2?family=Heebo:wght@500;800;900&display=block" rel="stylesheet">`;
const css = `*{margin:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:transparent;font-family:Heebo,sans-serif;direction:rtl}
.top{position:absolute;top:120px;right:44px;left:44px}
.brand{display:inline-flex;align-items:center;gap:16px;background:rgba(8,24,40,.55);backdrop-filter:blur(6px);border-radius:60px;padding:14px 34px 14px 30px;color:#fff;font:800 46px Heebo}
.brand b{color:#F0B650}
.bars{display:flex;gap:12px;margin-top:30px}.bars i{flex:1;height:12px;border-radius:8px;background:rgba(255,255,255,.85)}.bars i.on{background:#F0B650}
.step{position:absolute;top:300px;right:44px;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.45)}
.row{display:flex;align-items:center;gap:22px}.n{font:900 200px/1 Heebo}.dot{width:28px;height:28px;border-radius:50%;background:#F0B650}
.tag{background:#F0B650;color:#16202A;font:900 120px/1 Heebo;padding:14px 40px 26px;border-radius:30px;text-shadow:none;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.sub{font:800 64px Heebo;margin-top:18px}
.hook{position:absolute;bottom:330px;right:60px;left:60px;text-align:center;color:#fff;font:900 96px/1.15 Heebo;text-shadow:0 6px 26px rgba(0,0,0,.6)}
.end{position:absolute;inset:0;background:linear-gradient(180deg,rgba(6,20,36,0) 30%,rgba(6,20,36,.82) 62%);display:flex;flex-direction:column;justify-content:flex-end;align-items:center;padding-bottom:300px;color:#fff;text-align:center;gap:26px}
.end h1{font:900 104px/1.1 Heebo}.end p{font:800 58px Heebo;opacity:.95}.end .u{margin-top:16px;background:#F0B650;color:#16202A;font:900 64px Heebo;padding:16px 46px 24px;border-radius:50px;direction:ltr}`;
const page = (body) => `<!doctype html><html dir="rtl"><head><meta charset="utf-8">${FONT}<style>${css}</style></head><body>${body}</body></html>`;
const head = (k) => `<div class=top><div class=brand><b>יוונט</b> · בונים את יוון ב-3D</div><div class=bars>${STAGES.map((_, i) => `<i class="${i <= k ? "on" : ""}"></i>`).join("")}</div></div>`;
const html = STAGES.map((s, k) => page(`${head(k)}<div class=step><div class=row><span class=n>${k + 1}</span><span class=dot></span><span class=tag>${s.tag}</span></div><div class=sub>${s.sub}</div></div>${s.hook ? `<div class=hook>${s.hook}</div>` : ""}`));
html.push(page(`${head(5)}<div class=end><h1>ככה נראה ערב<br>באיים של יוון 🇬🇷</h1><p>🔖 שמרו לטיול הבא<br>📤 שלחו למי שטס ליוון</p><div class=u>yavanet.gr</div></div>`));

const { chromium } = require(process.env.PW_MODULE || "playwright");
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
for (let i = 0; i < html.length; i++) {
  await p.setContent(html[i]); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
  await p.screenshot({ path: path.join(out, `ov${i}.png`), omitBackground: true });
}
await b.close();

// κάθε κλιπ: αργό ζουμ (στο τελευταίο πιο έντονο «push-in») + κείμενο
const segs = [...STAGES.map((s, i) => ({ img: path.join(src, `stage${i + 1}.png`), d: s.d, z: i === 5 ? 0.12 : 0.035, ov: i })),
  { img: path.join(src, "stage6.png"), d: END, z: 0.04, ov: 6, start: 1.12 }];
segs.forEach((s, i) => {
  const n = Math.round((s.d + X) * FPS), z0 = s.start || 1;
  const zoom = `${z0}+${s.z}*on/${n}`;
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", s.img, "-i", path.join(out, `ov${s.ov}.png`), "-filter_complex",
    `[0:v]scale=2160:3840,zoompan=z='${zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=${n}:s=1080x1920:fps=${FPS}[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]`,
    "-map", "[v]", "-frames:v", String(n), "-c:v", "libx264", "-crf", "17", "-preset", "medium", path.join(out, `seg${i}.mp4`)], { stdio: "inherit" });
});
// ενώνουμε με σύντομο crossfade
let f = "", last = "[0:v]", t = 0;
for (let i = 1; i < segs.length; i++) {
  t += segs[i - 1].d; const o = i === segs.length - 1 ? "[v]" : `[x${i}]`;
  f += `${last}[${i}:v]xfade=transition=fade:duration=${X}:offset=${t.toFixed(2)}${o};`; last = o;
}
const total = segs.reduce((a, s) => a + s.d, 0) + X;
execFileSync("ffmpeg", ["-y", "-loglevel", "error", ...segs.flatMap((_, i) => ["-i", path.join(out, `seg${i}.mp4`)]), "-f", "lavfi", "-t", total.toFixed(2), "-i", "anullsrc=r=44100:cl=stereo",
  "-filter_complex", f.replace(/;$/, ""), "-map", "[v]", "-map", `${segs.length}:a`, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", path.join(out, "reel3d.mp4")], { stdio: "inherit" });
execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", path.join(out, "reel3d.mp4"), "-vf", `fps=${(7 / total).toFixed(4)},scale=270:480,tile=7x1`, "-frames:v", "1", path.join(out, "preview.jpg")], { stdio: "inherit" });
console.log("✓ reel3d.mp4", total.toFixed(1) + "s");
