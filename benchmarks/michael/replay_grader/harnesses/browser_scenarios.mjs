// Answer-free browser scenario adapter (browser runtime). Trusted, answer-free scenarios.mjs fixtures drive the
// candidate through one shared headless Chromium (pinned image, no network); every emitted value is an untrusted
// observation graded on the host. Same projection as scenarios.mjs; per-probe timeout 30 s (emulated hosts are slow).
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
const probes = JSON.parse(readFileSync("/work/app/probes.json", "utf8"));
// Set by the grader: 8 when the image runs under emulation (qemu-user), else 1.
const SCALE = Math.max(1, Number(process.env.MB_TIMEOUT_SCALE || 1));
const scenarios = await import("/work/app/scenarios.mjs");
// Browser model per architecture (each the one calibrated natively on that arch; recorded in browser-image.lock.json):
// - x64: a fresh --single-process Chromium per page, the previous one closed first (ai-02: the multi-process model
//   was CPU-starved at --cpus 1 under rootless podman and timed out).
// - arm64: one multi-process Chromium per run trimmed to fit 64 pids (no zygote, GPU and network service in the
//   browser process, one renderer), a fresh incognito context per page (Mac: --single-process lost every page after
//   the first).
const COMMON = ["--no-sandbox", "--no-zygote", "--disable-dev-shm-usage", "--disable-gpu", "--disable-crash-reporter",
  "--disable-breakpad", "--disable-extensions", "--no-first-run"];
const SINGLE = process.arch !== "arm64";
const ARGS = SINGLE ? [...COMMON, "--single-process"]
  : [...COMMON, "--in-process-gpu", "--enable-features=NetworkServiceInProcess2", "--renderer-process-limit=1"];
// Chromium's own log tail, attached to a probe error so a browser failure explains itself.
const log = [];
const logger = { isEnabled: (name) => name === "browser", log: (name, severity, message) => {
  log.push(String(message).slice(0, 300)); if (log.length > 12) log.shift(); } };
let browser = null;
let context = null;
let crashed = null;
async function page() {
  if (context) await context.close().catch(() => {});
  if (SINGLE && browser) await browser.close().catch(() => {});
  if (SINGLE || !browser || !browser.isConnected()) {
    browser = await chromium.launch({ executablePath: "/opt/chromium/headless-shell", args: ARGS, logger,
      timeout: 60000 * SCALE });
  }
  context = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1,
    reducedMotion: "reduce", javaScriptEnabled: true });
  const created = await context.newPage();
  created.on("crash", () => { crashed = "renderer crashed"; });
  return created;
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
    if (crashed || (browser && !browser.isConnected())) {
      value.browser = { crashed, connected: Boolean(browser?.isConnected()), log: log.join("\n").slice(-2048) };
    }
  }
  crashed = null;
  process.stdout.write(JSON.stringify({ id: index, value: project(value) }) + "\n");
}
await context?.close().catch(() => {});
await browser?.close().catch(() => {});
process.exit(0);
