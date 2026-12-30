// Backup Airport Planner. Replays saved days. All text is set with textContent, never as HTML.
const main = document.querySelector("#main"), cache = new Map();
const load = (path) => {
  if (!cache.has(path)) cache.set(path, fetch(`data/${path}`).then((r) => { if (!r.ok) throw new Error(path); return r.json(); }));
  return cache.get(path);
};
const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`, num = (x) => x.toLocaleString("en-US"), some = (n, one, many = `${one}s`) => `${num(n)} ${n === 1 ? one : many}`;
const nice = (d) => new Date(`${d}T12:00:00`).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
const at = (ms, zone) => new Date(ms).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: zone }).toLowerCase();
const CITY = { ATL: "Atlanta", AUS: "Austin", BNA: "Nashville", BOS: "Boston", BWI: "Baltimore", CLT: "Charlotte", DAL: "Dallas Love Field", DCA: "Washington National", DEN: "Denver", DFW: "Dallas Fort Worth", DTW: "Detroit", EWR: "Newark", FLL: "Fort Lauderdale", IAH: "Houston Intercontinental", JFK: "New York JFK", LAS: "Las Vegas", LAX: "Los Angeles", LGA: "New York LaGuardia", MCO: "Orlando", MDW: "Chicago Midway", MIA: "Miami", MSP: "Minneapolis", ORD: "Chicago O'Hare", PHL: "Philadelphia", PHX: "Phoenix", SAN: "San Diego", SEA: "Seattle", SFO: "San Francisco", SLC: "Salt Lake City", TPA: "Tampa",
  IAD: "Washington Dulles", BDL: "Hartford", CLE: "Cleveland", CVG: "Cincinnati", IND: "Indianapolis", JAX: "Jacksonville", PIT: "Pittsburgh", RDU: "Raleigh", RIC: "Richmond", BHM: "Birmingham", MCI: "Kansas City", MEM: "Memphis", MKE: "Milwaukee", OKC: "Oklahoma City", SAT: "San Antonio", STL: "St. Louis", ABQ: "Albuquerque", BOI: "Boise", COS: "Colorado Springs", TUS: "Tucson", GEG: "Spokane", OAK: "Oakland", ONT: "Ontario, California", PDX: "Portland", SJC: "San Jose", SMF: "Sacramento" };
const EAST = "America/New_York", state = { share: 5, slot: null, truth: false };
const CEIL = [null, "below 200 feet", "200 to 400 feet", "500 to 900 feet", "1,000 to 1,900 feet", "2,000 to 3,000 feet", "3,100 to 6,500 feet", "6,600 to 12,000 feet", "above 12,000 feet or none"];
const VIS = [null, "below half a mile", "half a mile to 1 mile", "1 to 2 miles", "2 to 3 miles", "3 to 5 miles", "6 miles", "above 6 miles"];

function el(tag, attrs = {}, ...children) {
  const svg = ["svg", "path", "line", "rect", "text", "circle", "g", "title"].includes(tag);
  const node = svg ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) node.setAttribute(k, v === true ? "" : v);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}
function table(caption, heads, rows) {
  return el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": caption }, el("table", {}, el("caption", {}, caption),
    el("thead", {}, el("tr", {}, heads.map((h, i) => el("th", { scope: "col", class: i ? "n" : null }, h)))),
    el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c, i) => el(i ? "td" : "th", { class: i ? "n" : null, scope: i ? null : "row" }, c)))))));
}
const ceiling = (x) => (x === null ? "no ceiling value" : x >= 25000 ? "no ceiling" : `a ceiling of ${num(x)} feet`);
const miles = (x) => (x === null ? "no visibility value" : x > 6 ? "visibility above 6 miles" : `visibility of ${x === 1 ? "1 mile" : `${x} miles`}`);

// One row for each backup airport. The bar shows the distance. A filled bar has a chance of bad weather of at most 5%.
function strip(c) {
  const small = innerWidth < 620, W = small ? 320 : 860, L = small ? 104 : 170, R = small ? 86 : 330, row = 26, x = (m) => (m / 350) * (W - L - R);
  const label = `Backup airports near ${CITY[c.a]}: ${c.backups.map(([b, m, p]) => `${CITY[b]}, ${m} nautical miles, ${pct(p)} chance of weather below the limit`).join("; ")}`;
  const svg = el("svg", { viewBox: `0 0 ${W} ${c.backups.length * row + 4}`, role: "img", "aria-label": label });
  c.backups.forEach(([b, m, p], i) => { const y = i * row + 18, top = i ? null : "first"; svg.append(
    el("text", { class: top, x: 0, y }, small && CITY[b].length > 13 ? b : CITY[b]), el("rect", { class: p <= 0.05 ? "safe" : "risky", x: L, y: y - 11, width: Math.max(3, x(m)), height: 13, rx: 3 }),
    el("text", { class: top, x: L + x(m) + 8, y }, small ? `${m} mi, ${pct(p)}` : `${m} nautical miles, ${pct(p)} chance of weather below the limit`)); });
  return svg;
}

function card(c, t0, index, carry) {
  const zone = index.zones[c.a], t = t0 + c.k * 108e5, v = t + c.h * 36e5, [cig, vis, fcig, fvis, lcig, lvis, age, low] = c.seen, best = c.backups[0];
  const name = ([a, n, from, m]) => `${index.airlines[a] ?? a} ${n} from ${from}, planned ${at(t + m * 6e4, zone)}`;
  const truth = !state.truth ? null : el("p", { class: `truth ${c.bad ? "low" : ""}` },
    c.bad ? `The weather fell below the limit between ${at(v - 36e5, zone)} and ${at(v + 36e5, zone)}. ` : "The weather stayed above the limit. ", c.bad && !carry ? "The project missed this one. " : !c.bad && carry ? "These flights carried the fuel for nothing. " : "",
    c.dv ? `${some(c.dv, "flight")} diverted. ` : "No flight diverted. ", best && best[3] !== null ? `${CITY[best[0]]} ${best[3] ? "was below the limit" : "stayed above the limit"} one hour later.` : "");
  return el("li", { class: carry ? "carry" : null },
    el("div", { class: "who" }, el("b", {}, `${CITY[c.a]} (${c.a})`), el("span", {}, `${some(c.n, "flight")}, arriving ${at(v - 36e5, zone)} to ${at(v + 36e5, zone)} local time`)),
    el("div", {}, el("b", {}, `${Math.round(c.p * 100)}%`), el("span", {}, "chance of weather below the limit")),
    el("div", {}, el("b", {}, best ? CITY[best[0]] : "None in reach"), el("span", {}, best ? `first choice for a backup, ${best[1]} nautical miles away` : "No airport within 350 nautical miles had a good enough forecast.")),
    best ? el("div", { class: "strip chart" }, strip(c)) : null,
    el("p", { class: "fact" }, el("strong", {}, "Why: "), `The last airport report showed ${ceiling(cig)} and ${miles(vis)}. ${low ? `${some(low, "report")} in the last 3 hours ${low === 1 ? "was" : "were"} below the limit. ` : ""}The official forecast was ${Math.round(age / 6) / 10} hours old and showed at worst ${ceiling(fcig)} and ${miles(fvis)}. The Weather Service guidance gave a ceiling ${lcig === 8 ? CEIL[8] : `of ${CEIL[lcig]}`} and visibility ${/^(above|below)/.test(VIS[lvis]) ? VIS[lvis] : `of ${VIS[lvis]}`}.`),
    truth, el("details", {}, el("summary", {}, `Show the ${some(c.n, "flight")}`), el("ul", {}, c.f.map((f) => el("li", {}, name(f), state.truth && f[4] ? el("b", { class: "turned" }, " diverted") : null)))));
}

async function replay(index, arg) {
  const entry = index.days.find((d) => d.date === arg) ?? index.days.find((d) => d.date === "2026-07-16") ?? index.days[0];
  const day = await load(`${entry.date}.json`), t0 = Date.parse(day.start), cut = () => index.shares[state.share - 1], many = (cs) => cs.reduce((s, c) => s + c.n, 0);
  if (state.slot === null || state.day !== entry.date) {
    const load5 = [...Array(8).keys()].map((k) => many(day.cases.filter((c) => c.k === k && c.p >= index.shares[4].cutoff)));
    state.slot = load5.indexOf(Math.max(...load5)); state.day = entry.date; state.truth = false;
  }
  const when = el("select", { onchange: (e) => { location.hash = `#/day/${e.target.value}`; } }, index.days.map((d) => el("option", { value: d.date, selected: d === entry }, `${nice(d.date)}, ${d.kind === "most" ? "most flagged flights" : "middle day"}`)));
  const slot = el("select", { onchange: (e) => { state.slot = +e.target.value; draw(); } }, [...Array(8).keys()].map((k) => el("option", { value: k, selected: k === state.slot }, `${at(t0 + k * 108e5, EAST)} Eastern`)));
  const out = el("output", { for: "share" }), range = el("input", { id: "share", type: "range", min: 1, max: 10, step: 1, value: state.share, oninput: (e) => { state.share = +e.target.value; draw(); } });
  const trade = el("p"), heading = el("h2"), sum = el("p", { class: "muted" }), list = el("ul", { class: "flights" }), missed = el("div");
  const show = el("button", { type: "button", onclick: () => { state.truth = !state.truth; draw(); } });
  const draw = () => {
    const s = cut(), all = day.cases.filter((c) => c.k === state.slot), yes = all.filter((c) => c.p >= s.cutoff).sort((a, b) => b.p - a.p), no = all.filter((c) => c.p < s.cutoff), lost = no.filter((c) => c.bad).sort((a, b) => b.p - a.p);
    out.textContent = `${s.share} in 100 flights`; range.setAttribute("aria-valuetext", out.textContent);
    trade.textContent = `Over the whole test, this choice put backup fuel on ${num(s.flights)} flights. Of every 100 of them, ${Math.round(s.right * 100)} met weather below the limit and ${100 - Math.round(s.right * 100)} carried the fuel for nothing. The choice covered ${pct(s.found)} of all flights that met such weather.`;
    show.textContent = state.truth ? "Hide what happened" : "Show what happened"; show.setAttribute("aria-pressed", String(state.truth));
    heading.textContent = yes.length ? `Carry backup fuel: ${some(many(yes), "flight")}` : "No flight needs backup fuel at this time";
    sum.textContent = `The rule asks for no backup airport on ${some(many(all), "flight")} with this decision time. ${num(many(no))} of them stay below your line. A filled bar marks a backup airport with a chance of at most 5%.`;
    list.replaceChildren(...yes.map((c) => card(c, t0, index, true)));
    missed.replaceChildren(...(state.truth ? [el("h2", {}, lost.length ? `Missed: ${some(many(lost), "flight")}` : "Nothing was missed at this time"), lost.length ? el("p", { class: "muted" }, "These flights met weather below the limit, and the project gave them no backup fuel.") : "", el("ul", { class: "flights" }, lost.map((c) => card(c, t0, index, false)))] : []));
  };
  draw();
  return [
    el("h1", {}, "Should this flight carry fuel for a backup airport?"),
    el("p", { class: "lead" }, "All flights here had a forecast that was good enough. The federal rule asked for no backup airport. This page shows which of them would get the fuel for one anyway, from what was known at the time. You decide how many."),
    el("div", { class: "filters" }, el("label", {}, "Day", when), el("label", {}, "Decision time", slot)),
    el("div", { class: "clock share" }, el("label", { for: "share" }, "Flights that may carry backup fuel"), out, range, trade),
    heading, sum, el("div", { class: "filters" }, show), list, missed,
  ];
}

