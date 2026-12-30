// Answer-free browser scenario adapter (browser runtime). Trusted, answer-free scenarios.mjs fixtures drive the
// candidate through one shared headless Chromium (pinned image, no network); every emitted value is an untrusted
// observation graded on the host. Same projection as scenarios.mjs; per-probe timeout 30 s (emulated hosts are slow).
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
const probes = JSON.parse(readFileSync("/work/app/probes.json", "utf8"));
// Set by the grader: 8 when the image runs under emulation (qemu-user), else 1.
const SCALE = Math.max(1, Number(process.env.MB_TIMEOUT_SCALE || 1));
const scenarios = await import("/work/app/scenarios.mjs");
const ARGS = ["--no-sandbox", "--no-zygote", "--single-process", "--disable-dev-shm-usage", "--disable-gpu",
  "--disable-crash-reporter", "--disable-breakpad", "--disable-extensions", "--no-first-run"];
// A fresh single-process Chromium for every page: nothing (memory, cache, storage) carries over between pages, and
// the browser's memory never accumulates across a run. The previous browser is closed first.
let browser = null;
async function page() {
  if (browser) await browser.close().catch(() => {});
  browser = await chromium.launch({ executablePath: "/opt/chromium/headless-shell", args: ARGS, timeout: 60000 * SCALE });
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1,
    reducedMotion: "reduce", javaScriptEnabled: true });
  return context.newPage();
}
function project(value, depth = 0) {
  if (depth > 24) return "<depth>";
  if (Array.isArray(value)) return value.slice(0, 256).map((v) => project(v, depth + 1));
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).filter(([, v]) => typeof v !== "function")
      .slice(0, 128).map(([k, v]) => [k, project(v, depth + 1)]));
  }
  if (typeof value === "number" && !Number.isFinite(value)) return String(value);
  if (typeof value === "string") return value.slice(0, 2048);
  return value === undefined ? null : value;
}
for (const [index, probe] of probes.entries()) {
  let value;
  try {
    const run = scenarios[probe.scenario];
    if (typeof run !== "function") throw new Error("unknown scenario");
    value = await Promise.race([run(probe.args ?? null, { page, scale: SCALE }),
      new Promise((_, reject) => setTimeout(() => reject(new Error("scenario timeout")), 30000 * SCALE))]);
  } catch (error) {
    value = { $error: String(error?.name ?? "Error"), message: String(error?.message ?? "").slice(0, 200) };
  }
  process.stdout.write(JSON.stringify({ id: index, value: project(value) }) + "\n");
}
await browser?.close().catch(() => {});
process.exit(0);
