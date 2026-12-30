import {
  indexData, evaluate, effectivePerf, variantForDevice, placementDevices, getVariant, GPU_KINDS,
} from "./model.js";

const STORE_KEY = "mbench.placement.v1";
const PRESET_SCHEMA = "placement-preset/v1";
const CAPS = [210, 240, 270, 300];
const BADGE = {
  OVER_CAPACITY: "over", PCIE_STREAM: "streams", MULTI_LLM_GPU: "2nd LLM", HOST_RAM_PRESSURE: "RAM watch",
  SSD_LOW: "SSD low", LINK_IN_USE: "uses USB4", LINK_CONTENTION: "link busy", CPU_CONTENTION: "CPU contention",
  REJECTED: "rejected", PENDING: "untested", INCOMPATIBLE: "can't run",
};

const S = {
  idx: null, shipped: [], store: null, preset: null, savedJson: "",
  result: null, drag: null, carry: null, inspect: null, filter: "all", showWarnings: false,
};

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clone = (o) => JSON.parse(JSON.stringify(o));
const fmt = (n, d = 1) => (n == null || Number.isNaN(n) ? "—" : Number(n).toFixed(d).replace(/\.0+$/, "").replace(/(\.\d*?)0+$/, "$1"));
const fmtInt = (n) => (n == null ? "—" : Math.round(n).toLocaleString("en-US"));
const announce = (msg) => { const el = $("#live"); el.textContent = ""; requestAnimationFrame(() => { el.textContent = msg; }); };
const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "preset";
const normalize = (p) => JSON.stringify({ name: p.name, purpose: p.purpose || "", description: p.description || "", placements: p.placements, settings: p.settings || {} });

// ---------- boot ----------

async function getJson(path) {
  const res = await fetch(path, { cache: "no-store" });
  if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`);
  return res.json();
}

async function loadShipped() {
  const index = await getJson("presets/index.json");
  return Promise.all(index.presets.map((f) => getJson(`presets/${f}`)));
}

async function boot() {
  try {
    const [hardware, models, shipped] = await Promise.all([getJson("data/hardware.json"), getJson("data/models.json"), loadShipped()]);
    S.idx = indexData(hardware, models);
    S.shipped = shipped;
  } catch (err) {
    $("#boot").innerHTML = `Couldn't load the data files (${esc(err.message)}).<br>Serve this folder over HTTP: <code>python3 -m http.server</code> in <code>benchmarks/michael/placement/</code>.`;
    return;
  }
  $("#boot").remove();
  let store = null;
  try { store = JSON.parse(localStorage.getItem(STORE_KEY) || "null"); } catch { store = null; }
  if (!store || !Array.isArray(store.presets) || !store.presets.length) {
    store = { presets: clone(S.shipped), activeId: S.shipped[0]?.id };
  }
  S.store = store;
  loadPreset(store.presets.find((p) => p.id === store.activeId)?.id || store.presets[0].id);
  bind();
  render();
}

function persist() {
  S.store.activeId = S.preset.id;
  localStorage.setItem(STORE_KEY, JSON.stringify(S.store));
}

function stored(id = S.preset.id) { return S.store.presets.find((p) => p.id === id); }
function isDirty() { return normalize(S.preset) !== S.savedJson; }

function loadPreset(id) {
  const p = stored(id) || S.store.presets[0];
  S.preset = clone(p);
  S.preset.settings ||= {};
  S.savedJson = normalize(S.preset);
  S.store.activeId = p.id;
  localStorage.setItem(STORE_KEY, JSON.stringify(S.store));
}

function uniqueId(base) {
  let id = slug(base);
  let n = 2;
  while (S.store.presets.some((p) => p.id === id)) id = `${slug(base)}-${n++}`;
  return id;
}

// ---------- rendering ----------

function render() {
  S.result = evaluate(S.idx, S.preset);
  renderPresetBar();
  renderSummary();
  renderWarnings();
  renderTray();
  renderRack();
  renderInspector();
  renderCarry();
  if (S.drag || S.carry) applyPreview(S.drag || S.carry);
}

function renderPresetBar() {
  const sel = $("#preset-select");
  sel.innerHTML = S.store.presets.map((p) => `<option value="${esc(p.id)}"${p.id === S.preset.id ? " selected" : ""}>${esc(p.name)}</option>`).join("");
  $("#purpose").textContent = S.preset.purpose || "";
  const dirty = isDirty();
  $("#dirty").hidden = !dirty;
  $("#btn-save").disabled = !dirty;
  $("#preset-desc").textContent = S.preset.description || "";
  document.title = `${S.preset.name}${dirty ? " •" : ""} · Placement`;
}

