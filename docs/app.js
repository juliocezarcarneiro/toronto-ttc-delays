// Toronto subway delay explorer. Reads data.json, built by src/05_site_data.py.

const $ = id => document.getElementById(id);
const fmt = n => Math.round(n).toLocaleString("en-CA");
const hours = min => Math.round(min / 60);
const NS = "http://www.w3.org/2000/svg";

const titleCase = s => s.toLowerCase().replace(/(^|[\s-])([a-z])/g, (m, a, b) => a + b.toUpperCase())
  .replace(/\bMc\b/, "MC").replace(/\bTmu\b/, "TMU");
const shortLine = l => l.replace(/^(Line \d).*$/, "$1");
const hourLabel = h => {
  const f = x => { const hh = x % 24; return (hh % 12 || 12) + (hh < 12 ? " AM" : " PM"); };
  return f(h) + " to " + f(h + 1);
};
const hourShort = h => (h % 12 || 12) + (h < 12 ? "a" : "p");

let D, tab = "line", pick = { line: 0, station: 0, hour: 6 };

function el(name, attrs = {}, text) {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text != null) e.textContent = text;
  return e;
}

// Horizontal bars with labels on the left and values at the end of each bar.
function hbars(box, items, { labelW = 190, row = 34 } = {}) {
  box.innerHTML = "";
  const W = box.clientWidth || 700;
  const narrow = W < 520;
  const lw = narrow ? 0 : labelW;
  const rowH = narrow ? row + 18 : row;
  const H = items.length * rowH;
  const max = Math.max(...items.map(i => i.value));
  const valW = 90;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img" });
  items.forEach((it, i) => {
    const y = i * rowH;
    const by = narrow ? y + 20 : y + 6;
    const bw = Math.max(2, (W - lw - valW) * it.value / max);
    const cls = it.hi ? "hi" : "";
    svg.appendChild(el("text", { x: 0, y: narrow ? y + 14 : y + 21, "font-size": 14, class: cls }, it.label));
    svg.appendChild(el("rect", { x: lw, y: by, width: bw, height: 20, rx: 2, class: "bar " + cls }));
    svg.appendChild(el("text", { x: lw + bw + 8, y: by + 15, "font-size": 14, class: cls }, it.valueLabel));
  });
  box.appendChild(svg);
}

// Vertical columns with sparse axis labels and a value over the highlighted columns.
function columns(box, items, { height = 200, every = 1 } = {}) {
  box.innerHTML = "";
  const W = box.clientWidth || 700;
  const H = height, top = 24, bottom = 24;
  const max = Math.max(...items.map(i => i.value));
  const step = W / items.length;
  const bw = Math.max(2, step * 0.72);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img" });
  items.forEach((it, i) => {
    const h = Math.max(1, (H - top - bottom) * it.value / max);
    const x = i * step + (step - bw) / 2;
    const y = H - bottom - h;
    const cls = it.hi ? "hi" : "";
    const r = el("rect", { x, y, width: bw, height: h, rx: 1.5, class: "bar " + cls });
    if (it.onClick) { r.style.cursor = "pointer"; r.addEventListener("click", it.onClick); }
    r.appendChild(el("title", {}, it.title || ""));
    svg.appendChild(r);
    if (it.tag) svg.appendChild(el("text", { x: x + bw / 2, y: y - 7, "font-size": 13, "text-anchor": "middle", class: "hi" }, it.tag));
    if (i % every === 0 && it.label)
      svg.appendChild(el("text", { x: x + bw / 2, y: H - 6, "font-size": 12, "text-anchor": "middle" }, it.label));
  });
  box.appendChild(svg);
}

function answer(kicker, big, sub, note = "") {
  $("aKicker").textContent = kicker;
  $("aBig").textContent = big;
  $("aSub").textContent = sub;
  $("chartNote").textContent = note;
}

function chips(list, current, onPick) {
  const p = $("picker");
  p.innerHTML = "";
  list.forEach((c, i) => {
    const b = document.createElement("button");
    b.className = "chip";
    b.setAttribute("aria-pressed", i === current);
    b.innerHTML = c.label + (c.extra ? `<span class="ln">${c.extra}</span>` : "");
    b.addEventListener("click", () => onPick(i));
    p.appendChild(b);
  });
}

function showLine() {
  const L = D.lines;
  chips(L.map(l => ({ label: l.line })), pick.line, i => { pick.line = i; render(); });
  const l = L[pick.line];
  const top = D.stations.filter(s => s.line === l.line).map(s => titleCase(s.station));
  answer(l.line, `${fmt(hours(l.delay_minutes))} hours lost`,
    `${l.share_pct}% of all subway delay minutes. ${fmt(l.delays)} delays, ${l.avg_minutes} minutes each on average.`,
    top.length ? `Its stations among the ten worst: ${top.join(", ")}.` : "None of its stations are among the ten worst.");
  hbars($("chart"), L.map((x, i) => ({
    label: x.line, value: x.delay_minutes, valueLabel: `${fmt(hours(x.delay_minutes))} h`, hi: i === pick.line
  })), { labelW: 210 });
}

