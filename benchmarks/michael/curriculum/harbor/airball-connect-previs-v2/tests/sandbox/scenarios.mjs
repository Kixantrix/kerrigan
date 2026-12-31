// Trusted, answer-free scenarios for the connect-flow previs page. The candidate's connect.html is served with the
// read-only tokens/kit/previs.js from a virtual origin and opened in the pinned Chromium at the screenshot sizes.
// Elements are found by their visible text and computed style (never by class names), so any markup that
// reproduces the screens passes. Expected values live only in the host-side clauses.
import { readFileSync, existsSync } from "node:fs";
const DIR = "/work/app/specs/projects/airball-dvr/previs";
const ORIGIN = "http://mb.local";
const TYPES = { html: "text/html", css: "text/css", js: "text/javascript", jpg: "image/jpeg", svg: "image/svg+xml" };

async function open(ctx, { step, width, height, tv }) {
  const page = await ctx.page();
  await page.setViewportSize({ width, height });
  await page.route(`${ORIGIN}/**`, (route) => {
    const path = new URL(route.request().url()).pathname.replace(/^\/previs\//, "");
    const file = `${DIR}/${path}`;
    if (!/^[\w./-]+$/.test(path) || path.includes("..") || !existsSync(file)) return route.fulfill({ status: 404, body: "" });
    return route.fulfill({ contentType: TYPES[path.split(".").pop()] || "application/octet-stream", body: readFileSync(file) });
  });
  await page.goto(`${ORIGIN}/previs/connect.html?step=${step}${tv ? "&tv=1" : ""}`);
  await page.waitForLoadState("load");
  await page.evaluate(() => document.fonts?.ready);
  return page;
}

// Everything observed is computed in the page from visible elements only.
const OBSERVE = () => {
  const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && Number(s.opacity) > 0.05; };
  const box = (el) => { const r = el.getBoundingClientRect(); return { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }; };
  const rgb = (c) => (c.match(/\d+(\.\d+)?/g) || []).slice(0, 4).map(Number);
  const opaque = (c) => { const v = rgb(c); return v.length >= 3 && (v.length < 4 || v[3] > 0.05); };
  const norm = (t) => t.replace(/\s+/g, " ").trim();
  const all = [...document.body.querySelectorAll("*")].filter(visible);
  // The smallest visible element whose own text contains `text`.
  const find = (text) => all.filter((el) => norm(el.textContent).includes(text))
    .sort((a, b) => a.getBoundingClientRect().width * a.getBoundingClientRect().height - b.getBoundingClientRect().width * b.getBoundingClientRect().height)[0] || null;
  // The nearest ancestor with a painted background (the card or chip something sits in).
  const painted = (el, minW = 0) => { for (let e = el; e && e !== document.body; e = e.parentElement) {
    const s = getComputedStyle(e); if (opaque(s.backgroundColor) && e.getBoundingClientRect().width >= minW) return e; } return null; };
  const page = rgb(getComputedStyle(document.body).backgroundColor);
  const out = { vw: innerWidth, vh: innerHeight, text: norm(document.body.innerText),
    headings: [...document.querySelectorAll("h1, h2")].filter(visible).map((h) => norm(h.textContent)) };
  const brand = find("Airball DVR");
  if (brand) {
    const row = brand.parentElement && norm(brand.textContent) === "Airball DVR" && brand.children.length === 0 ? brand.parentElement : brand;
    const logo = [...row.querySelectorAll("*")].concat([row]).filter(visible).find((e) => {
      const r = e.getBoundingClientRect(); return opaque(getComputedStyle(e).backgroundColor) && r.width >= 20 && r.width <= 64 && Math.abs(r.width - r.height) <= 4; });
    out.brand = { box: box(row), logo: logo ? { box: box(logo), fill: getComputedStyle(logo).backgroundColor,
      radius: parseFloat(getComputedStyle(logo).borderTopLeftRadius) } : null };
  }
  const brandProbe = document.createElement("i"); brandProbe.style.color = "var(--ab-brand)"; document.body.append(brandProbe);
  out.brandColor = getComputedStyle(brandProbe).color; brandProbe.remove();
  out.cards = ["Michael's PC", "Garage PC"].map((name) => { const el = find(name); const card = el && painted(el, 200);
    return card ? { box: box(card), fill: getComputedStyle(card).backgroundColor } : null; });
  const digits = ["4", "8", "2", "1"].map((d) => all.find((el) => el.children.length === 0 && norm(el.textContent) === d) || null);
  out.code = digits.map((el) => { if (!el) return null; const b = painted(el) || el;
    return { box: box(b), filled: opaque(getComputedStyle(b).backgroundColor) && b !== document.body }; });
  const h1 = [...document.querySelectorAll("h1")].find(visible);
  out.heading = h1 ? box(h1) : null;
  const round = all.filter((e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width >= 56 && r.width <= 160 && Math.abs(r.width - r.height) <= 4 && opaque(s.backgroundColor)
      && parseFloat(s.borderTopLeftRadius) >= r.width * 0.4; });
  out.badge = round.length ? { box: box(round[0]), fill: getComputedStyle(round[0]).backgroundColor, color: getComputedStyle(round[0]).color } : null;
  const foot = find("Local network only");
  out.foot = foot ? box(foot) : null;
  out.pageFill = `rgb(${page.slice(0, 3).join(", ")})`;
  return out;
};

