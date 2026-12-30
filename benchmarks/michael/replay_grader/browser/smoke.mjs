// Browser-grader smoke check (run inside the pinned image under the grader's limits). Launches the pinned Chromium
// with the grader flags, navigates a routed virtual origin (as graded tasks do), and measures layout.
import { chromium } from "playwright-core";
const t0 = Date.now();
const browser = await chromium.launch({ executablePath: "/opt/chromium/headless-shell", timeout: 60000,
  args: ["--no-sandbox", "--no-zygote", "--single-process", "--disable-dev-shm-usage", "--disable-gpu",
    "--disable-crash-reporter", "--disable-breakpad", "--disable-extensions", "--no-first-run"] });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
await page.route("http://mb.local/**", (route) => route.fulfill({ contentType: "text/html",
  body: "<!doctype html><div id=t style='position:relative;width:44px;height:26px;background:#ff6a3d'>" +
        "<span id=k style='position:absolute;left:3px;top:3px;width:20px;height:20px;transform:translateX(18px)'></span></div>" }));
await page.goto("http://mb.local/");
const geo = await page.evaluate(() => { const t = document.getElementById("t").getBoundingClientRect();
  const k = document.getElementById("k").getBoundingClientRect();
  return { inside: k.left >= t.left && k.right <= t.right, right: k.left + k.width / 2 > t.left + t.width / 2,
    fill: getComputedStyle(document.getElementById("t")).backgroundColor }; });
await browser.close();
const ok = geo.inside && geo.right && geo.fill === "rgb(255, 106, 61)";
console.log(JSON.stringify({ ok, geo, ms: Date.now() - t0, arch: process.arch }));
process.exit(ok ? 0 : 1);