function renderSummary() {
  const R = S.result;
  const s = R.summary;
  const live = S.preset.placements
    .map((p) => S.idx.items.get(p.item))
    .filter((it) => it && it.kind === "llm")
    .map((it) => it.short);
  const ssd = ["ai-01", "ai-02"].map((h) => (R.hosts[h] ? fmtInt(R.hosts[h].ssd.after) : "—")).join(" / ");
  const c = s.counts;
  const count = (lvl, n, label) => `<span class="count ${lvl}${n ? "" : " zero"}" title="${label}">${n}</span>`;
  $("#summary").innerHTML = `
    <div class="kpi"><div class="label">Power</div>
      <div class="value">${fmtInt(s.watts)}<small>W</small></div>
      <div class="sub" title="Only the R9700 lane and idle cards have measured watts.">measured${s.unmeasuredLanes ? ` · +${s.unmeasuredLanes} lanes unmeasured` : ""}</div></div>
    <div class="kpi"><div class="label">Agent throughput</div>
      <div class="value">${fmtInt(s.aggTps)}<small>tok/s</small></div>
      <div class="sub">aggregate decode · ${s.agents} agent slots</div></div>
    <div class="kpi"><div class="label">Models live</div>
      <div class="value">${s.models}</div>
      <div class="sub" title="${esc(live.join(", "))}">${esc(live.join(" · ") || "none")}</div></div>
    <div class="kpi"><div class="label">Free GPU memory</div>
      <div class="value">${fmtInt(s.freeGpuGib)}<small>GiB</small></div>
      <div class="sub">iGPUs + R9700s + Mac</div></div>
    <div class="kpi"><div class="label">SSD free after</div>
      <div class="value">${ssd}<small>GB</small></div>
      <div class="sub">ai-01 / ai-02</div></div>
    <div class="kpi"><div class="label">Warnings</div>
      <button type="button" class="value" id="btn-warnings" aria-expanded="${S.showWarnings}" aria-controls="warnings">
        ${count("error", c.error, "errors")}${count("warn", c.warn, "warnings")}${count("info", c.info, "notes")}</button>
      <div class="sub">${c.error ? "doesn't fit as placed" : c.warn ? "fits, with caveats" : "fits"}</div></div>`;
}

function warnList(ws) {
  return `<ul class="warn-list">${ws.map((w) => `<li class="${w.level}">${esc(w.message)}</li>`).join("")}</ul>`;
}

function renderWarnings() {
  const el = $("#warnings");
  el.hidden = !S.showWarnings;
  if (!S.showWarnings) return;
  const ws = sortWarnings(S.result.warnings);
  el.innerHTML = ws.length ? warnList(ws) : `<p class="muted">No warnings.</p>`;
}

const LEVEL = { error: 0, warn: 1, info: 2 };
const sortWarnings = (ws) => [...ws].sort((a, b) => LEVEL[a.level] - LEVEL[b.level]);

function memText(v, device) {
  const m = v.memory || {};
  if (m.reserve === "device") return device ? fmt(device.mem_gib) : "whole-card";
  if (m.gib != null) return fmt(m.gib);
  if (m.floor_gib != null) return `≥${fmt(m.floor_gib)}`;
  return "?";
}

function aaText(it, long = false) {
  const a = it.aa_index;
  if (!a || a.value == null) return long ? "unmeasured" : null;
  if (!long) return `AA ${a.value}${a.version_mismatch ? "*" : ""}`;
  return `${a.value} (${a.index} ${a.version}; ${a.src}${a.url ? `, ${a.url}` : ""}; checked ${a.checked})${a.version_mismatch ? ` — ${a.version_mismatch}` : ""}`;
}

function bestBench(v) {
  const b = v.bench || [];
  const full = b.find((x) => x.suite === "full26");
  const t8 = b.find((x) => x.suite === "task8");
  const pick = full || t8;
  if (!pick) return null;
  return `${pick.pass}/${pick.total}${pick.suite === "task8" ? " (8-task)" : ""} · ${fmt(pick.median_s, 0)}s`;
}

function renderTray() {
  const items = S.idx.models.items.filter((it) => S.filter === "all" || it.kind === S.filter);
  const count = (id) => S.preset.placements.filter((p) => p.item === id).length;
  $("#tray").innerHTML = items.map((it) => {
    const n = count(it.id);
    const carrying = S.carry && S.carry.item === it.id && S.carry.from == null;
    const vs = it.variants.map((v) => {
      const stats = [
        v.memory?.reserve === "device" ? "whole card" : `${memText(v)} GiB`,
        v.perf && v.perf.decode_single != null ? `${fmt(v.perf.decode_single, 0)} tok/s` : null,
        bestBench(v),
        v.ssd && v.ssd.gb != null ? `${fmt(v.ssd.gb, 0)} GB disk` : null,
      ].filter(Boolean).join(" · ");
      return `<li><span class="v-label">${esc(v.label)}</span><span class="status ${esc(v.status)}">${esc(v.status)}</span><span class="v-stats">${esc(stats)}</span></li>`;
    }).join("");
    return `<li class="card ${it.kind}${carrying ? " carrying" : ""}" draggable="true" tabindex="0" data-item="${esc(it.id)}"
        aria-label="${esc(it.name)}, ${it.kind === "llm" ? "model" : "service"}${n ? `, placed ${n}` : ""}. Press Enter to place, I for details.">
      <div class="card-head">
        <span class="mono-badge" aria-hidden="true">${esc(initials(it))}</span>
        <div><div class="card-title">${esc(it.name)}</div><div class="card-meta"${it.aa_index?.version_mismatch ? ` title="${esc(it.aa_index.version_mismatch)}"` : ""}>${esc([it.params, it.kind === "llm" ? "LLM" : "service", aaText(it)].filter(Boolean).join(" · "))}</div></div>
        <div class="card-actions">
          ${n ? `<span class="placed-count" title="Placed in this preset">×${n}</span>` : ""}
          <button type="button" class="icon-btn" data-act="inspect" data-item="${esc(it.id)}" aria-label="Details for ${esc(it.name)}" tabindex="-1">i</button>
        </div>
      </div>
      <ul class="variants">${vs}</ul>
    </li>`;
  }).join("");
}

