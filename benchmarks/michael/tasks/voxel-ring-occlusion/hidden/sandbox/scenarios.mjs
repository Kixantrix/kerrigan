// Trusted, answer-free scenarios for moon/ring layering in the wallpaper preview. Each frame is
// rendered headlessly into a recording 2D context; sprites are identified through the renderer's
// sprite cache, so only the draw order of a planet's layers and moons is observed. Expected layers
// live only in the host-side clauses.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import vm from "node:vm";

const APP = "/work/app/prototype/js";
const BASELINE = "/work/baseline/prototype/js";
const SCRIPTS = ["mathx", "themes", "voxel", "scene", "events", "renderer"];
let staged = false;
function stageBaseline() {
  if (staged) return;
  // The base renderer and scene (the agent's starting files) for in-process comparison.
  const files = JSON.parse(readFileSync("/work/app/baseline.json", "utf8"));
  mkdirSync(BASELINE, { recursive: true });
  for (const name of SCRIPTS) {
    const path = `prototype/js/${name}.js`;
    writeFileSync(`${BASELINE}/${name}.js`, files[path] ?? readFileSync(`/work/app/${path}`, "utf8"));
  }
  staged = true;
}

function render(dir, frame) {
  const log = [];
  const noop = () => {};
  const context = () => new Proxy({}, {
    get(target, key) {
      if (key in target) return target[key];
      if (key === "drawImage") return (img) => log.push(img);
      if (key === "createImageData") return (w, h) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h });
      if (key === "getImageData") return (x, y, w, h) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h });
      if (key === "createLinearGradient" || key === "createRadialGradient") return () => ({ addColorStop: noop });
      if (key === "measureText") return () => ({ width: 0 });
      return noop;
    },
    set(target, key, value) { target[key] = value; return true; },
  });
  class OffscreenCanvas {
    constructor(w, h) { this.width = w; this.height = h; this._c = context(); }
    getContext() { return this._c; }
  }
  const box = { OffscreenCanvas, console: { log: noop, warn: noop, error: noop } };
  box.window = box; box.self = box; box.globalThis = box;
  vm.createContext(box);
  for (const name of SCRIPTS) vm.runInContext(readFileSync(`${dir}/${name}.js`, "utf8"), box, { filename: `${name}.js` });
  const V = box.Voxel;
  const renderer = new V.Renderer(new V.Scene(frame.theme));
  renderer.pageCount = 5;
  renderer.draw(context(), 1080, 2340, frame.off, frame.t);
  const keyOf = new Map(Object.entries(renderer.cache).map(([key, canvas]) => [canvas, key]));
  return log.map((img) => keyOf.get(img) ?? "?");
}

// Which of its planet's layers (far ring arc F, body B, near ring arc N) a moon is drawn over.
function layer(keys, planet, moon) {
  const own = keys.filter((k) => k === `ring${planet}F` || k === `ring${planet}N` || k.startsWith(`p${planet}@`)
    || k.startsWith(`m${planet}_${moon}@`));
  const at = own.map((k, i) => (k.startsWith(`m${planet}_${moon}@`) ? i : -1)).filter((i) => i >= 0);
  if (at.length !== 1) return at.length === 0 ? "not drawn" : "drawn twice";
  return own.slice(0, at[0]).length;
}

const frameKey = (f) => `${f.theme}|${f.off}|${f.t}`;

export async function layers(args) {
  const out = {};
  const cache = new Map();
  for (const c of args.cases) {
    const k = frameKey(c);
    if (!cache.has(k)) {
      try { cache.set(k, render(APP, c)); } catch (error) { cache.set(k, { error: String(error?.name ?? "Error") }); }
    }
    const keys = cache.get(k);
    out[`${k}|${c.planet}|${c.moon}`] = Array.isArray(keys) ? layer(keys, c.planet, c.moon) : keys.error;
  }
  return out;
}

// Everything but the order of moons among a planet's layers is drawn exactly as the base draws it.
export async function frameUnchanged(args) {
  stageBaseline();
  const out = {};
  for (const f of args.frames) {
    let mine, base;
    try { mine = render(APP, f); } catch (error) { out[frameKey(f)] = { error: String(error?.name ?? "Error") }; continue; }
    base = render(BASELINE, f);
    const nonMoon = (keys) => keys.filter((k) => !/^m\d+_\d+@/.test(k)).join(" ");
    const moons = (keys) => keys.filter((k) => /^m\d+_\d+@/.test(k)).sort().join(" ");
    out[frameKey(f)] = { sameOtherDraws: nonMoon(mine) === nonMoon(base), sameMoons: moons(mine) === moons(base),
      unknownDraws: mine.filter((k) => k === "?").length };
  }
  return out;
}
