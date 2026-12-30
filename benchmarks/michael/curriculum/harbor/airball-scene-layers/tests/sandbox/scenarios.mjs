// Trusted, answer-free scenarios for the scene-layer planner. Each calls the candidate module with held-out inputs
// and returns its answers; expected values live only in the host-side clauses.
const load = () => import("/work/app/frontend/apps/viewer/src/lib/layers.js");
const plain = (v) => JSON.parse(JSON.stringify(v ?? null));

export async function exports() {
  const m = await load();
  return { maxLayers: m.MAX_LAYERS, full: plain(m.FULL), fullFrozen: Object.isFrozen(m.FULL), none: plain(m.NO_LAYERS),
    noneFrozen: Object.isFrozen(m.NO_LAYERS), fns: ["decodeBudget", "layerStreamUrl", "planLayers"].map((k) => typeof m[k]) };
}

export async function budgets(args) {
  const m = await load();
  const out = args.cases.map((c) => m.decodeBudget(c));
  const saved = Object.getOwnPropertyDescriptor(globalThis, "navigator");
  const withCores = (cores) => {
    Object.defineProperty(globalThis, "navigator", { value: cores === null ? undefined : { hardwareConcurrency: cores }, configurable: true, writable: true });
    try { return [m.decodeBudget(), m.decodeBudget({})]; } finally {
      if (saved) Object.defineProperty(globalThis, "navigator", saved); else delete globalThis.navigator;
    }
  };
  return { explicit: out, defaults: args.defaults.map(withCores) };
}

export async function streams(args) {
  const m = await load();
  return args.cases.map(([layer, channel]) => m.layerStreamUrl(layer, channel));
}

export async function plans(args) {
  const m = await load();
  return args.cases.map(([payload, opts]) => plain(m.planLayers(payload, opts)));
}
