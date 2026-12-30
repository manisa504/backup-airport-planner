import data from "./data.js";
import { evening, chart, dots, FONT } from "./draw.js";

const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
function fit(canvas) {
  const ratio = Math.min(2, devicePixelRatio || 1), w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) { canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio); }
  const ctx = canvas.getContext("2d"); ctx.setTransform(ratio, 0, 0, ratio, 0, 0); ctx.clearRect(0, 0, w, h);
  return [ctx, w, h];
}
function run(ms, draw) {
  if (still) return draw(1);
  const start = performance.now(); let live = true;
  (function tick(now) { if (!live) return; const t = Math.min(1, Math.max(0, now - start) / ms); draw(t); if (t < 1) requestAnimationFrame(tick); })(start);
  return () => { live = false; };
}

// Opening: San Diego from 7:00 pm to 10:45 pm
const sky = $("#evening"), END = 1362;
let minute = END, stopSky = null;
const paintSky = () => { const [c, w, h] = fit(sky); evening(c, data, w, h, minute); };
const play = () => { stopSky?.(); stopSky = run(24000, (t) => { minute = still ? 1275 : 1140 + (END - 1140) * t; paintSky(); }); };
$("#again").addEventListener("click", play);
if (still) $("#again").hidden = true;

// The evening in four steps
const views = [{ now: 1021, promise: 1, answer: 0 }, { now: 1021, promise: 1, answer: 1 }, { now: 1273, promise: 1, answer: 1 }, { now: 1410, promise: 1, answer: 1 }], field2 = $("#chart");
let now = { now: 1021, promise: 0, answer: 0 }, stop = null, step = -1;
const paintChart = () => { const [c, w, h] = fit(field2); chart(c, data, w, h, { ...now, size: w < 480 ? 11 : 14 }); };
function go(i) {
  if (i === step) return;
  step = i; stop?.(); const from = { ...now }, to = views[i];
  $$(".step").forEach((s, k) => s.classList.toggle("on", k === i));
  stop = run(1400, (t) => { now = Object.fromEntries(Object.keys(to).map((k) => [k, from[k] + (to[k] - from[k]) * t])); paintChart(); });
}

// One hundred flights with extra fuel
const field = $("#dots"), share = $("#share");
let count = 0, touched = false, stopDots = null;
const paintDots = () => { const [c, w, h] = fit(field); dots(c, w, h, count, { columns: w < 480 ? 10 : 20 }); };
function choose() {
  const [s, right, found] = data.shares[+share.value - 1], n = Math.round(right * 100), from = count; stopDots?.();
  $("#share-name").textContent = `Extra fuel for ${s} of every 100 flights`; share.setAttribute("aria-valuetext", `${s} of every 100 flights`);
  $("#dots-text").textContent = `Of 100 flights with the extra fuel, about ${n} met weather below the limit, and ${100 - n} carried it for nothing. They include ${Math.round(found * 100)}% of all flights that met such weather.`;
  field.setAttribute("aria-label", `Of 100 flights with the extra fuel, about ${n} met weather below the limit.`);
  stopDots = run(400, (t) => { count = from + (n - from) * t; paintDots(); });
}
share.addEventListener("input", () => { touched = true; choose(); });

// Diagram tabs
const tabs = $$('[role="tab"]');
function open(tab, focus) {
  for (const t of tabs) { const on = t === tab; t.setAttribute("aria-selected", String(on)); t.tabIndex = on ? 0 : -1; $(`#${t.getAttribute("aria-controls")}`).hidden = !on; }
  if (focus) tab.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener("click", () => open(t));
  t.addEventListener("keydown", (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); open(tabs[(i + d + tabs.length) % tabs.length], true); } });
});
const large = $("#large");
$$(".enlarge").forEach((b) => b.addEventListener("click", () => { const image = b.querySelector("img"); $("#large img").src = image.src; $("#large img").alt = image.alt; large.showModal(); }));
$("#close").addEventListener("click", () => large.close());

document.fonts.load(`500 14px ${FONT}`).finally(() => {
  play();
  const watch = new IntersectionObserver((items) => items.forEach((i) => { if (i.isIntersecting) go(+i.target.dataset.step); }), { rootMargin: innerWidth <= 800 ? "-70% 0px -20% 0px" : "-40% 0px -40% 0px" });
  if (still) go(3); else { $$(".step").forEach((s) => watch.observe(s)); paintChart(); }
  const near = new IntersectionObserver((items) => { if (items.some((i) => i.isIntersecting)) { if (!touched) choose(); near.disconnect(); } }, { threshold: 0.3 });
  near.observe(field); paintDots();
});
addEventListener("resize", () => { paintSky(); paintChart(); paintDots(); });
document.documentElement.dataset.ready = "yes";
