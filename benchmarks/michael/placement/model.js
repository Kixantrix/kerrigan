// Pure placement engine: no DOM. Imported by app.js and by tests/fit.test.mjs.

export const GPU_KINDS = new Set(["igpu", "r9700", "mac-gpu"]);
const HOST_RAM_KINDS = new Set(["igpu", "mac-gpu", "cpu", "npu"]);

export function indexData(hardware, models) {
  const hosts = new Map();
  const devices = new Map();
  for (const h of hardware.hosts) {
    hosts.set(h.id, h);
    for (const d of h.devices) devices.set(d.id, { ...d, host: h.id, hostKind: h.kind });
  }
  const items = new Map();
  for (const it of models.items) items.set(it.id, it);
  return { hardware, models, hosts, devices, items, links: hardware.links || [] };
}

export function getVariant(idx, itemId, variantId) {
  const item = idx.items.get(itemId);
  if (!item) return null;
  return item.variants.find((v) => v.id === variantId) || null;
}

export function fitsTarget(idx, variant, deviceId) {
  const d = idx.devices.get(deviceId);
  if (!d || !variant) return false;
  return d.hostKind === variant.target.host_kind && d.kind === variant.target.device_kind;
}

// The variant to use when an item is dropped on a device: keep the preferred one if it fits, else the first that fits.
export function variantForDevice(idx, itemId, deviceId, preferredVariantId) {
  const item = idx.items.get(itemId);
  if (!item) return null;
  const pref = item.variants.find((v) => v.id === preferredVariantId);
  if (pref && fitsTarget(idx, pref, deviceId)) return pref;
  return item.variants.find((v) => fitsTarget(idx, v, deviceId)) || null;
}

export function compatibleDevices(idx, itemId) {
  const item = idx.items.get(itemId);
  if (!item) return [];
  return [...idx.devices.keys()].filter((id) => item.variants.some((v) => fitsTarget(idx, v, id)));
}

// A "pair" span occupies the same device kind on both hosts joined by a link.
export function placementDevices(idx, placement) {
  const v = getVariant(idx, placement.item, placement.variant);
  const d = idx.devices.get(placement.device);
  if (!v || !d) return [placement.device];
  if (v.target.span !== "pair") return [placement.device];
  const link = idx.links.find((l) => l.between.includes(d.host));
  if (!link) return [placement.device];
  return link.between.map((h) => `${h}.${d.kind}`).filter((id) => idx.devices.has(id));
}

export function powerCap(idx, preset, deviceId) {
  const d = idx.devices.get(deviceId);
  const s = preset.settings && preset.settings[deviceId];
  if (s && s.power_cap_w != null) return s.power_cap_w;
  return d && d.power ? d.power.recommended_w : null;
}

function profileFor(idx, preset, deviceId, variant) {
  const profiles = variant.power && variant.power.profiles;
  if (!profiles) return null;
  const cap = powerCap(idx, preset, deviceId);
  return profiles[String(cap)] || null;
}

// Effective numbers for a placed variant (applies the device's power-cap profile when one exists).
export function effectivePerf(idx, preset, placement) {
  const v = getVariant(idx, placement.item, placement.variant);
  if (!v) return null;
  const perf = v.perf || {};
  const prof = profileFor(idx, preset, placement.device, v);
  const decode = prof ? prof.decode : perf.decode_single ?? null;
  const agg = prof && prof.agg != null ? prof.agg : perf.decode_agg ?? null;
  return {
    decode_single: decode,
    decode_agg: agg,
    agg_n: perf.agg_n ?? v.concurrency ?? null,
    prefill: prof ? prof.prefill : perf.prefill ?? null,
    ttft_followup_s: perf.ttft_followup_s ?? null,
    power_w: prof ? prof.w : v.power ? v.power.w ?? null : null,
    j_per_tok: prof ? prof.j_per_tok : null,
    cap_w: prof ? powerCap(idx, preset, placement.device) : null,
  };
}

function memFor(variant, device) {
  const m = variant.memory || {};
  if (m.reserve === "device" && device.mem_gib != null) return { gib: device.mem_gib, basis: "reserve" };
  if (m.gib != null) return { gib: m.gib, basis: "measured" };
  if (m.floor_gib != null) return { gib: m.floor_gib, basis: "floor" };
  return { gib: 0, basis: "unknown" };
}

const fmt = (n, d = 1) => (n == null ? "?" : Number(n).toFixed(d).replace(/\.0+$/, ""));

