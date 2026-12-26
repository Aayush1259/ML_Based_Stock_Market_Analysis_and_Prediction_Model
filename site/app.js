"use strict";

const $ = (selector) => document.querySelector(selector);
const view = $("#view");
const STORE = "finflexx-watchlist";
let data;

/** Builds an element. Text is always set as text, so nothing typed by a visitor can become HTML. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  node.append(...children);
  return node;
}

const percent = (n, digits = 2) => {
  const text = Math.abs(n).toFixed(digits);
  return `${Number(text) === 0 ? "" : n > 0 ? "+" : "-"}${text}%`;
};
const day = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
const stockFor = (ticker) => data.stocks.find((s) => s.ticker === ticker);

// ---------- Watchlist: kept in this browser only, so there is no account or password ----------
function watchlist() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORE));
    return Array.isArray(saved) ? saved.filter(stockFor) : [];
  } catch {
    return [];
  }
}
function toggleWatch(ticker) {
  const list = watchlist();
  const next = list.includes(ticker) ? list.filter((t) => t !== ticker) : [...list, ticker];
  try {
    localStorage.setItem(STORE, JSON.stringify(next));
  } catch {
    /* Private windows can block storage. The page still works. */
  }
  showCount();
}
const showCount = () => { $("#count").textContent = watchlist().length || ""; };

function watchButton(ticker) {
  const button = el("button", { class: "btn ghost", type: "button" });
  const paint = () => {
    const on = watchlist().includes(ticker);
    button.setAttribute("aria-pressed", on);
    button.textContent = on ? "♥ In watchlist" : "♡ Add to watchlist";
  };
  button.addEventListener("click", () => { toggleWatch(ticker); paint(); });
  paint();
  return button;
}

// ---------- TradingView embeds: free, public and without an API key ----------
function tradingView(kind, className, title, config) {
  const query = new URLSearchParams({ locale: "en" });
  if (typeof config.symbol === "string") query.set("symbol", config.symbol);
  const options = { colorTheme: "dark", theme: "dark", width: "100%", height: "100%", ...config };
  const src = `https://www.tradingview-widget.com/embed-widget/${kind}/?${query}#${encodeURIComponent(JSON.stringify(options))}`;
  return el("div", { class: `frame ${className}` }, el("iframe", { src, title, loading: "lazy", sandbox: "allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox", referrerpolicy: "strict-origin-when-cross-origin" }));
}
const chart = (s, range = "12M") => tradingView("advanced-chart", "chart", `${s.name} price chart`, { symbol: s.chart, interval: "D", range, style: "3", autosize: true, allow_symbol_change: false });

// ---------- Shared pieces ----------
const heading = (title, lead) => [el("h1", {}, title), el("p", { class: "lead" }, lead)];
const logoGrid = (stocks) => el("div", { class: "logos" }, ...stocks.map((s) =>
  el("a", { class: "logo", href: `#/stock/${s.ticker}` }, el("img", { src: `img/${s.ticker}.png`, alt: "", width: 84, height: 84 }), el("span", {}, s.name, el("br"), el("small", {}, s.ticker)))));

function stockPicker(selected, onchange) {
  const select = el("select", { onchange: () => onchange(select.value) }, ...data.stocks.map((s) => el("option", { value: s.ticker }, `${s.name} (${s.ticker})`)));
  select.value = selected;
  return el("label", {}, "Select stock", select);
}

const card = (label, value, note, tone = "") => el("div", { class: "card" }, el("span", {}, label), el("strong", { class: tone }, value), el("span", {}, note));