function initials(it) {
  const s = it.short || it.name;
  const parts = s.split(/[\s-]+/).filter(Boolean);
  return (parts.length > 1 ? parts[0][0] + parts[1][0] : s.slice(0, 2)).toUpperCase();
}

function hostOrder() {
  const out = [];
  const hosts = S.idx.hardware.hosts;
  const done = new Set();
  for (const h of hosts) {
    if (done.has(h.id)) continue;
    const link = S.idx.links.find((l) => l.between[0] === h.id);
    out.push({ host: h });
    done.add(h.id);
    if (link) {
      out.push({ link });
      const peer = hosts.find((x) => x.id === link.between[1]);
      out.push({ host: peer });
      done.add(peer.id);
    }
  }
  return out;
}

function renderRack() {
  $("#rack").innerHTML = hostOrder().map((x) => (x.link ? linkHtml(x.link) : hostHtml(x.host))).join("");
}

function linkHtml(l) {
  const active = S.result.link.users.length > 0;
  const users = S.result.link.users.map((i) => S.idx.items.get(S.preset.placements[i].item)?.short).join(", ");
  return `<div class="link${active ? " active" : ""}" data-link="${esc(l.id)}" title="${esc(`${l.label}: ${l.cables} × ~${l.gbps_per_cable} Gb/s (~${l.gbps_total} total), ${l.ping_ms.join("–")} ms. ${l.note}`)}">
    <span class="wire"></span>
    <span class="link-label">USB4 · ${l.cables}×${l.gbps_per_cable} Gb/s${active ? ` · ${esc(users)}` : ""}</span>
    <span class="wire"></span>
  </div>`;
}

function hostWarnings(hid) {
  return sortWarnings(S.result.warnings.filter((w) => {
    if (w.host) return w.host === hid;
    if (w.placement != null) {
      const p = S.preset.placements[w.placement];
      return p && placementDevices(S.idx, p).some((d) => S.idx.devices.get(d)?.host === hid);
    }
    return false;
  }));
}

function meter(label, value, barHtml, cls = "", title = "") {
  return `<div class="meter ${cls}"${title ? ` title="${esc(title)}"` : ""}><div class="m-label"><span>${label}</span><b>${value}</b></div>${barHtml || ""}</div>`;
}

function hostHtml(h) {
  const r = S.result.hosts[h.id];
  const pct = (x, total) => Math.max(0, Math.min(100, (x / total) * 100));
  // Host RAM
  const ram = r.ram;
  const ramCls = ram.total != null && ram.used > ram.total ? "bad" : ram.watch != null && ram.used > ram.watch ? "caution" : "";
  const ramBar = ram.total ? `<div class="bar" title="Includes iGPU GTT, which is system RAM${ram.unknown ? `; ${ram.unknown} item(s) with unmeasured memory not counted` : ""}"><span class="seg-fill" style="left:0;width:${pct(ram.used, ram.total)}%"></span>${ram.watch ? `<span class="tick" style="left:${pct(ram.watch, ram.total)}%" title="~${ram.watch} GiB eviction line"></span>` : ""}</div>` : "";
  const ramLabel = h.kind === "mac" ? "Unified memory" : "Host RAM";
  const ramVal = `${fmt(ram.used)}${ram.unknown ? "+" : ""} / ${fmt(ram.total, 0)} GiB`;
  // SSD
  const ssd = r.ssd;
  let ssdHtml;
  if (ssd.free == null) {
    ssdHtml = meter("SSD", "unmeasured", "", "");
  } else {
    const total = h.ssd.used_pct != null ? ssd.free / (1 - h.ssd.used_pct / 100) : ssd.free;
    const usedNow = total - ssd.free;
    const ssdCls = ssd.after < 0 ? "bad" : ssd.min_free != null && ssd.after < ssd.min_free ? "caution" : "";
    const bar = `<div class="bar"><span class="seg-fill used" style="left:0;width:${pct(usedNow, total)}%"></span><span class="seg-fill need" style="left:${pct(usedNow, total)}%;width:${pct(Math.min(ssd.need, ssd.free), total)}%"></span></div>`;
    const val = ssd.need ? `${fmtInt(ssd.after)} GB free (−${fmtInt(ssd.need)})` : `${fmtInt(ssd.free)} GB free`;
    ssdHtml = meter("SSD", val + (ssd.needUnknown.length ? "+" : ""), bar, ssdCls);
  }
  const cpu = r.cpu;
  const cpuBar = cpu.cores ? `<div class="bar"><span class="seg-fill service" style="left:0;width:${pct(cpu.used, cpu.cores)}%"></span></div>` : "";
  const cpuHtml = meter("CPU budgeted", `${cpu.used} / ${cpu.cores} cores`, cpuBar, cpu.used > cpu.cores ? "bad" : "");
  const pw = r.power;
  const pwVal = pw.watts ? `${fmtInt(pw.watts)} W${pw.unmeasured ? ` + ${pw.unmeasured} ?` : ""}` : pw.unmeasured ? `${pw.unmeasured} unmeasured` : "0 W";
  const pwHtml = meter("Power", pwVal, "", "", "Measured watts only: the R9700 lane and idle R9700s. Other lanes have no recorded draw.");
  const ws = hostWarnings(h.id);
  return `<article class="host ${esc(h.kind)}" data-host="${esc(h.id)}" aria-labelledby="h-${esc(h.id)}">
    <div class="host-head"><h2 id="h-${esc(h.id)}">${esc(h.label)}</h2><span class="host-role">${esc(h.board)}</span></div>
    <div class="host-meters">${meter(ramLabel, ramVal, ramBar, ramCls)}${ssdHtml}${pwHtml}${cpuHtml}</div>
    <div class="devices">${h.devices.map(deviceHtml).join("")}</div>
    ${ws.length ? `<ul class="host-warn" aria-label="${esc(h.label)} warnings">${ws.map((w) => `<li class="${w.level}">${esc(w.message)}</li>`).join("")}</ul>` : `<p class="host-ok">No warnings.</p>`}
  </article>`;
}

