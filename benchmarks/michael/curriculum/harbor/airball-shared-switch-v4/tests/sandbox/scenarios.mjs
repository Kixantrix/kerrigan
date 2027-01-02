// Trusted, answer-free scenarios for the shared admin switch. Components are compiled in-sandbox with the pinned
// Svelte compiler and mounted in the pinned Chromium from a virtual origin; the real api-client's requests are
// answered by fixture routes and recorded. Look is judged from pixels (screenshots decoded on a canvas), so any
// markup that draws a filled track and a knob passes. Expected values live only in the host-side clauses.
import { writeFileSync, mkdirSync, readFileSync } from "node:fs";
import { makeServer, ORIGIN } from "/work/app/resolver.mjs";

const FE = "/work/app/frontend";
const server = makeServer({ aliases: {
  "@airball/ui-kit": `${FE}/packages/ui-kit/src/index.js`,
  "@airball/api-client": `${FE}/packages/api-client/src/index.js` } });
const CSS = [`${FE}/packages/ui-kit/src/tokens.css`, `${FE}/packages/ui-kit/src/kit.css`, `${FE}/apps/admin/src/app.css`];
const BG = "#123456";
const scale = (ctx) => ctx?.scale || 1;
// Wait for a host-side condition (e.g. a recorded request) instead of a fixed sleep, so timing never decides.
async function until(check, ms) {
  const end = Date.now() + ms;
  while (Date.now() < end) { if (await check()) return true; await new Promise((r) => setTimeout(r, 50)); }
  return check();
}
mkdirSync("/work/app/fixtures", { recursive: true });

function api(state) {
  const log = [];
  const settings = () => state.settings;
  const handle = (method, path, body) => {
    if (method !== "GET") log.push({ method, path, body });
    if (path === "/api/session") return { csrf_token: "t" };
    if (path === "/api/settings") { if (method === "PUT") state.settings = body; return settings(); }
    if (path === "/api/setup") return state.setup;
    if (path === "/api/setup/login") { state.setup = { ...state.setup, start_at_login: body.enabled }; return state.setup; }
    if (path === "/api/setup/picture") return {};
    if (path === "/api/setup/viewer") return { running: false, port: 8787, url: null, addresses: [], firewall: null };
    if (path === "/api/viewers") return { pending: [], devices: [], controller: null };
    if (path === "/api/viewers/sessions") return { sessions: [] };
    if (path === "/api/setup/calibration") return { state: "idle", measurements: 0 };
    return null;
  };
  return { log, handle };
}