async function record(index) {
  const r = index.results.test, o = index.results.october, b = r.backups, f = r.real_flights, five = r.found["5%"], rule = r.rule, names = [["This project", "model"], ["Weather Service guidance", "guidance"], ["Forecast only", "forecast"]];
  const airports = Object.entries(r.groups).filter(([k]) => k.startsWith("airport")).map(([k, v]) => [k.slice(8), v]).sort((x, y) => y[1].bad - x[1].bad), hours = Object.entries(r.groups).filter(([k]) => k.startsWith("hours"));
  const row = (n, v) => [n, num(v.cases), num(v.bad), num(v.found["5%"].model), num(v.found["5%"].guidance)], heads = (first) => [first, "Arrival times", "Went bad", "Found by this project", "Found by the guidance"];
  return [
    el("h1", {}, "How good are the answers?"),
    el("p", { class: "lead" }, `The test used ${num(r.cases)} arrival times at 30 airports from ${nice(r.periods.test[0])} to ${nice(r.periods.test[1])}. The model had not seen this period, and the test ran once.`),
    el("ul", { class: "big" },
      el("li", {}, el("strong", {}, `${pct(rule.more_found, 1)} more`), "The project found this many more bad arrival times than the Weather Service guidance, with the same number of flags."),
      el("li", {}, el("strong", {}, pct(b.ours_good)), `When the destination went bad, the first backup airport stayed above the limit this often. The nearest airport did so ${pct(b.nearest_good)} of the time.`),
      el("li", {}, el("strong", {}, pct(1 - five.model / five.flagged)), "This share of the flagged arrival times met good weather. Extra fuel there was for nothing.")),
    el("p", {}, `The Weather Service guidance is free and already good. The project needed at least 5% more bad arrival times than a model that sees only this guidance, and an AUC at least 0.02 higher. Both limits were written down before the test. ${rule.passed ? "The project passed." : "The project did not pass."} The 95% interval of the first number runs from ${pct(rule.more_found_interval[0], 1)} to ${pct(rule.more_found_interval[1], 1)}.`),
    table("The three methods on the test period, with 5 flags for every 100 arrival times", ["Method", "AUC", "Bad arrival times found", "Share of all bad ones"], names.map(([n, k]) => [n, r.auc[k].toFixed(3), num(five[k]), pct(five[k] / r.bad)])),
    el("p", { class: "muted" }, "AUC says how well a method ranks the arrival times. 0.5 is a coin flip and 1 is perfect."),
    el("p", {}, `October 2026 was kept apart as a final month. The project found ${pct(o.rule.more_found, 1)} more there, with an interval from ${pct(o.rule.more_found_interval[0], 1)} to ${pct(o.rule.more_found_interval[1], 1)}.`),
    el("h2", {}, "The backup airport"),
    table("How often the first backup airport stayed above the limit when the destination did not", ["Choice", "Stayed above the limit", "Average distance, nautical miles"], [["This project", pct(b.ours_good, 1), String(Math.round(b.our_miles))], ["The same choice with the guidance", pct(b.guidance_good, 1), String(Math.round(b.guidance_miles))], ["The nearest airport", pct(b.nearest_good, 1), String(Math.round(b.nearest_miles))]]),
    el("p", { class: "muted" }, `This covers ${num(b.bad_arrivals)} bad arrival times. The better weather costs distance, and distance costs fuel. The comparison with the guidance was added after the test.`),
    el("h2", {}, "Real flights and diversions"),
    el("p", {}, `${num(f.flights)} airline flights match these arrival times. Of 1,000 flights that met weather below the limit, ${f.diverted_per_1000_bad.toFixed(0)} diverted. Of 1,000 others, ${f.diverted_per_1000_good.toFixed(1)} did. With backup fuel on 5% of the flights, the project covered ${num(f["5%"].diverted.model)} of the ${num(f.diverted)} diverted flights, and the guidance covered ${num(f["5%"].diverted.guidance)}. This difference is not certain. Its interval runs from ${Math.round(f["5%"].more_diverted_interval[0])} to ${Math.round(f["5%"].more_diverted_interval[1])}.`),
    el("h2", {}, "Results by hours until the arrival"), table("Bad arrival times found with 5 flags for every 100, by hours until the arrival", heads("Arrival in"), hours.map(([k, v]) => row(`${k.slice(6)} hours`, v))),
    el("h2", {}, "Results by airport"), table("Bad arrival times found with 5 flags for every 100, by airport", heads("Airport"), airports.map(([k, v]) => row(`${CITY[k]} (${k})`, v))),
    el("p", { class: "muted" }, "Here each airport gets its own 5 flags for every 100 arrival times."),
  ];
}