function deviceHtml(d) {
  const dv = S.idx.devices.get(d.id);
  const s = S.result.devices[d.id];
  const hasMem = d.mem_gib != null;
  const over = hasMem && s.used > d.mem_gib + 1e-9;
  const flagged = S.result.warnings.some((w) => w.device === d.id && w.level === "error");
  let left = 0;
  const segs = hasMem ? s.entries.map((e) => {
    const it = S.idx.items.get(e.item);
    const w = Math.max(0, Math.min(100 - left, (e.gib / d.mem_gib) * 100));
    const html = `<span class="seg-fill ${it.kind === "service" ? "service" : ""} ${e.basis}" style="left:${left}%;width:${w}%" title="${esc(`${it.short}: ${fmt(e.gib)} GiB (${e.basis})`)}"></span>`;
    left += w;
    return html;
  }).join("") : "";
  const overSeg = over ? `<span class="seg-fill over" style="right:0;width:4%"></span>` : "";
  const cap = hasMem ? `<span class="device-cap"><b>${fmt(s.used)}</b> / ${fmt(d.mem_gib)} GiB ${esc(d.mem_label)}${s.entries.some((e) => e.basis === "floor" || e.basis === "unknown") ? " ≥" : ""}</span>` : `<span class="device-cap">${esc(d.mem_label)}</span>`;
  let capSel = "";
  if (d.power) {
    const cur = S.preset.settings?.[d.id]?.power_cap_w ?? d.power.recommended_w;
    capSel = `<label class="sr-only" for="cap-${esc(d.id)}">${esc(dv.host)} R9700 power cap</label>
      <select class="cap-select" id="cap-${esc(d.id)}" data-cap="${esc(d.id)}" title="R9700 power cap (driver range ${d.power.min_w}–${d.power.max_w} W, recommended ${d.power.recommended_w} W)">
        ${CAPS.map((c) => `<option value="${c}"${c === cur ? " selected" : ""}>${c} W${c === d.power.recommended_w ? " ★" : ""}</option>`).join("")}</select>`;
  }
  const arch = d.host_link ? `${d.arch} · ${d.host_link.type} ${fmt(d.host_link.h2d_gbs)} GB/s` : d.arch;
  const chips = s.entries.map((e) => chipHtml(e, d)).join("");
  return `<section class="device ${esc(d.kind)}${s.entries.length ? "" : " empty"}${over || flagged ? " bad" : ""}" data-device="${esc(d.id)}" aria-label="${esc(`${dv.host} ${d.label}`)}">
    <div class="device-head">
      <span class="device-name">${esc(d.label)}</span><span class="device-arch">${esc(arch)}</span>
      ${capSel}<span class="fit-badge" aria-hidden="true"></span>
      <button type="button" class="btn primary place-here" data-place="${esc(d.id)}">Place here</button>
      ${cap}
    </div>
    ${hasMem ? `<div class="bar tall">${segs}${overSeg}</div>` : ""}
    <div class="chips">${chips}</div>
  </section>`;
}

function chipHtml(e, d) {
  const p = S.preset.placements[e.placement];
  const it = S.idx.items.get(e.item);
  const v = getVariant(S.idx, e.item, e.variant);
  const ep = effectivePerf(S.idx, S.preset, { ...p, device: d.id });
  const span = placementDevices(S.idx, p).length > 1;
  const mem = e.basis === "unknown" ? "? GiB" : `${e.basis === "floor" ? "≥" : ""}${fmt(e.gib)} GiB`;
  const meta = [mem];
  if (it.kind === "llm") {
    const t = ep.decode_agg ?? ep.decode_single;
    if (t != null) meta.push(`${fmtInt(t)} tok/s${ep.decode_agg != null && ep.agg_n > 1 ? ` @${ep.agg_n}` : ""}`);
  }
  if (ep.power_w != null) meta.push(`${fmtInt(ep.power_w)} W`);
  if (span) meta.push("↔ 2-box");
  const options = it.variants.filter((x) => x.target.host_kind === S.idx.devices.get(d.id).hostKind && x.target.device_kind === d.kind);
  const sel = options.length > 1
    ? `<select data-variant="${e.placement}" aria-label="Engine for ${esc(it.short)}">${options.map((x) => `<option value="${esc(x.id)}"${x.id === v.id ? " selected" : ""}>${esc(x.engine.split(" (")[0])}</option>`).join("")}</select>`
    : "";
  const label = `${it.name}, ${v.label}, ${meta.join(", ")}`;
  return `<span class="chip ${it.kind}" draggable="true" data-pi="${e.placement}" tabindex="0" aria-label="${esc(label)}. Enter to move, Delete to remove, I for details." title="${esc(`${it.name} · ${v.label} · ${v.config || ""}`)}">
    <span class="c-name">${esc(it.short)}</span><span class="c-meta">${esc(meta.join(" · "))}</span>${sel}
    <button type="button" class="icon-btn" data-act="inspect" data-item="${esc(it.id)}" data-pi="${e.placement}" aria-label="Details" tabindex="-1">i</button>
    <button type="button" class="icon-btn" data-act="remove" data-pi="${e.placement}" aria-label="Remove ${esc(it.short)}">✕</button>
  </span>`;
}

