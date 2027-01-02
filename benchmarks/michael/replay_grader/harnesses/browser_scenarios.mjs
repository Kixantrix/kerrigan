// Answer-free browser scenario adapter (browser runtime). Trusted, answer-free scenarios.mjs fixtures drive the
// candidate through one shared headless Chromium (pinned image, no network); every emitted value is an untrusted
// observation graded on the host. Same projection as scenarios.mjs.
// Fault policy (coordinator ruling 2026-12-30): a browser launch failure or a crash/disconnect during a probe is a
// grader fault, never a candidate result. The probe is rerun on a fresh browser up to RETRIES times; if it still
// faults it reports $grader_error and the host refuses to grade the run. Scenario timeouts are NOT retried (a hung
// page can be the candidate's doing): each probe has PROBE_MS, all probes share the host-given run budget, and a
// timeout is reported with its timing. Retried faults and timeouts are logged as mb-browser-* lines on stderr.
import { readFileSync, readdirSync } from "node:fs";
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
const RETRIES = 2;
const PROBE_MS = 60000 * SCALE;
const RUN_END = Date.now() + Math.max(10, Number(process.env.MB_RUN_SECONDS || 300)) * 1000;
// Chromium's own log tail, attached to fault records so a browser failure explains itself.
const log = [];
const logger = { isEnabled: (name) => name === "browser", log: (name, severity, message) => {
  log.push(String(message).slice(0, 300)); if (log.length > 12) log.shift(); } };
