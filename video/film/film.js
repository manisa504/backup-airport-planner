// Every frame is drawn from the time t alone, so the film is the same each time it is rendered.
import data from "/site/data.js";
import { evening, chart, dots, ease, NIGHT, DAY, FONT } from "/site/draw.js";
const c = document.querySelector("#c"), g = c.getContext("2d", { alpha: false }), W = 1920, H = 1080;
const timing = await (await fetch("/video/out/timing.json")).json();
const live = await (await fetch("/reports/live.json")).json(), test = (await (await fetch("/reports/results.json")).json()).test;
const S = Object.fromEntries(timing.scenes.map((s) => [s.id, s]));
const image = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error(src)); i.src = src; });
const shots = Object.fromEntries(await Promise.all(["app", "phone"].map(async (n) => [n, await image(`/video/out/shots/${n}.png`)])));
await Promise.all([500, 650, 780].map((w) => document.fonts.load(`${w} 40px ${FONT}`)));
const cache = new Map();
async function clip(name, p) {
  const n = window.counts?.[name]; if (!n) return null;
  const k = Math.min(n, 1 + Math.floor(Math.max(0, p) * (n - 1))), src = `/video/out/frames/${name}/${String(k).padStart(4, "0")}.jpg`;
  if (!cache.has(src)) { if (cache.size > 4) cache.clear(); cache.set(src, await image(src)); }
  return cache.get(src);
}
const say = (text, x, y, size, { weight = 650, color = NIGHT.ink, align = "left", alpha = 1 } = {}) => { g.save(); g.globalAlpha = alpha; g.font = `${weight} ${size}px ${FONT}`; g.fillStyle = color; g.textAlign = align; g.textBaseline = "alphabetic"; g.fillText(text, x, y); g.restore(); };
const box = (x, y, w, h, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const picture = (i, x, y, w, alpha = 1) => { const h = w * i.height / i.width; g.save(); g.globalAlpha = alpha; g.shadowColor = "rgba(0,0,0,.5)"; g.shadowBlur = 60; box(x, y, w, h, 18, "#fff"); g.shadowBlur = 0; g.beginPath(); g.roundRect(x, y, w, h, 18); g.clip(); g.drawImage(i, x, y, w, h); g.restore(); };
// The time at which a spoken line starts, found by its first words.
const at = (words) => { const l = timing.captions.find((x) => x[2].startsWith(words)); if (!l) throw new Error(`no caption: ${words}`); return l[0]; };

const note = (x = 60, y = 78) => { g.font = `500 28px ${FONT}`; const text = "AI illustration, not San Diego", w = g.measureText(text).width + 36; box(x, y - 34, w, 50, 10, "rgba(5,14,19,.6)"); say(text, x + 18, y, 28, { weight: 500 }); };
const footage = async (name, p) => { const f = await clip(name, p); if (f) g.drawImage(f, 0, 0, W, H); };
const paper = () => { g.fillStyle = "#ffffff"; g.fillRect(0, 0, W, H); };

const PANEL = "#17303c";
const scene = {
  async fog(t, p) { await footage("fog", p); note(); },
  async evening(t, p) {
    const k = 1.75; g.save(); g.scale(k, k); evening(g, data, 1760 / k, 900 / k, 1190 + 190 * ease(t / (S.evening.seconds - 1.6)), { left: 80 / k, top: 20 / k, from: 1200 }); g.restore();
  },
  async fuel(t, p) { await footage("fuel", p); note(); },
  async chart(t, p, now) {
    const answer = at("At 5 pm, this"), stay = at("The project suggested");
    paper(); say("San Diego, October 30, 2025", 120, 92, 50, { weight: 750, color: DAY.ink });
    chart(g, data, 1680, 780, { now: 1021 + 389 * ease((now - S.chart.voice - 3.2) / 4.6), promise: 1, answer: ease((now - answer - 1) / .6), left: 120, top: 130, size: 29 });
    const a = ease((now - stay - .8) / .6), text = `Backup: Ontario, ${Math.round(data.backup[1])} nautical miles away`; g.font = `650 38px ${FONT}`; const w = g.measureText(text).width + 48;
    if (a > 0) { g.save(); g.globalAlpha = a; box(1800 - w, 40, w, 72, 10, "#d5ebf0"); g.restore(); say(text, 1824 - w, 89, 38, { color: DAY.line, alpha: a }); }
  },
  async how(t) {
    const a = ease(t / .8), b = ease((t - 3.4) / .9);
    picture(shots.app, 110 - 50 * b, 110 + 40 * (1 - a), 1130, a); picture(shots.phone, 1370, 70 + 60 * (1 - b), 400, b);
  },
  async score(t, p, now) {
    const five = test.found["5%"], x = 720, w = 860 / five.model, flags = timing.captions.find((c) => c[2].includes("percent of its"))[0], f = ease((now - flags) / .6), n = (v) => Math.round(v).toLocaleString("en-US");
    paper(); say("Bad arrival times found with the same number of flags", 160, 150, 58, { weight: 780, color: DAY.ink }); say(`${n(five.flagged)} flags for each method, July 2025 to September 2026`, 160, 208, 36, { weight: 500, color: DAY.soft });
    [["This project", five.model, DAY.line], ["Weather Service guidance", five.guidance, "#7fb4c3"], ["Official forecast", five.forecast, "#b9c9d0"]].forEach(([name, v, color], i) => {
      const y = 270 + i * 126, k = ease((now - S.score.voice - 1.2 - i * .5) / 1.4); say(name, 160, y + 64, 40, { color: DAY.ink, alpha: k }); if (k > 0) box(x, y, v * w * k, 96, 8, color); say(n(v * k), x + v * w * k + 22, y + 66, 46, { weight: 750, color: DAY.ink, alpha: k });
    });
    if (f > 0) { const part = five.model / five.flagged; say("Weather at the flagged arrival times", 160, 716, 38, { color: DAY.ink, alpha: f }); g.save(); g.globalAlpha = f; box(160, 746, 1600, 100, 8, "#cbdde3"); box(160, 746, 1600 * part, 100, 8, DAY.away); g.restore(); say(`${Math.round(part * 100)}% bad`, 190, 811, 42, { weight: 750, color: "#fff", alpha: f }); say(`${100 - Math.round(part * 100)}% good`, 190 + 1600 * part, 811, 42, { weight: 750, color: DAY.ink, alpha: f }); }
  },
  async live(t, p, now) {
    const run = live.replays, match = at("All "), broken = at("With two broken"), x = 720, size = 104, gap = 27, start = S.live.voice;
    say("July 16, 2026 on Google Cloud, eight decisions (UTC)", 160, 160, 58, { weight: 780 });
    const failed = Object.keys(run.faults.without_answer).map((d) => new Date(d).getUTCHours() / 3);
    [["Normal day", start + .6], ["Every start sent twice", start + 1.3], ["Two broken sources", broken]].forEach(([name, from], i) => {
      const y = 250 + i * 160; say(name, 160, y + 66, 42, { weight: 600, alpha: ease((now - from + .3) / .5) });
      for (let k = 0; k < 8; k++) { const a = ease((now - from - k * .16) / .35), bad = i === 2 && failed.includes(k), X = x + k * (size + gap); if (a <= 0) continue; g.save(); g.globalAlpha = a; box(X, y, size, size, 10, bad ? NIGHT.away : NIGHT.here); g.restore(); say(`${k * 3}:00`, X + size / 2, y + 64, 34, { align: "center", color: "#0d1c24", alpha: a }); }
    });
    const d = ease((now - match) / .6), e = ease((now - broken - 1.6) / .6);
    if (d > 0) { g.save(); g.globalAlpha = d; box(160, 746, 1600, 140, 14, PANEL); g.restore(); say(`${run.clean.expected.toLocaleString("en-US")} of ${run.clean.expected.toLocaleString("en-US")} answers matched`, 204, 832, 42, { color: NIGHT.here, alpha: d }); say("2 decisions without an answer", 1716, 832, 42, { align: "right", color: NIGHT.away, alpha: e }); }
  },
  async end(t, p) {
    await footage("landing", p); g.fillStyle = "rgba(6,16,22,.3)"; g.fillRect(0, 0, W, H); note();
    const a = ease(t / .9); say("Backup Airport Planner", W / 2, 330, 130, { weight: 780, align: "center", alpha: a }); say("Which flights may need a backup airport when the forecast looks good?", W / 2, 416, 44, { weight: 500, align: "center", alpha: a });
  },
};
function caption(now) {
  const l = timing.captions.find((x, i) => now >= x[0] - .05 && now < Math.min(x[1] + .35, timing.captions[i + 1]?.[0] - .05 || 1e9)); if (!l) return;
  g.font = `650 42px ${FONT}`; const w = g.measureText(l[2]).width + 56; box(W / 2 - w / 2, 946, w, 76, 12, "rgba(5,14,19,.86)"); say(l[2], W / 2, 999, 42, { align: "center" });
}
window.seek = async (now) => {
  const list = timing.scenes, i = Math.max(0, list.findLastIndex((s) => now >= s.start)), s = list[i], t = now - s.start;
  g.globalAlpha = 1; g.fillStyle = "#0d1c24"; g.fillRect(0, 0, W, H);
  await scene[s.id](t, t / s.seconds, now);
  const left = s.seconds - t, veil = Math.max(1 - ease(t / .35), i === list.length - 1 ? 1 - ease(left / .7) : 1 - ease(left / .3));
  if (veil > 0) { g.save(); g.globalAlpha = veil; g.fillStyle = "#081318"; g.fillRect(0, 0, W, H); g.restore(); }
  caption(now);
};
window.frame = async (now) => { await window.seek(now); return c.toDataURL("image/jpeg", .94).slice(23); };
window.total = timing.total; window.ready = true;
