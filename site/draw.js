// Drawing code that the story page and the README pictures share. Every value comes from site/data.js.
export const NIGHT = { here: "#7fc3d8", away: "#ff7d45", ink: "#eef4f7", soft: "#a3b8c3", grid: "rgba(163,184,195,.26)" };
export const DAY = { ink: "#15232b", soft: "#50636e", line: "#0f6e84", low: "#e4e9ec", promise: "#d5ebf0", away: "#c8430f", here: "#7fb4c3", grid: "#dfe6ea", limit: "#15232b" };
export const FONT = '"Schibsted Grotesk Variable", "Avenir Next", "Segoe UI", sans-serif';
const clamp = (x) => Math.max(0, Math.min(1, x));
export const ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const clock = (m) => { const h = Math.floor(m / 60) % 24; return `${h % 12 || 12}:${String(Math.floor(m) % 60).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`; };
/** The last report at minute t. */
export const seen = (data, t) => data.sight.reduce((v, [m, miles]) => (m <= t ? miles : v), data.sight[0][1]);
export const milesText = (v) => (v >= 1 ? `${v % 1 ? v.toFixed(1) : v} mile${v === 1 ? "" : "s"}` : v >= 0.7 ? "3/4 mile" : v >= 0.4 ? "1/2 mile" : v >= 0.2 ? "1/4 mile" : "1/8 mile");

/** The evening at minute t. A dot moves to the runway until its planned arrival. It turns away when the flight diverted. Fog follows the reports. */
export function evening(ctx, data, w, h, t, { left = 0, top = 0, from = 1020 } = {}) {
  const s = Math.max(12, Math.min(18, w / 42)), L = left + s, W = w - 2 * s, head = s * 6, foot = s * 2.6, H = h - head - foot, ground = top + head + H, r = Math.max(3.5, Math.min(8, w / 92));
  const X = (ahead) => L + W * 0.1 + (ahead / 75) * W * 0.88, Y = (ahead) => ground - s * 0.5 - (ahead / 75) * H * 0.74;
  ctx.save(); ctx.textBaseline = "middle"; ctx.lineCap = "round";
  ctx.strokeStyle = NIGHT.grid; ctx.lineWidth = 1; ctx.setLineDash([3, 7]); ctx.beginPath(); ctx.moveTo(X(0), Y(0)); ctx.lineTo(X(75), Y(75)); ctx.stroke(); ctx.setLineDash([]);
  ctx.strokeStyle = NIGHT.soft; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(L, ground); ctx.lineTo(X(0) + s * 2, ground); ctx.stroke();
  let away = 0;
  data.flights.forEach(([m, city], i) => {
    if (city && m >= from && m <= t) away++;
    const ahead = m - t; if (ahead > 75 || ahead < -26) return;
    const off = (((i * 0.61803398875) % 1) - 0.5) * H * 0.16, turn = city ? ease((14 - ahead) / 34) : 0, a = Math.max(0, ahead);
    let x = X(a), y = Y(a) + off * clamp(a / 22);
    if (city) { x = X(Math.max(ahead, 14)) + turn * W * 0.2; y = Y(Math.max(ahead, 14)) + off * clamp(14 / 22) - turn * H * 0.62; }
    ctx.globalAlpha = clamp((75 - ahead) / 6) * (city ? 1 - ease((turn - 0.6) / 0.4) : ahead < 0 ? clamp(1 + ahead / 7) : 1);
    ctx.fillStyle = turn > 0.02 ? NIGHT.away : NIGHT.here; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
    if (turn > 0.12 && w > 420) { ctx.font = `600 ${s * 0.9}px ${FONT}`; ctx.textAlign = "left"; ctx.fillText(city, x + r + 5, y); }
  });
  ctx.globalAlpha = 1;
  // The fog grows as the visibility falls. It changes in the ten minutes before a report, because the change happened between two reports.
  let v = data.sight[0][1]; data.sight.forEach(([m, miles], k) => { if (k) v += (miles - data.sight[k - 1][1]) * ease((t - m + 10) / 10); });
  const fog = clamp((8 - v) / 8), mist = Object.assign(document.createElement("canvas"), { width: Math.ceil(w), height: Math.ceil(h) }), m = mist.getContext("2d"), floor = head + H;
  for (let k = 0; k < 4; k++) { const tall = H * (0.16 + 0.13 * k) * (0.5 + fog * 0.6), g = m.createLinearGradient(0, floor - tall, 0, floor + s * 2.4); g.addColorStop(0, "rgba(190,206,214,0)"); g.addColorStop(0.6, `rgba(190,206,214,${0.24 * fog})`); g.addColorStop(1, "rgba(190,206,214,0)"); m.fillStyle = g; m.fillRect(0, floor - tall, w, tall + s * 2.4); }
  const side = m.createLinearGradient(0, 0, w, 0); side.addColorStop(0, "transparent"); side.addColorStop(0.36, "#000"); side.addColorStop(0.68, "#000"); side.addColorStop(1, "transparent"); m.globalCompositeOperation = "destination-in"; m.fillStyle = side; m.fillRect(0, 0, w, h); ctx.drawImage(mist, left, top);
  const now = seen(data, t); ctx.textAlign = "left"; ctx.fillStyle = NIGHT.ink; ctx.font = `750 ${s * 2.5}px ${FONT}`; ctx.fillText(clock(t), L, top + s * 1.5);
  ctx.font = `600 ${s * 1.15}px ${FONT}`; ctx.fillStyle = now < 3 ? NIGHT.away : NIGHT.ink; ctx.fillText(`Last report: visibility ${now >= 10 ? "10 miles or more" : milesText(now)}`, L, top + s * 3.8);
  ctx.fillStyle = NIGHT.soft; ctx.font = `500 ${s * 1.1}px ${FONT}`; ctx.fillText(`${away} flight${away === 1 ? "" : "s"} diverted since ${clock(from).replace(":00", "")}`, L, top + s * 5.5);
  ctx.fillText("San Diego", L, ground + s * 1.5); ctx.restore();
}