async function open(ctx, component, props, state = {}) {
  const page = await ctx.page();
  // Every action is bounded (Playwright's 30 s default would outlive a probe on a slow page).
  page.setDefaultTimeout(5000 * scale(ctx));
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e.message).slice(0, 160)));
  const backend = api({ settings: state.settings ?? null, setup: state.setup ?? { start_at_login: false, steps: [] } });
  const main = `/work/app/fixtures/main-${Math.random().toString(36).slice(2)}.js`;
  writeFileSync(main, `import { mount } from 'svelte';\nimport C from '${component}';\n` +
    `mount(C, { target: document.getElementById('app'), props: window.__props || {} });\nwindow.__mbMounted = true;\n`);
  await page.route(`${ORIGIN}/**`, async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    try {
      if (url.pathname === "/") {
        return route.fulfill({ contentType: "text/html", body: `<!doctype html><html><head><meta charset="utf-8">` +
          CSS.map((p) => `<link rel="stylesheet" href="${ORIGIN}/raw${p}">`).join("") +
          `<style>html,body{background:${BG} !important;margin:0}#app{padding:24px}</style></head>` +
          `<body><div id="app"></div><script>window.__props=${JSON.stringify(props)}</script>` +
          `<script type="module" src="${ORIGIN}/fs${main}"></script></body></html>` });
      }
      if (url.pathname.startsWith("/raw/")) return route.fulfill({ contentType: "text/css", body: readFileSync(url.pathname.slice(4), "utf8") });
      if (url.pathname === "/empty.js") return route.fulfill({ contentType: "text/javascript", body: "export {};" });
      if (url.pathname.startsWith("/fs/")) return route.fulfill({ contentType: "text/javascript", body: server.load(url.pathname.slice(3)) });
      if (url.pathname.startsWith("/api/")) {
        const body = request.postData() ? JSON.parse(request.postData()) : undefined;
        const out = backend.handle(request.method(), url.pathname, body);
        return route.fulfill(out === null ? { status: 404, contentType: "application/json", body: '{"error":"not found"}' }
          : { contentType: "application/json", body: JSON.stringify(out) });
      }
      return route.fulfill({ status: 404, body: "" });
    } catch (error) {
      errors.push(String(error.message).slice(0, 160));
      return route.fulfill({ status: 500, body: "" });
    }
  });
  // Ready = the trusted mount script ran, or the page reported an error (e.g. a missing export). Not "load": on some
  // hosts a routed page's load event sometimes never fires. A page that reaches neither is a navigation stall, a
  // grader fault (mb-navigation-stall), never a row result.
  const NAV = 30000 * scale(ctx);
  try {
    await page.goto(`${ORIGIN}/`, { waitUntil: "domcontentloaded", timeout: NAV });
  } catch (error) {
    if (error?.name === "TimeoutError") throw new Error(`mb-navigation-stall: ${String(error.message).slice(0, 120)}`);
    throw error;
  }
  const ready = await until(async () => errors.length > 0
    || (await page.evaluate(() => window.__mbMounted === true).catch(() => false)), NAV);
  if (!ready) throw new Error("mb-navigation-stall: app never mounted or reported an error");
  return { page, errors, backend };
}

// Pixel look of a control: track fill (dominant colour inside its box), knob (pixels far from the fill), whether the
// knob stays inside the box, which half it sits in, and whether an outline rim is visible.
async function look(page, locator, { pad = 8 } = {}) {
  await locator.scrollIntoViewIfNeeded().catch(() => {});
  await page.mouse.move(0, 0);
  const box = await locator.boundingBox();
  if (!box) return null;
  const clip = { x: Math.max(0, box.x - pad), y: Math.max(0, box.y - pad), width: box.width + 2 * pad, height: box.height + 2 * pad };
  const png = (await page.screenshot({ clip, animations: "disabled", caret: "hide" })).toString("base64");
  return page.evaluate(async ({ png, box, clip, bg }) => {
    const img = new Image();
    img.src = `data:image/png;base64,${png}`;
    await img.decode();
    const c = document.createElement("canvas");
    c.width = img.width; c.height = img.height;
    const g = c.getContext("2d"); g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    const sx = img.width / clip.width;
    const px = (x, y) => { const i = (y * c.width + x) * 4; return [d[i], d[i + 1], d[i + 2]]; };
    const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
    const bgc = [parseInt(bg.slice(1, 3), 16), parseInt(bg.slice(3, 5), 16), parseInt(bg.slice(5, 7), 16)];
    const x0 = Math.round((box.x - clip.x) * sx), y0 = Math.round((box.y - clip.y) * sx);
    const x1 = Math.round((box.x + box.width - clip.x) * sx), y1 = Math.round((box.y + box.height - clip.y) * sx);
    const counts = new Map();
    for (let y = y0 + 1; y < y1 - 1; y++) for (let x = x0 + 1; x < x1 - 1; x++) {
      const p = px(x, y); const k = p.map((v) => v >> 3 << 3).join(",");
      counts.set(k, (counts.get(k) || 0) + 1);
    }
    const fill = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0].split(",").map(Number);
    let n = 0, sum = 0, outside = 0, minX = 1e9, maxX = -1;
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
      const p = px(x, y);
      if (dist(p, fill) < 60 || dist(p, bgc) < 30) continue;
      const inBox = x >= x0 - 1 && x <= x1 && y >= y0 - 1 && y <= y1;
      if (!inBox) { outside++; continue; }
      n++; sum += x; minX = Math.min(minX, x); maxX = Math.max(maxX, x);
    }
    let rim = 0, rimTotal = 0;
    for (let x = x0 + 2; x < x1 - 2; x++) for (const y of [y0, y0 + 1, y1 - 2, y1 - 1]) {
      rimTotal++; const p = px(x, y);
      if (dist(p, fill) > 25 && dist(p, bgc) > 25) rim++;
    }
    const lum = (p) => (0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]) / 255;
    return { fill: `rgb(${fill.join(", ")})`, fillLum: Math.round(lum(fill) * 100) / 100,
      knobFrac: Math.round((n / ((x1 - x0) * (y1 - y0))) * 100) / 100,
      knobSide: n ? ((sum / n - x0) / (x1 - x0) > 0.5 ? "right" : "left") : "none",
      knobInside: outside <= 2, rim: rimTotal ? Math.round((rim / rimTotal) * 100) / 100 : 0,
      width: Math.round(box.width), height: Math.round(box.height) };
  }, { png, box, clip, bg: BG });
}