export function evaluate(idx, preset) {
  const placements = preset.placements || [];
  const warnings = [];
  const warn = (level, code, message, where = {}) => warnings.push({ level, code, message, ...where });

  const dev = new Map();
  for (const [id, d] of idx.devices) {
    dev.set(id, { id, cap: d.mem_gib ?? null, used: 0, measured: 0, floor: 0, unknown: 0, entries: [], llms: 0 });
  }

  const resolved = placements.map((p, i) => {
    const item = idx.items.get(p.item);
    const variant = getVariant(idx, p.item, p.variant);
    const devices = placementDevices(idx, p);
    return { i, p, item, variant, devices };
  });

  for (const r of resolved) {
    if (!r.item || !r.variant || !idx.devices.has(r.p.device)) {
      warn("error", "UNKNOWN_ITEM", `Unknown placement ${r.p.item}/${r.p.variant} on ${r.p.device}.`, { placement: r.i });
      continue;
    }
    if (!fitsTarget(idx, r.variant, r.p.device)) {
      const d = idx.devices.get(r.p.device);
      warn("error", "INCOMPATIBLE", `${r.item.name} (${r.variant.label}) can't run on ${d.host} ${d.label}.`, { placement: r.i, host: d.host, device: d.id });
      continue;
    }
    for (const id of r.devices) {
      const d = idx.devices.get(id);
      const m = memFor(r.variant, d);
      const slot = dev.get(id);
      slot.entries.push({ placement: r.i, item: r.item.id, variant: r.variant.id, gib: m.gib, basis: m.basis });
      slot.used += m.gib;
      if (m.basis === "floor") slot.floor += m.gib;
      else if (m.basis === "unknown") slot.unknown += 1;
      else slot.measured += m.gib;
      if (r.item.kind === "llm") slot.llms += 1;
    }
  }

  const name = (e) => idx.items.get(e.item).short || idx.items.get(e.item).name;

  // Per-device checks.
  for (const [id, s] of dev) {
    const d = idx.devices.get(id);
    if (s.cap != null && s.used > s.cap + 1e-9) {
      const over = s.used - s.cap;
      warn("error", "OVER_CAPACITY", `${d.label} over capacity: ${fmt(s.used)} of ${fmt(s.cap)} GiB (${s.entries.map(name).join(" + ")}).`, { host: d.host, device: id });
      if (d.kind === "r9700") {
        const gbs = d.host_link ? d.host_link.h2d_gbs : null;
        warn("error", "PCIE_STREAM", `${fmt(over)} GiB would stream over the R9700's ${d.host_link ? d.host_link.type : "host link"} (~${fmt(gbs)} GB/s) every token instead of staying parked. Keep R9700 weights resident.`, { host: d.host, device: id });
      }
    }
    if (GPU_KINDS.has(d.kind) && s.llms > 1) {
      warn("error", "MULTI_LLM_GPU", `${s.llms} LLMs on ${d.host} ${d.label}. Rule: one model per GPU.`, { host: d.host, device: id });
    }
    const unmeasured = s.entries.filter((e) => e.basis === "floor" || e.basis === "unknown");
    if (unmeasured.length && GPU_KINDS.has(d.kind)) {
      warn("info", "UNMEASURED", `${d.host} ${d.label}: footprint not recorded for ${unmeasured.map(name).join(", ")}; fit uses a lower bound.`, { host: d.host, device: id });
    }
  }

  // Per-host checks.
  const hosts = {};
  for (const [hid, h] of idx.hosts) {
    const hostDevs = [...dev.values()].filter((s) => idx.devices.get(s.id).host === hid);
    let ram = 0;
    let ramUnknown = 0;
    for (const s of hostDevs) {
      const d = idx.devices.get(s.id);
      if (!HOST_RAM_KINDS.has(d.kind)) continue;
      ram += s.used;
      ramUnknown += s.unknown;
    }
    const total = h.host_ram ? h.host_ram.total_gib : null;
    const watch = h.host_ram ? h.host_ram.pressure_watch_gib : null;
    if (total != null && ram > total + 1e-9) {
      warn("error", "OVER_CAPACITY", `${h.label} host RAM over capacity: ${fmt(ram)} of ${fmt(total)} GiB (iGPU GTT is system RAM).`, { host: hid });
    } else if (watch != null && ram > watch) {
      warn("warn", "HOST_RAM_PRESSURE", `${h.label} host RAM at ${fmt(ram)} GiB, above the ~${watch} GiB line where it has had GPU-queue evictions.`, { host: hid });
    }

    // SSD: count each distinct item/variant once per host if it isn't already on that disk.
    const seen = new Set();
    let need = 0;
    let needUnknown = [];
    for (const r of resolved) {
      if (!r.variant || !r.devices.some((id) => idx.devices.get(id)?.host === hid)) continue;
      const key = `${r.p.item}/${r.p.variant}`;
      if (seen.has(key)) continue;
      seen.add(key);
      const ssd = r.variant.ssd || {};
      if ((ssd.on_disk || []).includes(hid)) continue;
      if (ssd.gb == null) needUnknown.push(r.item.short || r.item.name);
      else need += ssd.gb;
    }
    const free = h.ssd ? h.ssd.free_gb : null;
    const after = free == null ? null : free - need;
    if (after != null && after < 0) {
      warn("error", "OVER_CAPACITY", `${h.label} SSD short by ${fmt(-after, 0)} GB (needs ${fmt(need, 0)} GB more, ${fmt(free, 0)} GB free).`, { host: hid });
    } else if (after != null && h.ssd.min_free_gb != null && after < h.ssd.min_free_gb) {
      warn("warn", "SSD_LOW", `${h.label} SSD would drop to ${fmt(after, 0)} GB free (planner floor ${h.ssd.min_free_gb} GB).`, { host: hid });
    }
    if (needUnknown.length) {
      warn("info", "SSD_UNKNOWN", `${h.label}: download size not recorded for ${needUnknown.join(", ")}.`, { host: hid });
    }

    // CPU cores (only items that declare a core budget).
    let cores = 0;
    for (const s of hostDevs) {
      for (const e of s.entries) {
        const v = getVariant(idx, e.item, e.variant);
        if (v && v.cpu_cores) cores += v.cpu_cores;
      }
    }
    if (h.cpu && cores > h.cpu.cores) {
      warn("error", "OVER_CAPACITY", `${h.label} CPU over budget: ${cores} of ${h.cpu.cores} cores.`, { host: hid });
    }

    // Latency-sensitive services next to a CPU-heavy slice.
    const onHost = (pred) => resolved.filter((r) => r.variant && r.devices.some((id) => idx.devices.get(id)?.host === hid) && pred(r));
    const sensitive = onHost((r) => r.variant.latency_sensitive);
    const heavy = onHost((r) => (r.variant.cpu_cores || 0) >= 8);
    if (sensitive.length && heavy.length) {
      warn("warn", "CPU_CONTENTION", `${h.label}: ${heavy.map((r) => r.item.short).join(", ")} next to ${sensitive.map((r) => r.item.short).join(", ")}; voice degrades under heavy CPU. Run it outside voice hours or on the other box.`, { host: hid });
    }

    // Power: measured watts only; idle R9700s count their measured idle draw.
    let watts = 0;
    let unmeasuredLanes = 0;
    for (const s of hostDevs) {
      const d = idx.devices.get(s.id);
      if (d.kind === "r9700" && s.entries.length === 0 && d.power) {
        watts += d.power.idle_w;
        continue;
      }
      for (const e of s.entries) {
        const r = resolved[e.placement];
        const ep = effectivePerf(idx, preset, { ...r.p, device: s.id });
        if (ep && ep.power_w != null) watts += ep.power_w;
        else unmeasuredLanes += 1;
      }
    }

    hosts[hid] = {
      ram: { used: ram, total, watch, unknown: ramUnknown },
      ssd: { free, need, after, needUnknown, min_free: h.ssd ? h.ssd.min_free_gb : null },
      cpu: { used: cores, cores: h.cpu ? h.cpu.cores : null },
      power: { watts, unmeasured: unmeasuredLanes },
    };
  }

  // Link and per-placement checks.
  const linkUsers = resolved.filter((r) => r.variant && r.devices.length > 1);
  for (const r of linkUsers) {
    const l = r.variant.link || {};
    warn("warn", "LINK_IN_USE", `${r.item.name} spans both boxes over USB4 (~9 Gb/s per cable, TCP).${l.prefill_util_pct != null ? ` Prefill uses ~${l.prefill_util_pct}% of a cable.` : ""} Both iGPUs are taken.`, { placement: r.i });
  }
  if (linkUsers.length > 1) warn("error", "LINK_CONTENTION", "More than one 2-box model shares the USB4 link.");
  for (const r of resolved) {
    if (!r.variant) continue;
    if (r.variant.status === "pending") warn("info", "PENDING", `${r.item.name}: ${r.variant.label} is untested.`, { placement: r.i });
    if (r.variant.status === "rejected") warn("warn", "REJECTED", `${r.item.name} ${r.variant.label} was rejected in testing: ${r.variant.notes}`, { placement: r.i });
  }

  // Summary.
  let aggTps = 0;
  let agents = 0;
  let models = 0;
  for (const r of resolved) {
    if (!r.variant || !r.item || r.item.kind !== "llm") continue;
    if (!fitsTarget(idx, r.variant, r.p.device)) continue;
    models += 1;
    const ep = effectivePerf(idx, preset, r.p);
    const t = ep.decode_agg ?? ep.decode_single;
    if (t != null) aggTps += t;
    agents += r.variant.concurrency || 0;
  }
  let freeGpu = 0;
  for (const [id, s] of dev) {
    const d = idx.devices.get(id);
    if (GPU_KINDS.has(d.kind) && s.cap != null) freeGpu += Math.max(0, s.cap - s.used);
  }
  const totalWatts = Object.values(hosts).reduce((a, h) => a + h.power.watts, 0);
  const unmeasured = Object.values(hosts).reduce((a, h) => a + h.power.unmeasured, 0);
  const counts = { error: 0, warn: 0, info: 0 };
  for (const w of warnings) counts[w.level] += 1;

  return {
    devices: Object.fromEntries(dev),
    hosts,
    link: { users: linkUsers.map((r) => r.i) },
    warnings,
    summary: { watts: totalWatts, unmeasuredLanes: unmeasured, aggTps, agents, models, freeGpuGib: freeGpu, counts },
  };
}