/** Visibility against the limit from 5 pm to 11:30 pm, with one mark for each flight. promise and answer fade in the forecast and the chances. */
export function chart(ctx, data, w, h, { now = 1410, promise = 1, answer = 1, left = 0, top = 0, size = 14 } = {}) {
  const A = 1020, B = 1410, s = size, L = left + s * 1.9, W = w - s * 2.6, X = (m) => L + ((m - A) / (B - A)) * W, marks = s * 5.2, foot = s * 2, head = s * 1.6, base = top + h - marks - foot, tall = h - marks - foot - head, Y = (v) => base - (v / 10) * tall;
  ctx.save(); ctx.textBaseline = "middle";
  ctx.fillStyle = DAY.low; ctx.fillRect(L, Y(3), W, base - Y(3));
  if (promise > 0) { ctx.globalAlpha = promise; ctx.fillStyle = DAY.promise; ctx.fillRect(L, Y(10), W, Y(6) - Y(10)); ctx.globalAlpha = 1; }
  for (let m = A; m <= B; m += 60) { ctx.strokeStyle = DAY.grid; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(m), Y(10)); ctx.lineTo(X(m), base + marks - s * 0.6); ctx.stroke(); ctx.fillStyle = DAY.soft; ctx.font = `500 ${s}px ${FONT}`; ctx.textAlign = "center"; ctx.fillText(clock(m).replace(":00", ""), X(m) + (m === A ? s * 0.6 : 0), base + marks + s * 0.7); }
  if (promise > 0) { ctx.globalAlpha = promise; ctx.fillStyle = DAY.promise; ctx.fillRect(X(1140), Y(9.1) - s * 0.8, X(1350) - X(1140), s * 1.6); ctx.fillStyle = DAY.line; ctx.font = `600 ${s}px ${FONT}`; ctx.textAlign = "center"; ctx.fillText(w < 480 ? "Forecast: 6 miles or more" : "Forecast at 5 pm: 6 miles or more", X(1250), Y(9.1)); ctx.globalAlpha = 1; }
  ctx.textAlign = "right"; ctx.font = `500 ${s}px ${FONT}`; ctx.fillStyle = DAY.soft; for (const v of [0, 3, 6, 10]) ctx.fillText(String(v), L - s * 0.5, Y(v));
  ctx.textAlign = "left"; ctx.fillText("Visibility in miles", left, top + s * 0.5);
  ctx.strokeStyle = DAY.limit; ctx.lineWidth = 1.5; ctx.setLineDash([6, 5]); ctx.beginPath(); ctx.moveTo(L, Y(3)); ctx.lineTo(L + W, Y(3)); ctx.stroke(); ctx.setLineDash([]); ctx.fillStyle = DAY.ink; ctx.font = `600 ${s}px ${FONT}`; ctx.fillText("Limit of the rule: 3 miles", L + s * 0.6, Y(3) + s * 0.95);
  const pts = data.sight.filter(([m]) => m <= now); ctx.strokeStyle = DAY.line; ctx.lineWidth = Math.max(2.6, s * 0.17); ctx.lineJoin = "round"; ctx.beginPath(); ctx.save(); ctx.beginPath(); ctx.rect(L, top, W, h); ctx.clip();
  ctx.beginPath(); pts.forEach(([m, v], k) => { if (k) ctx.lineTo(X(m), Y(v)); else ctx.moveTo(X(m), Y(v)); });
  const next = data.sight.find(([m]) => m > now), last = pts.at(-1); if (next && last) { const q = (now - last[0]) / (next[0] - last[0]); ctx.lineTo(X(now), Y(last[1] + (next[1] - last[1]) * q)); } ctx.stroke(); ctx.restore();
  ctx.strokeStyle = DAY.ink; ctx.lineWidth = 1; ctx.fillStyle = DAY.soft; ctx.font = `500 ${s}px ${FONT}`; ctx.textAlign = "left"; ctx.fillText("Flights by planned arrival", L, base + s * 1.3);
  const lane = new Map(); data.flights.filter(([m]) => m <= Math.min(now, B)).forEach(([m, city]) => { const slot = Math.floor(m / 6), k = lane.get(slot) ?? 0; lane.set(slot, k + 1); ctx.fillStyle = city ? DAY.away : DAY.here; ctx.beginPath(); ctx.arc(X(slot * 6 + 3), base + marks - s * 1.15 - k * s * 0.62, Math.min(s * 0.3, W / 150), 0, 7); ctx.fill(); });
  if (answer > 0) {
    const short = w < 480, bw = short ? W * 0.42 : Math.min(s * 17, W * 0.44), bx = L + s * 0.6, by = Y(6) + s * 0.5, bh = Math.max(s * 3, Y(3) - by - s * 0.5); ctx.globalAlpha = answer; ctx.fillStyle = "#fff"; ctx.strokeStyle = DAY.away; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 6); ctx.fill(); ctx.stroke();
    ctx.fillStyle = DAY.away; ctx.font = `750 ${s * 1.7}px ${FONT}`; const big = `${Math.round(data.chance * 100)}%`; ctx.fillText(big, bx + s * 0.7, by + bh / 2); const gap = ctx.measureText(big).width + s * 1.3; ctx.fillStyle = DAY.ink; ctx.font = `600 ${s * 0.95}px ${FONT}`; ctx.fillText(short ? "bad weather" : "chance of bad weather", bx + gap, by + bh / 2 - s * 0.6); ctx.fillText(short ? "8 to 10 pm" : "from 8 to 10 pm", bx + gap, by + bh / 2 + s * 0.6); ctx.globalAlpha = 1;
  }
  ctx.restore();
}

/** 100 flights with extra fuel. The first count of them are filled: they met weather below the limit. */
export function dots(ctx, w, h, count, { left = 0, top = 0, columns = 20 } = {}) {
  const k = Math.min(w / columns, h / (100 / columns)), r = k * 0.34;
  ctx.save();
  for (let i = 0; i < 100; i++) { const on = clamp(count - i); ctx.beginPath(); ctx.arc(left + (i % columns + 0.5) * k, top + (Math.floor(i / columns) + 0.5) * k, r, 0, 7); ctx.fillStyle = "#cbdde3"; ctx.fill(); if (on > 0) { ctx.globalAlpha = on; ctx.fillStyle = DAY.away; ctx.fill(); ctx.globalAlpha = 1; } }
  ctx.restore();
}