/** Bars are what happened. The line is what the model said the day before. */
function backtestChart(f) {
  const W = 900, H = 260, pad = 44;
  const top = Math.max(...f.actual_pct.map(Math.abs), ...f.predicted_pct.map(Math.abs)) * 1.08;
  const x = (i) => pad + ((i + 0.5) * (W - pad)) / f.dates.length;
  const y = (v) => H / 2 - (v / top) * (H / 2 - 12);
  const bar = (W - pad) / f.dates.length - 3;
  const svg = (tag, attrs, text) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    if (text) node.textContent = text;
    return node;
  };
  const root = svg("svg", { viewBox: `0 0 ${W} ${H + 24}`, role: "img", "aria-label": `Forecast and actual daily change for the last ${f.dates.length} trading days` });
  for (const v of [top * 0.8, 0, -top * 0.8]) {
    root.append(svg("line", { x1: pad, x2: W, y1: y(v), y2: y(v), stroke: "#2b3242" }), svg("text", { x: 0, y: y(v) + 4, fill: "#b4bccb", stroke: "none", "font-size": 13 }, percent(v, 1)));
  }
  f.actual_pct.forEach((v, i) => {
    const rect = svg("rect", { x: x(i) - bar / 2, y: Math.min(y(v), y(0)), width: bar, height: Math.max(1, Math.abs(y(v) - y(0))), fill: "#8f9bb0", stroke: "none" });
    rect.append(svg("title", {}, `After ${day(f.dates[i])}: forecast ${percent(f.predicted_pct[i])}, actual ${percent(v)}`));
    root.append(rect);
  });
  root.append(svg("polyline", { points: f.predicted_pct.map((v, i) => `${x(i)},${y(v)}`).join(" "), stroke: "#00c760", "stroke-width": 2.5 }));
  root.append(svg("text", { x: pad, y: H + 18, fill: "#b4bccb", stroke: "none", "font-size": 13 }, day(f.dates[0])), svg("text", { x: W, y: H + 18, fill: "#b4bccb", stroke: "none", "font-size": 13, "text-anchor": "end" }, day(f.dates.at(-1))));
  return el("div", { class: "frame plot" }, el("p", { class: "key" }, el("span", {}, el("i"), "What happened"), el("span", {}, el("i", { class: "line" }), "What the model said the day before")), root);
}

function forecastResult(s) {
  const f = s.forecast;
  const tone = f.forecast_pct >= 0.005 ? "up" : f.forecast_pct <= -0.005 ? "down" : "";
  const age = Math.floor((Date.now() - new Date(`${f.as_of}T12:00:00`)) / 86400000);
  const low = percent(f.forecast_pct - f.usual_miss_pct, 1), high = percent(f.forecast_pct + f.usual_miss_pct, 1);
  const sure = Math.abs(f.forecast_pct) > f.usual_miss_pct;
  return [
    el("h2", {}, `${s.name}: next trading day after ${day(f.as_of)}`),
    ...(age > 5 ? [el("p", { class: "note" }, `This forecast is ${age} days old. It shows how the method works, not what to expect tomorrow.`)] : []),
    el("div", { class: "cards" },
      card("Forecast change", percent(f.forecast_pct), "from the closing price that day", tone),
      card("Usual range", `${low} to ${high}`, `held on ${Math.round(f.range_held_pct)}% of the last ${f.days_checked} trading days`),
      card("Direction right", `${Math.round(f.direction_right_pct)}%`, `of the last ${f.days_checked} trading days`)),
    el("p", { class: "note" }, sure
      ? "This forecast is larger than the model's usual miss, but it can still be wrong. Do not trade on it."
      : "The usual miss is much bigger than the forecast, so treat this as “we don't know”. A coin toss gets the direction right about 50% of the time."),
    el("h2", {}, "How it did recently"),
    backtestChart(f),
  ];
}

const formula = (title, maths, meaning) => el("div", { class: "formula" }, el("h3", {}, title), el("code", {}, maths), el("p", {}, meaning));