// ---------- inspector ----------

function renderInspector() {
  const el = $("#inspector");
  if (!S.inspect) { el.hidden = true; return; }
  const it = S.idx.items.get(S.inspect.item);
  if (!it) { S.inspect = null; el.hidden = true; return; }
  el.hidden = false;
  $("#insp-title").textContent = it.name;
  const placed = S.inspect.pi != null ? S.preset.placements[S.inspect.pi] : null;
  const blocks = it.variants.map((v) => {
    const isPlaced = placed && placed.variant === v.id;
    const ep = isPlaced ? effectivePerf(S.idx, S.preset, placed) : null;
    const perf = v.perf || {};
    const rows = [
      ["Engine", v.engine], ["Quant", v.quant], ["Config", v.config],
      ["Memory", `${v.memory?.reserve === "device" ? "whole card" : `${memText(v)} GiB`}${v.memory?.per_device ? " per box" : ""} — ${v.memory?.basis || "unmeasured"}`],
      ["SSD", v.ssd?.gb != null ? `${fmt(v.ssd.gb)} GB${v.ssd.on_disk?.length ? ` (on ${v.ssd.on_disk.join(", ")})` : " (not on disk)"}` : `unmeasured${v.ssd?.on_disk?.length ? ` (on ${v.ssd.on_disk.join(", ")})` : ""}`],
      ["SSD note", v.ssd?.note],
      ["Power", ep && ep.power_w != null ? `${fmtInt(ep.power_w)} W at ${ep.cap_w} W cap · ${fmt(ep.j_per_tok, 2)} J/token` : v.power?.w != null ? `${v.power.w} W` : v.power?.basis || "unmeasured"],
      ["CPU", v.cpu_cores != null ? `${v.cpu_cores} cores` : null],
      ["Decode", perf.decode_single != null ? `${fmt(ep?.decode_single ?? perf.decode_single)} tok/s single${perf.decode_single_prose ? ` (prose ${perf.decode_single_prose})` : ""}` : it.kind === "llm" ? "unmeasured" : null],
      ["Aggregate", perf.decode_agg != null ? `${fmt(ep?.decode_agg ?? perf.decode_agg)} tok/s at N=${perf.agg_n}${perf.agg_note ? ` — ${perf.agg_note}` : ""}` : it.kind === "llm" ? "unmeasured" : null],
      ["Prefill", perf.prefill != null ? `${fmtInt(ep?.prefill ?? perf.prefill)} tok/s` : it.kind === "llm" ? "unmeasured" : null],
      ["Follow-up TTFT", perf.ttft_followup_s != null ? `${perf.ttft_followup_s} s` : null],
      ["AA index", it.kind === "llm" ? aaText(it, true) : null],
      ["USB4", v.link ? v.link.note : null],
      ["Notes", v.notes],
    ].filter(([, val]) => val != null && val !== "");
    const bench = (v.bench || []).length ? `<table class="bench"><thead><tr><th>Suite</th><th>Pass</th><th>Median</th><th>Effort</th><th>N</th><th>Harness</th></tr></thead><tbody>${v.bench.map((b) => `<tr><td>${b.suite === "full26" ? "Full 26" : "8-task"}</td><td class="num">${b.pass}/${b.total}</td><td class="num">${fmt(b.median_s, 0)} s</td><td>${esc(b.effort || "")}</td><td class="num">${b.concurrency ?? ""}</td><td>${esc(b.harness || "")}</td></tr>`).join("")}</tbody></table>` : "";
    const srcs = [v.memory?.src, v.ssd?.src, v.power?.src, perf.src, v.link?.src].filter(Boolean);
    return `<section class="v-block"><h3>${esc(v.label)} <span class="status ${esc(v.status)}">${esc(v.status)}</span>${isPlaced ? ` <span class="tag">placed</span>` : ""}</h3>
      <dl class="kv">${rows.map(([k, val]) => `<dt>${esc(k)}</dt><dd>${esc(val)}</dd>`).join("")}</dl>${bench}
      ${srcs.length ? `<p class="src">Sources: ${[...new Set(srcs)].map(esc).join(" · ")}</p>` : ""}</section>`;
  }).join("");
  $("#insp-body").innerHTML = blocks;
}

// ---------- placement actions ----------