async function method(index) {
  const steps = [
    ["Keep the flights that need no backup.", "The rule needs a ceiling of at least 2,000 feet and visibility of at least 3 miles, from one hour before to one hour after the arrival. The project keeps a flight only when every part of the official forecast shows this, temporary conditions included."],
    ["Collect what was known.", "Every three hours, code reads the newest airport reports, the newest official forecast and the Weather Service guidance. It also looks at the six nearest airports. It uses nothing issued later."],
    ["Estimate the chance.", "Tree models give the chance that a report around the arrival falls below 2,000 feet or 3 miles."],
    ["Draw the line.", "You choose how many flights may carry backup fuel. The flights with the highest chances come first."],
    ["Pick the backup.", "The project looks at airports within 350 nautical miles whose own forecast is good enough. The nearest one with a chance of at most 5% comes first. If none is that good, the lowest chance comes first."]];
  return [
    el("h1", {}, "How the answers are made"),
    el("ol", {}, steps.map(([a, b]) => el("li", {}, el("p", {}, el("b", {}, a), ` ${b}`)))),
    el("h2", {}, "How the days were chosen"),
    el("p", {}, "A fixed rule chose two days from each month of the test. One is the day with the most flagged flights. The other is the middle day of the same ranking. The line for each share comes from the whole test period, so a day can have more or fewer flags than the share you choose."),
    el("h2", {}, "What this cannot tell you"),
    el("ul", {}, ["The limit is a limit for planning. Most flights still land when the weather is below it.", "Dispatchers already add backup airports by judgment. That record is not public, so the project cannot say how often it would change a decision.", "It does not look at wind limits, closed runways, storms on the route or crowded airports.", "It does not know the aircraft, its fuel or the weather minimums of the airline.", "It gives no dollar saving, because the public record holds no fuel data."].map((x) => el("li", {}, x))),
  ];
}

async function show() {
  const [, page = "", arg] = location.hash.split("/");
  try {
    const index = await load("index.json"), view = await (page === "record" ? record(index) : page === "method" ? method(index) : replay(index, decodeURIComponent(arg ?? "")));
    main.replaceChildren(...view.filter(Boolean));
    document.title = `${main.querySelector("h1").textContent} | Backup Airport Planner`;
  } catch (error) {
    console.error(error);
    main.replaceChildren(el("h1", {}, "The replay could not be loaded"), el("p", {}, "Check your connection and reload the page."));
  }
  const now = page === "record" || page === "method" ? `#/${page}` : "#/";
  document.querySelectorAll("nav a").forEach((a) => (a.getAttribute("href") === now ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
}
window.addEventListener("hashchange", async (e) => { await show(); if (!location.hash.startsWith("#/day/")) { window.scrollTo(0, 0); main.focus({ preventScroll: true }); } });
show();