class GraderFault extends Error {}
class ProbeTimeout extends Error {}
let browser = null;
let context = null;
let crashed = null;
// Single-process relaunches: a new Chromium launched while the closed one's processes still count against the
// container's 64-pid cgroup can die at launch ("Target page, context or browser has been closed", ai-01). Wait
// (bounded) until the cgroup holds no more tasks outside this Node process than it did at startup (Node's own
// thread count grows, so it is subtracted).
const read = (path) => { try { return readFileSync(path, "utf8"); } catch { return null; } };
const threads = () => Number((read("/proc/self/status") ?? "").match(/^Threads:\s+(\d+)/m)?.[1] ?? NaN);
const others = () => Number(read("/sys/fs/cgroup/pids.current")) - threads();
const BASE_OTHERS = others();
async function drained(ms = 5000 * SCALE) {
  if (!Number.isFinite(BASE_OTHERS)) return;
  const end = Date.now() + ms;
  while (Date.now() < end && others() > BASE_OTHERS) await new Promise((r) => setTimeout(r, 25));
}
// A browser whose page is stuck (e.g. a candidate module looping forever in single-process Chromium) may never
// finish close(): bound it, then kill any Chromium process left in the container.
function killChromium() {
  for (const pid of readdirSync("/proc").filter((d) => /^\d+$/.test(d) && Number(d) !== process.pid)) {
    if ((read(`/proc/${pid}/cmdline`) ?? "").includes("/opt/chromium/")) { try { process.kill(Number(pid), "SIGKILL"); } catch {} }
  }
}
async function closeBrowser(b) {
  const done = await Promise.race([b.close().then(() => true, () => true),
    new Promise((r) => setTimeout(() => r(false), 5000 * SCALE))]);
  if (!done) killChromium();
}
async function reset(drain = true) {
  await Promise.race([context?.close().catch(() => {}), new Promise((r) => setTimeout(r, 2000 * SCALE))]);
  if (browser) await closeBrowser(browser);
  context = null;
  browser = null;
  if (drain) await drained();
}
async function page() {
  try {
    if (context) await Promise.race([context.close().catch(() => {}), new Promise((r) => setTimeout(r, 2000 * SCALE))]);
    if (SINGLE && browser) { await closeBrowser(browser); browser = null; await drained(); }
    if (SINGLE || !browser || !browser.isConnected()) {
      browser = await chromium.launch({ executablePath: "/opt/chromium/headless-shell", args: ARGS, logger,
        timeout: 60000 * SCALE });
    }
    context = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1,
      reducedMotion: "reduce", javaScriptEnabled: true });
    const created = await context.newPage();
    created.on("crash", () => { crashed = "renderer crashed"; });
    // Navigation timeouts (coordinator ruling 2027-01-02): on ai-01 and the Mac a routed page's "load" sometimes never
    // fires. Any page.goto timeout is a grader fault (retried on a fresh browser; persistent -> ungraded), never a row
    // result; the readyState and pending request URLs are recorded to name the stalled resource.
    const inflight = new Set();
    created.on("request", (r) => inflight.add(r));
    created.on("requestfinished", (r) => inflight.delete(r));
    created.on("requestfailed", (r) => inflight.delete(r));
    const goto = created.goto.bind(created);
    created.goto = async (url, options) => {
      try {
        return await goto(url, options);
      } catch (error) {
        if (error?.name !== "TimeoutError") throw error;
        const state = await Promise.race([created.evaluate(() => document.readyState).catch(() => null),
          new Promise((r) => setTimeout(() => r("unresponsive"), 2000 * SCALE))]);
        throw new GraderFault(`navigation stalled (readyState ${state}; pending ${[...inflight].slice(0, 4)
          .map((r) => r.url()).join(" ") || "none"})`);
      }
    };
    return created;
  } catch (error) {
    if (error instanceof GraderFault) throw error;
    throw new GraderFault(`launch: ${String(error?.message ?? error).slice(0, 200)}`);
  }
}
const CLOSED = /Target (page, context or browser )?(has been )?closed|Browser has been closed|browser has disconnected|mb-navigation-stall/i;
function isFault(error) {
  return error instanceof GraderFault || Boolean(crashed) || Boolean(browser && !browser.isConnected())
    || CLOSED.test(String(error?.message ?? ""));
}
function event(kind, detail) {
  process.stderr.write(`mb-browser-${kind} ${JSON.stringify(detail)}\n`);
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
  const faults = [];
  for (let attempt = 0; ; attempt++) {
    crashed = null;
    const started = Date.now();
    const budget = Math.min(PROBE_MS, RUN_END - started);
    let timer;
    try {
      const run = scenarios[probe.scenario];
      if (typeof run !== "function") throw new Error("unknown scenario");
      if (budget <= 0) throw new ProbeTimeout("run budget exhausted");
      value = await Promise.race([run(probe.args ?? null, { page, scale: SCALE }), new Promise((_, reject) => {
        timer = setTimeout(() => reject(new ProbeTimeout("scenario timeout")), budget);
      })]);
    } catch (error) {
      const message = String(error?.message ?? "").slice(0, 200);
      if (error instanceof ProbeTimeout) {
        value = { $error: "TimeoutError", message, elapsed_ms: Date.now() - started, budget_ms: Math.max(0, budget) };
        event("timeout", { id: index, scenario: probe.scenario, elapsed_ms: value.elapsed_ms, budget_ms: value.budget_ms });
        await reset();  // the hung page must not leak into the next probe
      } else if (isFault(error)) {
        faults.push({ attempt, message, ms: Date.now() - started, crashed, log: log.join("\n").slice(-1024) });
        await reset();
        if (attempt < RETRIES) { await new Promise((r) => setTimeout(r, 1000 * (attempt + 1) * SCALE)); continue; }
        value = { $grader_error: "browser launch or crash", attempts: attempt + 1, faults };
      } else {
        value = { $error: String(error?.name ?? "Error"), message };
      }
    } finally {
      clearTimeout(timer);
    }
    break;
  }
  if (faults.length) event("fault", { id: index, scenario: probe.scenario, recovered: !value?.$grader_error, faults });
  crashed = null;
  process.stdout.write(JSON.stringify({ id: index, value: project(value) }) + "\n");
}
await reset(false);  // nothing is launched after the last probe
process.exit(0);
