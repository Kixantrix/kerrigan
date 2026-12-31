// Browser-grader smoke check (run inside the pinned image under the grader's limits). Launches the pinned Chromium
// with the grader flags, navigates a routed virtual origin (as graded tasks do), and measures layout.
import { chromium } from "playwright-core";
const t0 = Date.now();
// Same per-arch browser model as harnesses/browser_scenarios.mjs.
const COMMON = ["--no-sandbox", "--no-zygote", "--disable-dev-shm-usage", "--disable-gpu", "--disable-crash-reporter",
  "--disable-breakpad", "--disable-extensions", "--no-first-run"];
const SINGLE = process.arch !== "arm64";
const ARGS = SINGLE ? [...COMMON, "--single-process"]
  : [...COMMON, "--in-process-gpu", "--enable-features=NetworkServiceInProcess2", "--renderer-process-limit=1"];
let browser = null;
const launch = () => chromium.launch({ executablePath: "/opt/chromium/headless-shell", timeout: 60000, args: ARGS });
// Two sequential fresh contexts, as the adapter gives consecutive probes: the second page must survive too.
const pages = [];
for (let round = 0; round < 2; round++) {
  if (SINGLE && browser) await browser.close();
  if (SINGLE || !browser) browser = await launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  await page.route("http://mb.local/**", (route) => route.fulfill({ contentType: "text/html",
    body: "<!doctype html><div id=t style='position:relative;width:44px;height:26px;background:#ff6a3d'>" +
          "<span id=k style='position:absolute;left:3px;top:3px;width:20px;height:20px;transform:translateX(18px)'></span></div>" }));
  await page.goto("http://mb.local/");
  const shot = (await page.screenshot()).length;
  pages.push(await page.evaluate((shot) => { const t = document.getElementById("t").getBoundingClientRect();
    const k = document.getElementById("k").getBoundingClientRect();
    return { inside: k.left >= t.left && k.right <= t.right, right: k.left + k.width / 2 > t.left + t.width / 2,
      fill: getComputedStyle(document.getElementById("t")).backgroundColor, shot: shot > 0 }; }, shot));
  await context.close();
}
await browser.close();
const geo = pages[1];
const ok = pages.length === 2 && pages.every((g) => g.inside && g.right && g.shot && g.fill === "rgb(255, 106, 61)");
console.log(JSON.stringify({ ok, geo, pages: pages.length, model: SINGLE ? "single-process" : "multi-process", ms: Date.now() - t0, arch: process.arch }));
process.exit(ok ? 0 : 1);