const near = (a, b, tol = 40) => {
  const p = (s) => s.match(/\d+/g).map(Number);
  return Math.hypot(...p(a).map((v, i) => v - p(b)[i])) <= tol;
};
async function brand(page) {
  return page.evaluate(() => { const el = document.createElement("div"); el.style.color = "var(--ab-brand)";
    document.body.append(el); const c = getComputedStyle(el).color; el.remove(); return c; });
}
async function semantics(locator) {
  return locator.evaluate((el) => ({ tag: el.tagName.toLowerCase(), role: el.getAttribute("role"),
    checked: el.getAttribute("aria-checked"), disabled: el.disabled === true || el.getAttribute("aria-disabled") === "true" }));
}

// The shared switch on its own: semantics, forwarded attributes, parent-owned state, disabled, look and focus.
export async function switchAlone(args, ctx) {
  const { page, errors } = await open(ctx, "/work/app/fixtures/SwitchHost.svelte", { mode: args.mode });
  const sw = page.getByTestId("sw");
  try { await sw.waitFor({ timeout: 5000 * scale(ctx) }); } catch { return { mounted: false, errors }; }
  const out = { mounted: true, errors };
  out.named = await page.getByRole("switch", { name: "Auto", exact: true }).count();
  out.nameAttr = await sw.getAttribute("name");
  out.before = await semantics(sw);
  const brandColor = await brand(page);
  out.offLook = await look(page, sw);
  await sw.click();
  out.afterClick = await semantics(sw);
  out.onLook = await look(page, sw);
  await sw.click();
  out.afterSecond = await semantics(sw);
  await page.getByTestId("dis-on").click({ force: true });
  out.calls = await page.evaluate(() => window.__mb.calls);
  out.disabled = await semantics(page.getByTestId("dis-on"));
  const enabledOn = await look(page, page.getByTestId("ref-on"));
  const disabledOn = await look(page, page.getByTestId("dis-on"));
  out.dimmed = !!enabledOn && !!disabledOn && !near(enabledOn.fill, disabledOn.fill, 12);
  out.onIsBrand = !!out.onLook && near(out.onLook.fill, brandColor);
  out.offIsDark = !!out.offLook && out.offLook.fillLum < 0.3;
  out.fillsDiffer = !!out.onLook && !!out.offLook && !near(out.onLook.fill, out.offLook.fill, 40);
  // Keyboard focus shows a ring: compare the off-state switch focused by Tab with the unfocused one.
  const plain = await page.screenshot({ clip: await padded(page.getByTestId("ref-off")) });
  await page.getByTestId("ref-on").focus();
  await page.keyboard.press("Tab");
  const focusedTag = await page.evaluate(() => document.activeElement?.getAttribute("data-testid"));
  const ring = await page.screenshot({ clip: await padded(page.getByTestId("ref-off")) });
  out.focusReached = focusedTag === "ref-off";
  out.focusRing = (await changed(page, plain, ring)) >= 50;
  out.offRim = !!out.offLook && out.offLook.rim >= 0.3;
  return out;
}
async function padded(locator, pad = 8) {
  await locator.scrollIntoViewIfNeeded().catch(() => {});
  const b = await locator.boundingBox();
  return { x: Math.max(0, b.x - pad), y: Math.max(0, b.y - pad), width: b.width + 2 * pad, height: b.height + 2 * pad };
}
async function changed(page, a, b) {
  return page.evaluate(async ({ a, b }) => {
    const load = async (s) => { const i = new Image(); i.src = `data:image/png;base64,${s}`; await i.decode();
      const c = document.createElement("canvas"); c.width = i.width; c.height = i.height; const g = c.getContext("2d");
      g.drawImage(i, 0, 0); return g.getImageData(0, 0, c.width, c.height).data; };
    const [p, q] = [await load(a), await load(b)];
    let n = 0; for (let i = 0; i < Math.min(p.length, q.length); i += 4)
      if (Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]) > 60) n++;
    return n;
  }, { a: a.toString("base64"), b: b.toString("base64") });
}