function place(src, deviceId) {
  const d = S.idx.devices.get(deviceId);
  const v = variantForDevice(S.idx, src.item, deviceId, src.variant);
  const it = S.idx.items.get(src.item);
  if (!v) { announce(`${it.name} can't run on ${d.host} ${d.label}.`); return false; }
  const next = { item: src.item, variant: v.id, device: deviceId };
  if (src.from != null) S.preset.placements[src.from] = next;
  else S.preset.placements.push(next);
  S.carry = null;
  S.drag = null;
  document.body.classList.remove("carrying", "dragging");
  render();
  const mine = S.result.warnings.filter((w) => w.level !== "info" && (w.device === deviceId || w.host === d.host || w.placement === S.preset.placements.indexOf(next)));
  announce(`Placed ${it.short} (${v.label}) on ${d.host} ${d.label}. ${mine.length ? `${mine.length} warning${mine.length > 1 ? "s" : ""}: ${mine[0].message}` : "Fits."}`);
  return true;
}

function removePlacement(pi) {
  const p = S.preset.placements[pi];
  if (!p) return;
  S.preset.placements.splice(pi, 1);
  if (S.inspect && S.inspect.pi === pi) S.inspect = null;
  render();
  announce(`Removed ${S.idx.items.get(p.item)?.short || p.item}.`);
}

function startCarry(src) {
  S.carry = src;
  document.body.classList.add("carrying");
  render();
  const it = S.idx.items.get(src.item);
  const first = $(".device.can-drop .place-here");
  announce(`Placing ${it.name}. ${$$(".device.can-drop").length} devices can take it. Tab to a Place here button, or press Escape to cancel.`);
  if (first) first.focus();
}

function endCarry(msg) {
  if (!S.carry) return;
  S.carry = null;
  document.body.classList.remove("carrying");
  clearPreview();
  render();
  if (msg) announce(msg);
}

function renderCarry() {
  const bar = $("#carry-bar");
  if (!S.carry) { bar.hidden = true; return; }
  const it = S.idx.items.get(S.carry.item);
  bar.hidden = false;
  bar.innerHTML = `<span>Placing <b>${esc(it.name)}</b>: choose a highlighted device</span><button type="button" class="btn" data-act="cancel-carry">Cancel <kbd>Esc</kbd></button>`;
}

// The fit preview: show each compatible device's projected fill before the drop.
function applyPreview(src) {
  const base = S.result;
  const baseKeys = new Set(base.warnings.map((w) => w.code + w.message));
  for (const el of $$(".device[data-device]")) {
    const id = el.dataset.device;
    const badge = $(".fit-badge", el);
    const v = variantForDevice(S.idx, src.item, id, src.variant);
    $(".ghost-fill", el)?.remove();
    el.classList.toggle("can-drop", !!v);
    if (!v) continue;
    const cand = clone(S.preset);
    const np = { item: src.item, variant: v.id, device: id };
    if (src.from != null) cand.placements[src.from] = np; else cand.placements.push(np);
    const R2 = evaluate(S.idx, cand);
    const hosts = new Set(placementDevices(S.idx, np).map((x) => S.idx.devices.get(x).host));
    const fresh = R2.warnings.filter((w) => !baseKeys.has(w.code + w.message) && w.level !== "info"
      && (!w.host || hosts.has(w.host)));
    const err = fresh.find((w) => w.level === "error");
    const warn = fresh.find((w) => w.level === "warn");
    const level = err ? "bad" : warn ? "caution" : "";
    const before = base.devices[id].used;
    const after = R2.devices[id].used;
    const delta = after - before;
    const dev = S.idx.devices.get(id);
    const label = err ? BADGE[err.code] || "won't fit" : warn ? BADGE[warn.code] || "caution" : "fits";
    const deltaText = dev.mem_gib != null && Math.abs(delta) > 0.01 ? `${delta > 0 ? "+" : ""}${fmt(delta)} GiB · ` : "";
    badge.textContent = deltaText + label;
    badge.className = `fit-badge ${level}`;
    const bar = $(".bar", el);
    if (bar && dev.mem_gib != null && delta > 0.01) {
      const g = document.createElement("span");
      const l = Math.min(100, (before / dev.mem_gib) * 100);
      g.className = `ghost-fill ${level}`;
      g.style.left = `${l}%`;
      g.style.width = `${Math.max(2, Math.min(100 - l, (delta / dev.mem_gib) * 100))}%`;
      bar.appendChild(g);
    }
    const reason = (err || warn) ? `: ${(err || warn).message}` : "";
    el.title = `${deltaText}${label}${reason}`;
    const btn = $(".place-here", el);
    if (btn) btn.setAttribute("aria-label", `Place ${S.idx.items.get(src.item).short} on ${dev.host} ${dev.label}: ${deltaText}${label}${reason}`);
  }
  const span = S.idx.items.get(src.item)?.variants.some((v) => v.target.span === "pair");
  $$(".link").forEach((l) => l.classList.toggle("preview", !!span));
}

function clearPreview() {
  for (const el of $$(".device")) {
    el.classList.remove("can-drop", "over-target");
    el.removeAttribute("title");
    $(".ghost-fill", el)?.remove();
  }
  $$(".link").forEach((l) => l.classList.remove("preview"));
}

// ---------- preset actions ----------