export async function screen(args, ctx) {
  const page = await open(ctx, args);
  return page.evaluate(OBSERVE);
}

// Neutral measurements derived from the observation (tolerances live host-side).
const rgbOf = (c) => (String(c).match(/\d+(\.\d+)?/g) || []).map(Number);
const dist = (a, b) => { const p = rgbOf(a), q = rgbOf(b); return Math.round(Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2])); };
const center = (b) => b.x + b.w / 2;
function measure(o) {
  const m = { headings: o.headings, headingCount: o.headings.length, text: o.text, pageFill: o.pageFill };
  if (o.brand?.logo) {
    const l = o.brand.logo;
    m.logo = { brandDistance: dist(l.fill, o.brandColor), squareness: Math.abs(l.box.w - l.box.h), size: l.box.w, rounded: l.radius >= 4 };
  }
  const cards = o.cards.filter(Boolean);
  if (cards.length === 2) {
    const [a, b] = cards.map((c) => c.box);
    m.cards = { leftDiff: Math.abs(a.x - b.x), widthDiff: Math.abs(a.w - b.w), width: a.w, minHeight: Math.min(a.h, b.h),
      stackedGap: b.y - (a.y + a.h), centerOffset: Math.round(Math.abs(center(a) - o.vw / 2)),
      raised: dist(cards[0].fill, o.pageFill) };
  }
  const code = o.code;
  if (code.every(Boolean)) {
    const tops = code.map((c) => c.box.y), widths = code.map((c) => c.box.w), xs = code.map((c) => c.box.x);
    m.code = { filled: code.every((c) => c.filled), topSpread: Math.max(...tops) - Math.min(...tops),
      widthSpread: Math.max(...widths) - Math.min(...widths), ascending: xs.every((x, i) => i === 0 || x > xs[i - 1]),
      height: code[0].box.h, width: widths[0],
      centerOffset: Math.round(Math.abs((xs[0] + xs[3] + widths[3]) / 2 - o.vw / 2)) };
  }
  if (o.badge && o.heading) {
    const [r, g, b] = rgbOf(o.badge.color);
    m.badge = { size: o.badge.box.w, aboveHeading: o.badge.box.y + o.badge.box.h <= o.heading.y,
      centerOffset: Math.round(Math.abs(center(o.badge.box) - o.vw / 2)), greenish: g > r && g > b, reddish: r > g && r > b };
  }
  if (o.foot) m.footGap = o.vh - (o.foot.y + o.foot.h);
  return m;
}

export async function measured(args, ctx) {
  return measure(await screen(args, ctx));
}

// The 10-foot profile compared with the same step without it, at the same size.
export async function tv(args, ctx) {
  const normal = measure(await screen({ ...args, tv: false }, ctx));
  const big = measure(await screen({ ...args, tv: true }, ctx));
  return { codeScale: normal.code && big.code ? Math.round((big.code.width / normal.code.width) * 100) / 100 : null,
    sameHeadings: JSON.stringify(normal.headings) === JSON.stringify(big.headings), headingCount: big.headingCount };
}