const STOPS = (available) => ["1", "2", "3", "4", "5"].map((stop, i) => ({ stop, label: ["Fastest", "Faster", "Balanced", "Sharper", "Best"][i],
  available: available.includes(stop), sha256: `m${stop}`, ratio: 0.4 + i * 0.1, capacity_streams: 5 - i, reason: "Calibrate first" }));

// The Picture quality group in a held-out state.
export async function quality(args, ctx) {
  const ref = await reference(ctx);
  const props = { quality: { preference: args.preference, stops: [...STOPS(args.available), { stop: "auto", sha256: args.autoSha }] },
    sel: { explanation: args.explanation, current_rung: args.rung, mode: "auto", ladder: [], models: {} },
    prov: { installed: 1, total: 1, ready: true, models: [], state: "idle" }, installed: 1 };
  const { page, errors } = await open(ctx, "/work/app/fixtures/QualityHost.svelte", props);
  const sw = page.getByTestId("quality-auto");
  try { await sw.waitFor({ timeout: 5000 * scale(ctx) }); } catch { return { mounted: false, errors }; }
  const text = async (id) => ((await page.getByTestId(id).count()) ? (await page.getByTestId(id).innerText()).replace(/\s+/g, " ").trim() : null);
  const out = { mounted: true, errors, autoNamed: await page.getByRole("switch", { name: "Auto", exact: true }).count(),
    auto: await semantics(sw), state: await text("auto-state"), why: await text("auto-why"),
    hint: (await page.getByTestId("vsr-status").innerText()).includes("Calibrate below to choose a step yourself") };
  // Wording only: adjacent elements may join sentences without a whitespace node.
  out.whyCompact = out.why === null ? null : out.why.replace(/\s+/g, "");
  out.stops = [];
  for (const stop of ["1", "2", "3", "4", "5"]) {
    const el = page.getByTestId(`stop-${stop}`);
    const s = await semantics(el);
    out.stops.push({ stop, checked: s.checked, disabled: s.disabled, label: (await el.innerText()).includes(STOPS([])[+stop - 1].label),
      chip: (await el.locator(".chip").allInnerTexts()).map((t) => t.trim()) });
  }
  const seen = await look(page, sw);
  out.sameLook = same(seen, out.auto.checked === "true" ? ref?.on : ref?.off);
  if (!out.auto.disabled) { await sw.click(); }
  if (args.clickStop) await page.getByTestId(`stop-${args.clickStop}`).click({ force: true });
  out.choices = await page.evaluate(() => window.__mb.choices);
  return out;
}

// A standalone switch's look, for comparing the screens' switches with it.
let referenceLook;
async function reference(ctx) {
  referenceLook ??= measureReference(ctx);
  return referenceLook;
}
async function measureReference(ctx) {
  const { page } = await open(ctx, "/work/app/fixtures/SwitchHost.svelte", {});
  try { await page.getByTestId("ref-on").waitFor({ timeout: 5000 * scale(ctx) }); } catch { return null; }
  return { on: await look(page, page.getByTestId("ref-on")), off: await look(page, page.getByTestId("ref-off")) };
}
const same = (a, b) => !!a && !!b && a.width === b.width && a.height === b.height && near(a.fill, b.fill, 20) && a.knobSide === b.knobSide;