function openDetails(title, preset) {
  return new Promise((resolve) => {
    const dlg = $("#details-dialog");
    const f = $("form", dlg);
    $("#dlg-title").textContent = title;
    f.name.value = preset.name || "";
    f.purpose.value = preset.purpose || "";
    f.description.value = preset.description || "";
    dlg.returnValue = "";
    dlg.addEventListener("close", function onClose() {
      dlg.removeEventListener("close", onClose);
      if (dlg.returnValue !== "ok") return resolve(null);
      resolve({ name: f.name.value.trim(), purpose: f.purpose.value.trim(), description: f.description.value.trim() });
    });
    dlg.showModal();
  });
}

function savePreset() {
  const i = S.store.presets.findIndex((p) => p.id === S.preset.id);
  const copy = { schema: PRESET_SCHEMA, ...clone(S.preset) };
  if (i >= 0) S.store.presets[i] = copy; else S.store.presets.push(copy);
  S.savedJson = normalize(S.preset);
  persist();
  render();
  announce(`Saved ${S.preset.name}.`);
}

function addPreset(p, msg) {
  const fresh = { schema: PRESET_SCHEMA, ...clone(p), id: uniqueId(p.name) };
  S.store.presets.push(fresh);
  persist();
  loadPreset(fresh.id);
  render();
  announce(msg || `Created ${fresh.name}.`);
}

function confirmDiscard() {
  return !isDirty() || confirm(`Discard unsaved changes to "${S.preset.name}"?`);
}