/** The same steps as src/leakagelab, written as formulas. */
const maths = () => [
  el("h2", {}, "The maths, step by step"),
  el("p", { class: "lead" }, "Cₜ is the closing price on day t, and Oₜ, Hₜ and Lₜ are that day's open, high and low. A hat (Ĉ, r̂) means a prediction."),
  el("div", { class: "formulas" },
    formula("1. The 2024 model", "Ĉₜ = b₀ + b₁·Oₜ + b₂·Hₜ + b₃·Lₜ", "Linear regression, tested on a random 20% of days. The leak: Hₜ and Lₜ are only known once day t is over, and the close is always between them (Lₜ ≤ Cₜ ≤ Hₜ)."),
    formula("2. Its score", "R² = 1 − Σ(Cₜ − Ĉₜ)² ÷ Σ(Cₜ − C̄)²", "Compares the model's error with always guessing the average price C̄. Prices drift far from their average over ten years, so the bottom number is huge and almost any guess near the price scores close to 1."),
    formula("3. The check that exposed it", "Ĉₜ = Cₜ₋₁", "“Same as yesterday” predicts nothing, yet it also scores above 0.99. So a high R² on prices does not show skill."),
    formula("4. Predict the change instead", "rₜ = ln(Cₜ ÷ Cₜ₋₁),   target = rₜ₊₁", "The daily log return. It removes the price level, so the easy score disappears. Percent change = (eʳ − 1) × 100."),
    formula("5. Inputs known at today's close", "rₜ, rₜ₋₁, rₜ₋₂, rₜ₋₄, rₜ₋₉,   σ₂₀ = sd(last 20 r),   m₂₀ = Σ(last 20 r)", "Five past returns, how much the price has moved around, and its recent direction. Each is rescaled: z = (x − mean) ÷ sd, using training days only."),
    formula("6. The honest linear model", "minimise Σ(rₜ₊₁ − b₀ − z·b)² + α·Σb²,   α = 1", "Ridge regression. The second part keeps the weights small, so the model does not chase noise."),
    formula("7. Walk-forward test", "train on days 1…n → test on n+1…n+21 → n = n + 21", "Starts with 750 days, about three years. Every tested day comes after every day the model learned from."),
    formula("8. The final result", "RMSE = √(mean of (r − r̂)²),   shown = RMSE model ÷ RMSE “no change” − 1", "“No change” predicts r̂ = 0. Above 0% is worse than predicting nothing, and below 0% is better."),
    formula("9. The range on the Predict page", "usual miss = 80th percentile of |r − r̂| ÷ v^0.75 over the last 250 days, × today's v^0.75", "v is the recent size of daily moves. The range gets wider when the market is rough, and aims to hold on 8 days out of 10.")),
];