// The App menu's "Start with this PC" control.
export async function appMenu(args, ctx) {
  const ref = await reference(ctx);
  const { page, errors, backend } = await open(ctx, `${FE}/apps/admin/src/routes/AppMenu.svelte`, {},
    { setup: { start_at_login: args.startAtLogin, steps: [] } });
  const sw = page.getByRole("switch", { name: "Start with this PC" });
  try { await sw.waitFor({ timeout: 5000 * scale(ctx) }); } catch { return { mounted: false, errors }; }
  await page.waitForFunction(() => !document.querySelector("[aria-label='Start with this PC']")?.disabled, null, { timeout: 5000 * scale(ctx) }).catch(() => {});
  const out = { mounted: true, errors, before: await semantics(sw),
    testid: await page.getByTestId("login-switch").evaluate((el) => el.getAttribute("role")).catch(() => null) };
  const first = await look(page, sw);
  out.sameLook = same(first, args.startAtLogin ? ref?.on : ref?.off);
  await sw.click();
  const saved = () => backend.log.some((r) => r.path === "/api/setup/login");
  await until(saved, 5000 * scale(ctx));
  await until(async () => (await sw.getAttribute("aria-checked")) === "true", 5000 * scale(ctx));
  out.after = await semantics(sw);
  out.requests = backend.log.filter((r) => r.path === "/api/setup/login").map((r) => r.body);
  return out;
}

// The Viewers page's two access controls.
export async function viewers(args, ctx) {
  const ref = await reference(ctx);
  const settings = { viewer: { enabled: args.enabled, port: 8787 }, recording: { viewers_can_schedule: args.canSchedule }, games: [] };
  const { page, errors, backend } = await open(ctx, `${FE}/apps/admin/src/routes/Viewers.svelte`, {}, { settings });
  const allow = page.getByRole("switch", { name: "Allow other devices on this network to watch" });
  const sched = page.getByRole("switch", { name: "Viewers can add to the recording queue" });
  try { await allow.waitFor({ timeout: 5000 * scale(ctx) }); await sched.waitFor({ timeout: 5000 * scale(ctx) }); } catch { return { mounted: false, errors }; }
  // The state word after the label text, read from the nearest ancestor of the switch that contains that text
  // (any element: a <label>, a row, a span pair).
  const word = (name) => page.getByRole("switch", { name }).evaluate((el, name) => {
    for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) {
      const text = e.innerText.replace(/\s+/g, " ").trim();
      if (text.includes(name)) return text.slice(text.indexOf(name) + name.length).replace(/^\s*:\s*/, "").split(/\s+/)[0] ?? null;
    }
    return null;
  }, name).catch(() => null);
  const out = { mounted: true, errors, allow: await semantics(allow), sched: await semantics(sched),
    allowWord: await word("Allow other devices on this network to watch"),
    stateWord: await page.getByTestId("viewer-switch-state").innerText({ timeout: 2000 * scale(ctx) }).then((t) => t.trim()).catch(() => null), schedWord: await word("Viewers can add to the recording queue"),
    names: await page.evaluate(() => [...document.querySelectorAll("[name]")].map((e) => e.getAttribute("name")).filter((n) => /viewer/.test(n)).sort()) };
  out.allowLook = same(await look(page, allow), args.enabled ? ref?.on : ref?.off);
  out.schedLook = same(await look(page, sched), args.canSchedule ? ref?.on : ref?.off);
  const puts = () => backend.log.filter((r) => r.method === "PUT" && r.path === "/api/settings").length;
  await allow.click(); await until(() => puts() >= 1, 5000 * scale(ctx));
  await until(async () => (await allow.getAttribute("aria-checked")) === "true", 5000 * scale(ctx));
  await sched.click(); await until(() => puts() >= 2, 5000 * scale(ctx));
  out.saved = backend.log.filter((r) => r.method === "PUT" && r.path === "/api/settings")
    .map((r) => ({ enabled: r.body?.viewer?.enabled, canSchedule: r.body?.recording?.viewers_can_schedule }));
  return out;
}