async function presetAction(act) {
  $("#preset-menu").open = false;
  if (act === "save-as") {
    const d = await openDetails("Save as new preset", { ...S.preset, name: `${S.preset.name} (copy)` });
    if (d && d.name) {
      const keep = clone(S.preset);
      S.preset = clone(stored());
      addPreset({ ...keep, ...d }, `Saved as ${d.name}.`);
    }
  } else if (act === "edit") {
    const d = await openDetails("Rename / describe", S.preset);
    if (d && d.name) {
      Object.assign(S.preset, d);
      const st = stored();
      if (st) Object.assign(st, d);
      S.savedJson = normalize({ ...JSON.parse(S.savedJson), ...d });
      persist();
      render();
      announce(`Renamed to ${d.name}.`);
    }
  } else if (act === "duplicate") {
    addPreset({ ...S.preset, name: `${S.preset.name} copy` }, `Duplicated as ${S.preset.name} copy.`);
  } else if (act === "delete") {
    if (!confirm(`Delete preset "${S.preset.name}"? Export it first if you want a copy.`)) return;
    S.store.presets = S.store.presets.filter((p) => p.id !== S.preset.id);
    if (!S.store.presets.length) S.store.presets.push({ schema: PRESET_SCHEMA, id: "empty", name: "Empty", purpose: "", description: "", placements: [], settings: {} });
    loadPreset(S.store.presets[0].id);
    persist();
    render();
    announce("Preset deleted.");
  } else if (act === "export") {
    const out = { schema: PRESET_SCHEMA, ...clone(S.preset) };
    const blob = new Blob([JSON.stringify(out, null, 2) + "\n"], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${S.preset.id}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    announce(`Exported ${a.download}. Save it in presets/ and list it in presets/index.json to ship it.`);
  } else if (act === "import") {
    $("#import-file").click();
  } else if (act === "revert") {
    loadPreset(S.preset.id);
    render();
    announce("Changes discarded.");
  } else if (act === "clear") {
    S.preset.placements = [];
    render();
    announce("All placements cleared. Save to keep.");
  } else if (act === "restore") {
    if (!confirm("Reload the shipped presets from presets/? Presets with the same id are replaced; your other presets stay.")) return;
    try { S.shipped = await loadShipped(); } catch (err) { announce(`Couldn't reload: ${err.message}`); return; }
    for (const sp of S.shipped) {
      const i = S.store.presets.findIndex((p) => p.id === sp.id);
      if (i >= 0) S.store.presets[i] = clone(sp); else S.store.presets.push(clone(sp));
    }
    persist();
    loadPreset(S.preset.id);
    render();
    announce("Shipped presets reloaded.");
  }
}

async function importFile(file) {
  try {
    const p = JSON.parse(await file.text());
    if (!p || !String(p.schema || "").startsWith("placement-preset") || !Array.isArray(p.placements)) throw new Error("not a placement preset");
    p.name ||= file.name.replace(/\.json$/, "");
    p.settings ||= {};
    addPreset(p, `Imported ${p.name}.`);
    const bad = S.result.warnings.filter((w) => w.code === "UNKNOWN_ITEM" || w.code === "INCOMPATIBLE").length;
    if (bad) announce(`Imported ${p.name} with ${bad} placements this catalogue can't resolve.`);
  } catch (err) {
    alert(`Import failed: ${err.message}`);
  }
}

// ---------- events ----------

function srcFromEl(el) {
  const card = el.closest(".card[data-item]");
  if (card) return { item: card.dataset.item, from: null };
  const chip = el.closest(".chip[data-pi]");
  if (chip) {
    const pi = Number(chip.dataset.pi);
    const p = S.preset.placements[pi];
    return { item: p.item, variant: p.variant, from: pi };
  }
  return null;
}

function bind() {
  $("#preset-select").addEventListener("change", (e) => {
    if (!confirmDiscard()) { e.target.value = S.preset.id; return; }
    loadPreset(e.target.value);
    S.inspect = null;
    render();
    announce(`Loaded ${S.preset.name}.`);
  });
  $("#btn-save").addEventListener("click", savePreset);
  $(".menu-list").addEventListener("click", (e) => { const b = e.target.closest("[data-act]"); if (b) presetAction(b.dataset.act); });
  $("#import-file").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) importFile(f); });
  $("#insp-close").addEventListener("click", () => { S.inspect = null; renderInspector(); });
  document.addEventListener("click", (e) => {
    if (e.target.closest("#btn-warnings")) { S.showWarnings = !S.showWarnings; renderSummary(); renderWarnings(); return; }
    const filter = e.target.closest("[data-filter]");
    if (filter) {
      S.filter = filter.dataset.filter;
      $$("[data-filter]").forEach((b) => b.setAttribute("aria-pressed", String(b === filter)));
      renderTray();
      return;
    }
    const act = e.target.closest("[data-act]");
    if (act && !act.closest(".menu-list")) {
      if (act.dataset.act === "inspect") { S.inspect = { item: act.dataset.item, pi: act.dataset.pi != null ? Number(act.dataset.pi) : null }; renderInspector(); return; }
      if (act.dataset.act === "remove") { removePlacement(Number(act.dataset.pi)); return; }
      if (act.dataset.act === "cancel-carry") { endCarry("Cancelled."); return; }
    }
    const placeBtn = e.target.closest("[data-place]");
    if (placeBtn && S.carry) { place(S.carry, placeBtn.dataset.place); return; }
    if (S.carry) {
      const dev = e.target.closest(".device.can-drop");
      if (dev && !e.target.closest("select")) { place(S.carry, dev.dataset.device); return; }
    }
    const card = e.target.closest(".card[data-item]");
    if (card && !e.target.closest("button")) {
      if (S.carry && S.carry.item === card.dataset.item && S.carry.from == null) endCarry("Cancelled.");
      else startCarry({ item: card.dataset.item, from: null });
    }
    if (!e.target.closest("details.menu")) $("#preset-menu").open = false;
  });
  document.addEventListener("change", (e) => {
    const cap = e.target.closest("[data-cap]");
    if (cap) {
      S.preset.settings[cap.dataset.cap] = { ...(S.preset.settings[cap.dataset.cap] || {}), power_cap_w: Number(cap.value) };
      render();
      announce(`${cap.dataset.cap} power cap set to ${cap.value} W.`);
      return;
    }
    const vs = e.target.closest("[data-variant]");
    if (vs) {
      const pi = Number(vs.dataset.variant);
      S.preset.placements[pi].variant = vs.value;
      render();
      announce(`Switched engine to ${vs.selectedOptions[0].textContent}.`);
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && S.carry) { e.preventDefault(); endCarry("Cancelled."); return; }
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") { e.preventDefault(); if (isDirty()) savePreset(); return; }
    const t = e.target;
    if (t.matches?.(".card[data-item], .chip[data-pi]")) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        const src = srcFromEl(t);
        if (S.carry && S.carry.item === src.item && S.carry.from === src.from) endCarry("Cancelled.");
        else startCarry(src);
      } else if (e.key.toLowerCase() === "i") {
        const src = srcFromEl(t);
        S.inspect = { item: src.item, pi: src.from };
        renderInspector();
        $("#insp-close").focus();
      } else if ((e.key === "Delete" || e.key === "Backspace") && t.matches(".chip")) {
        e.preventDefault();
        removePlacement(Number(t.dataset.pi));
      }
    }
  });

  // HTML5 drag and drop (pointer). The fit preview runs on dragstart without re-rendering the source element.
  document.addEventListener("dragstart", (e) => {
    const src = srcFromEl(e.target);
    if (!src) return;
    S.drag = src;
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", JSON.stringify(src));
    document.body.classList.add("dragging");
    setTimeout(() => S.drag && applyPreview(src), 0);
  });
  document.addEventListener("dragend", () => {
    S.drag = null;
    document.body.classList.remove("dragging");
    clearPreview();
  });
  document.addEventListener("dragover", (e) => {
    if (!S.drag) return;
    const dev = e.target.closest(".device.can-drop");
    const tray = e.target.closest(".tray");
    $$(".device.over-target").forEach((d) => d !== dev && d.classList.remove("over-target"));
    if (dev) { e.preventDefault(); e.dataTransfer.dropEffect = "move"; dev.classList.add("over-target"); }
    else if (tray && S.drag.from != null) { e.preventDefault(); e.dataTransfer.dropEffect = "move"; }
  });
  document.addEventListener("drop", (e) => {
    if (!S.drag) return;
    const dev = e.target.closest(".device.can-drop");
    const tray = e.target.closest(".tray");
    if (dev) { e.preventDefault(); place(S.drag, dev.dataset.device); }
    else if (tray && S.drag.from != null) { e.preventDefault(); const pi = S.drag.from; S.drag = null; document.body.classList.remove("dragging"); removePlacement(pi); }
  });
  window.addEventListener("beforeunload", (e) => { if (isDirty()) { e.preventDefault(); e.returnValue = ""; } });
}

boot();