// ---------- Pages ----------
const pages = {
  home() {
    const box = el("div", {}, chart(data.stocks[0]));
    return ["Home", [
      ...heading("Understand a stock before you trust a prediction", "Live charts and news for ten US and Indian stocks, and a next-day forecast that shows how often it is wrong."),
      el("div", { class: "row" }, stockPicker(data.stocks[0].ticker, (t) => box.replaceChildren(chart(stockFor(t)))), el("a", { class: "btn", href: "#/predict" }, "Try a prediction")),
      box,
      el("h2", {}, "Stocks we offer"),
      logoGrid(data.stocks),
    ]];
  },
  explore() {
    let ticker = data.stocks[0].ticker, range = "12M";
    const box = el("div");
    const draw = () => box.replaceChildren(chart(stockFor(ticker), range), el("p", {}, el("a", { class: "btn ghost", href: `#/stock/${ticker}` }, `Open ${stockFor(ticker).name}`)));
    const frames = { "5D": "5 days", "1M": "1 month", "3M": "3 months", "6M": "6 months", "12M": "1 year", "60M": "5 years", ALL: "All" };
    const time = el("select", { onchange: () => { range = time.value; draw(); } }, ...Object.entries(frames).map(([k, v]) => el("option", { value: k }, v)));
    time.value = range;
    draw();
    return ["Explore Stocks", [
      ...heading("Explore Stocks", "Choose a stock and a time frame. Indian stocks use their Bombay Stock Exchange (BSE) price."),
      el("div", { class: "row" }, stockPicker(ticker, (t) => { ticker = t; draw(); }), el("label", {}, "Select time frame", time)),
      box,
    ]];
  },
  stock(ticker) {
    const s = stockFor(ticker);
    if (!s) return pages.missing();
    return [s.name, [
      el("h1", {}, `${s.name} (${s.ticker})`),
      el("div", { class: "row" }, el("a", { class: "btn", href: `#/predict/${s.ticker}` }, "Predict next day"), watchButton(s.ticker)),
      tradingView("symbol-info", "quote", `${s.name} latest price`, { symbol: s.chart }),
      chart(s),
      el("h2", {}, `${s.name} news`),
      tradingView("timeline", "news", `${s.name} news`, { feedMode: "symbol", symbol: s.chart, displayMode: "regular" }),
    ]];
  },
  news(ticker = "") {
    const box = el("div");
    const draw = (t) => box.replaceChildren(t
      ? tradingView("timeline", "news", `${stockFor(t).name} news`, { feedMode: "symbol", symbol: stockFor(t).chart, displayMode: "regular" })
      : tradingView("timeline", "news", "Market news", { feedMode: "market", market: "stock", displayMode: "regular" }));
    const picker = stockPicker("", draw);
    picker.lastChild.prepend(el("option", { value: "" }, "All stocks"));
    picker.lastChild.value = stockFor(ticker) ? ticker : "";
    draw(picker.lastChild.value);
    return ["News", [...heading("Stock Market News", "Headlines from TradingView. Links open in a new tab."), el("div", { class: "row" }, picker), box]];
  },
  predict(ticker) {
    let chosen = stockFor(ticker) ? ticker : data.stocks[0].ticker;
    const result = el("div", { "aria-live": "polite" });
    const run = () => result.replaceChildren(...forecastResult(stockFor(chosen)));
    if (stockFor(ticker)) run();
    return ["Predict", [
      ...heading("Next-day price prediction", "The model uses only past prices. It always shows how wrong it usually is, because daily prices are very hard to predict."),
      el("div", { class: "row" }, stockPicker(chosen, (t) => { chosen = t; result.replaceChildren(); }), el("button", { class: "btn", type: "button", onclick: run }, "Predict")),
      result,
    ]];
  },
  watchlist() {
    const mine = watchlist().map(stockFor);
    return ["Watchlist", [
      ...heading("Your watchlist", "Saved in this browser only. No account needed."),
      ...(mine.length ? [logoGrid(mine)] : [el("p", {}, "Nothing here yet. Open a stock and choose “Add to watchlist”."), el("a", { class: "btn", href: "#/explore" }, "Explore stocks")]),
    ]];
  },
  lab() {
    const box = el("div", { class: "cards" });
    const draw = (t) => {
      const r = stockFor(t).results;
      box.replaceChildren(
        card("2024 model score", r.leaky_r2.toFixed(4), "R², where 1.0 is perfect"),
        card("Just saying “same as yesterday”", r.naive_r2.toFixed(4), "R², with no model at all"),
        card("Honest model's error", percent(r.linear, 1), "against “no change” (lower is better)"));
    };
    draw(data.stocks[0].ticker);
    const cell = (n) => el("td", {}, Math.abs(n) < 0.05 ? "same" : percent(n, 1));
    return ["Leakage Lab", [
      ...heading("Leakage Lab: why 99.9% was wrong", "The first FinFlexx, in 2024, scored almost perfectly. It was not predicting anything."),
      el("div", { class: "row" }, stockPicker(data.stocks[0].ticker, draw)),
      box,
      el("h2", {}, "What went wrong"),
      el("ul", {},
        el("li", {}, "It worked out a day's closing price from that same day's high and low. Those are only known after the day is over."),
        el("li", {}, "It mixed up the dates, so it learned from days that came after the ones it was tested on."),
        el("li", {}, "Prices barely move from one day to the next, so even “same as yesterday” scores above 0.99.")),
      el("h2", {}, "The fair test"),
      el("p", { class: "lead" }, `Each model learns from the past, is tested on the next month, then learns again (${data.window}). The table shows its error compared with saying “no change”. None is meaningfully better.`),
      el("div", { class: "frame scroll" }, el("table", {},
        el("thead", {}, el("tr", {}, ...["Stock", "2024 score (R²)", "Average return", "Linear model", "Gradient boosting"].map((h) => el("th", { scope: "col" }, h)))),
        el("tbody", {}, ...data.stocks.map((s) => el("tr", {}, el("th", { scope: "row" }, s.name), el("td", {}, s.results.leaky_r2.toFixed(4)), cell(s.results.mean), cell(s.results.linear), cell(s.results.boosting)))))),
      ...maths(),
    ]];
  },
  missing: () => ["Not found", [...heading("Page not found", "That stock or page is not on FinFlexx."), el("a", { class: "btn", href: "#/" }, "Go home")]],
};