function showStation() {
  const S = D.stations;
  chips(S.map(s => ({ label: titleCase(s.station), extra: shortLine(s.line) })), pick.station, i => { pick.station = i; render(); });
  const s = S[pick.station];
  const name = titleCase(s.station);
  const avg = (s.delay_minutes / s.delays).toFixed(1);
  const both = S.filter(x => x.station === s.station);
  const note = both.length > 1
    ? `${name} shows twice because each line's platforms are logged separately. Together they lost ${fmt(hours(both.reduce((a, b) => a + b.delay_minutes, 0)))} hours.`
    : "";
  answer(`${name}, ${s.line}`, `${fmt(hours(s.delay_minutes))} hours lost`,
    `Number ${s.rank} of the ten stations that lose the most time. ${fmt(s.delays)} delays, ${avg} minutes each on average.`, note);
  hbars($("chart"), S.map((x, i) => ({
    label: `${titleCase(x.station)}  ${shortLine(x.line)}`, value: x.delay_minutes,
    valueLabel: `${fmt(hours(x.delay_minutes))} h`, hi: i === pick.station
  })), { labelW: 190, row: 30 });
}

function showHour() {
  const Hs = D.hours;
  const p = $("picker");
  p.innerHTML = `<div class="hourpick"><input type="range" min="0" max="23" step="1" value="${pick.hour}" id="hourRange" aria-label="Hour of the weekday"><output id="hourOut"></output></div>`;
  $("hourRange").addEventListener("input", e => { pick.hour = +e.target.value; drawHour(); });
  drawHour();
}

function drawHour() {
  const Hs = D.hours;
  const h = Hs.find(x => x.hour === pick.hour);
  $("hourOut").textContent = hourLabel(pick.hour);
  const ranked = [...Hs].sort((a, b) => b.delay_minutes - a.delay_minutes);
  const rank = ranked.indexOf(h) + 1;
  const thin = h.delays < 50;
  const avg = (h.delay_minutes / h.delays).toFixed(1);
  const rankText = rank === 1 ? "The most of any hour of the weekday." : `Number ${rank} of 24 hours.`;
  answer(`Weekdays, ${hourLabel(pick.hour)}`, `${fmt(hours(h.delay_minutes))} hours lost`,
    `${fmt(h.delays)} delays starting in this hour over ${D.months.length} months, ${avg} minutes each on average. ${rankText}`,
    thin ? `Trains barely run in this hour, so this rests on only ${h.delays} delays.` : "Tap a column to jump to that hour.");
  columns($("chart"), Hs.map(x => ({
    value: x.delay_minutes, hi: x.hour === pick.hour,
    tag: x.hour === pick.hour ? `${fmt(hours(x.delay_minutes))} h` : "",
    label: hourShort(x.hour), title: hourLabel(x.hour),
    onClick: () => { pick.hour = x.hour; $("hourRange").value = x.hour; drawHour(); }
  })), { height: 220, every: (($("chart").clientWidth || 700) < 520) ? 3 : 1 });
}

function render() {
  document.querySelectorAll(".tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.tab === tab));
  ({ line: showLine, station: showStation, hour: showHour })[tab]();
}

function staticCharts() {
  const M = D.months;
  const maxM = M.reduce((a, b) => (b.delay_minutes > a.delay_minutes ? b : a));
  const monthName = m => new Date(m + "-01T12:00:00").toLocaleString("en-CA", { month: "short" });
  columns($("months"), M.map(m => ({
    value: m.delay_minutes, hi: m === maxM,
    tag: m === maxM ? `${monthName(m.month)} ${m.month.slice(0, 4)}, ${fmt(hours(m.delay_minutes))} h` : "",
    label: m.month.endsWith("-01") ? m.month.slice(0, 4) : "",
    title: `${monthName(m.month)} ${m.month.slice(0, 4)}: ${fmt(hours(m.delay_minutes))} hours`
  })), { height: 180 });
  hbars($("causes"), D.causes.map((c, i) => ({
    label: c.cause_group, value: c.share_pct, valueLabel: `${c.share_pct}%`, hi: i === 0
  })), { labelW: 240 });
}

function riders() {
  hbars($("riders"), D.riders.map(s => ({
    label: `${titleCase(s.station)}  ${shortLine(s.line)}`, value: s.customers_held,
    valueLabel: `${fmt(s.customers_held / 1000)}K`, hi: s.rank_by_customers === 1
  })), { labelW: 190, row: 30 });
  const T = D.trend, last = Math.max(...T.map(t => t.year));
  hbars($("trend"), T.map(t => ({
    label: `${shortLine(t.line)}, ${t.year}`, value: t.delay_minutes,
    valueLabel: `${fmt(hours(t.delay_minutes))} h`, hi: t.year === last
  })), { labelW: 120, row: 28 });
}

function dates() {
  const f = d => new Date(String(d).slice(0, 10) + "T12:00:00").toLocaleString("en-CA", { month: "long", year: "numeric" });
  $("period").textContent = `TTC subway, ${f(D.summary.first_day)} to ${f(D.summary.last_day)}`;
  $("lede").textContent = $("lede").textContent.replace("published for these months", `published for these ${D.months.length} months`);
  $("trendMonths").textContent = `January to ${new Date(String(D.summary.last_day).slice(0, 10) + "T12:00:00").toLocaleString("en-CA", { month: "long" })}`;
}

function stats() {
  const s = D.summary;
  $("stats").innerHTML = [
    [fmt(s.delay_hours), "hours lost to delays"],
    [fmt(s.delays), "delays of one minute or more"],
    [s.avg_minutes, "minutes per delay on average"]
  ].map(([v, l]) => `<div class="stat"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
}

document.querySelectorAll(".tabs button").forEach(b =>
  b.addEventListener("click", () => { tab = b.dataset.tab; render(); }));

let rt;
window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { render(); staticCharts(); riders(); }, 150); });

fetch("data.json").then(r => r.json()).then(d => { D = d; dates(); stats(); render(); staticCharts(); riders(); });