function route() {
  const [name = "", arg] = location.hash.replace(/^#\/?/, "").split("/");
  const key = name || "home";
  const page = Object.hasOwn(pages, key) ? pages[key] : pages.missing;
  const [title, content] = page(arg);
  document.title = key === "home" ? "FinFlexx" : `${title} | FinFlexx`;
  view.replaceChildren(...content);
  for (const a of document.querySelectorAll("[data-nav]")) {
    if (a.dataset.nav === (key === "stock" ? "explore" : key)) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  openMenu(false);
  scrollTo(0, 0);
}

function openMenu(open) {
  $("#sidebar").classList.toggle("open", open);
  $("#menu").setAttribute("aria-expanded", open);
}

function setUpSearch() {
  const q = $("#q"), hits = $("#hits");
  const find = () => {
    const text = q.value.trim().toLowerCase();
    return text ? data.stocks.filter((s) => `${s.name} ${s.ticker}`.toLowerCase().includes(text)) : [];
  };
  const close = () => { hits.hidden = true; };
  q.addEventListener("input", () => {
    const found = find();
    hits.replaceChildren(...(found.length
      ? found.map((s) => el("li", {}, el("a", { href: `#/stock/${s.ticker}`, onclick: () => { q.value = ""; close(); } }, `${s.name} (${s.ticker})`)))
      : [el("li", {}, el("span", {}, "No match. FinFlexx covers ten stocks."))]));
    hits.hidden = !q.value.trim();
  });
  $("#search").addEventListener("submit", (event) => {
    event.preventDefault();
    const [first] = find();
    if (first) { location.hash = `#/stock/${first.ticker}`; q.value = ""; close(); }
  });
  document.addEventListener("click", (event) => { if (!event.target.closest("#search")) close(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") { close(); openMenu(false); } });
}

async function start() {
  try {
    const response = await fetch("data.json");
    if (!response.ok) throw new Error(response.status);
    data = await response.json();
  } catch {
    view.replaceChildren(...heading("FinFlexx could not load", "Please check your connection and refresh the page."));
    return;
  }
  const tape = tradingView("ticker-tape", "", "Live prices", { symbols: data.stocks.map((s) => ({ proName: s.chart })), showSymbolLogo: true, displayMode: "adaptive" });
  $("#tape").replaceChildren(tape.firstChild);
  $("#menu").addEventListener("click", (event) => { event.stopPropagation(); openMenu(!$("#sidebar").classList.contains("open")); });
  $(".page").addEventListener("click", () => openMenu(false));
  $(".skip").addEventListener("click", (event) => { event.preventDefault(); view.focus(); });
  setUpSearch();
  showCount();
  addEventListener("hashchange", route);
  route();
}

start();
