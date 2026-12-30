// Run: node --test benchmarks/michael/placement/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { indexData, evaluate, placementDevices, variantForDevice, compatibleDevices, effectivePerf } from "../model.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const load = (p) => JSON.parse(readFileSync(join(root, p), "utf8"));
const idx = indexData(load("data/hardware.json"), load("data/models.json"));
const preset = (placements, settings = {}) => ({ placements, settings });
const codes = (r) => r.warnings.map((w) => w.code);

test("shipped presets reference real items and compatible devices", () => {
  for (const file of load("presets/index.json").presets) {
    const r = evaluate(idx, load(`presets/${file}`));
    assert.ok(!codes(r).includes("UNKNOWN_ITEM"), file);
    assert.ok(!codes(r).includes("INCOMPATIBLE"), file);
  }
});

test("current standing fits with no errors", () => {
  const r = evaluate(idx, load("presets/current-standing.json"));
  assert.equal(r.summary.counts.error, 0, JSON.stringify(r.warnings));
  assert.equal(r.devices["ai-01.igpu"].used, 37.5);
  assert.equal(r.devices["ai-01.r9700"].used, 10);
  assert.equal(r.summary.models, 3);
});

test("two LLMs on one GPU breaks the one-model-per-GPU rule", () => {
  const r = evaluate(idx, preset([
    { item: "qwen3.8-flash-next", variant: "halogen-igpu", device: "ai-02.igpu" },
    { item: "mistral-5-nano", variant: "crucible-igpu", device: "ai-02.igpu" },
  ]));
  assert.ok(codes(r).includes("MULTI_LLM_GPU"));
  assert.ok(!codes(r).includes("OVER_CAPACITY")); // 42 + 57 GiB fits in 124 GiB GTT
});

test("Glimmer on Paiton (29.5 GiB) plus the decider overflows the R9700 and would stream over PCIe", () => {
  const r = evaluate(idx, preset([
    { item: "glimmer-1.5", variant: "paiton-r9700", device: "ai-01.r9700" },
    { item: "clanker-decider", variant: "r9700", device: "ai-01.r9700" },
  ]));
  assert.equal(r.devices["ai-01.r9700"].used, 29.5 + 10);
  assert.ok(codes(r).includes("OVER_CAPACITY"));
  assert.ok(codes(r).includes("PCIE_STREAM"));
  assert.ok(!codes(r).includes("MULTI_LLM_GPU")); // the decider is a service, not an LLM
  const alone = evaluate(idx, preset([{ item: "glimmer-1.5", variant: "paiton-r9700", device: "ai-02.r9700" }]));
  assert.equal(alone.summary.counts.error, 0);
});

test("a 2-box model occupies both iGPUs, uses the link and trips ai-01's RAM watch", () => {
  const p = { item: "deepseek-v4.1-flash-1214", variant: "strixfold-pair", device: "ai-02.igpu" };
  assert.deepEqual(placementDevices(idx, p).sort(), ["ai-01.igpu", "ai-02.igpu"]);
  const r = evaluate(idx, preset([p]));
  assert.equal(r.devices["ai-01.igpu"].used, 104.1);
  assert.equal(r.devices["ai-02.igpu"].used, 104.1);
  assert.ok(codes(r).includes("LINK_IN_USE"));
  const pressure = r.warnings.filter((w) => w.code === "HOST_RAM_PRESSURE");
  assert.deepEqual(pressure.map((w) => w.host), ["ai-01"]); // ai-02 has no recorded eviction history
});

test("host RAM counts iGPU GTT plus CPU slices", () => {
  const r = evaluate(idx, preset([
    { item: "mistral-5-nano", variant: "crucible-igpu", device: "ai-01.igpu" },
    { item: "eval-harness", variant: "cpu", device: "ai-01.cpu" },
    { item: "clanker-voice", variant: "cpu", device: "ai-01.cpu" },
  ]));
  assert.equal(r.hosts["ai-01"].ram.used, 57 + 16);
  assert.equal(r.hosts["ai-01"].cpu.used, 8);
  assert.ok(codes(r).includes("CPU_CONTENTION"));
  assert.ok(!codes(r).includes("HOST_RAM_PRESSURE"));
});

test("SSD counts downloads only for weights not already on that disk", () => {
  const r = evaluate(idx, preset([
    { item: "glimmer-1.5", variant: "paiton-r9700", device: "ai-01.r9700" }, // 19 GB, only on ai-02
    { item: "eval-harness", variant: "cpu", device: "ai-01.cpu" }, // 70 GB image
    { item: "glimmer-1.5", variant: "paiton-r9700", device: "ai-02.r9700" }, // already on ai-02
  ]));
  assert.equal(r.hosts["ai-01"].ssd.need, 19 + 70);
  assert.equal(r.hosts["ai-01"].ssd.after, 257 - 89);
  assert.equal(r.hosts["ai-02"].ssd.need, 0);
});

test("SSD warns below the floor and errors when it runs out", () => {
  const fn = { item: "qwen3.8-flash-next", variant: "crucible-igpu", device: "ai-01.igpu" }; // 110 GB
  const harness = { item: "eval-harness", variant: "cpu", device: "ai-01.cpu" }; // 70 GB
  const nano = { item: "mistral-5-nano", variant: "crucible-igpu", device: "ai-01.igpu" }; // 61 GB, only on ai-02
  const paiton = { item: "glimmer-1.5", variant: "paiton-r9700", device: "ai-01.r9700" }; // 19 GB
  const ssdWarnings = (r) => r.warnings.filter((w) => w.host === "ai-01" && (w.code === "SSD_LOW" || (w.code === "OVER_CAPACITY" && w.message.includes("SSD"))));

  assert.deepEqual(ssdWarnings(evaluate(idx, preset([fn, harness]))), []); // 77 GB left
  const low = evaluate(idx, preset([fn, harness, nano])); // 16 GB left
  assert.equal(low.hosts["ai-01"].ssd.after, 257 - 241);
  assert.deepEqual(ssdWarnings(low).map((w) => w.code), ["SSD_LOW"]);
  const out = evaluate(idx, preset([fn, harness, nano, paiton])); // 3 GB short
  assert.deepEqual(ssdWarnings(out).map((w) => w.code), ["OVER_CAPACITY"]);
});

test("R9700 power cap changes Glimmer's watts and throughput from the measured sweep", () => {
  const p = { item: "glimmer-1.5", variant: "paiton-r9700", device: "ai-02.r9700" };
  const at240 = effectivePerf(idx, preset([p], { "ai-02.r9700": { power_cap_w: 240 } }), p);
  const at300 = effectivePerf(idx, preset([p], { "ai-02.r9700": { power_cap_w: 300 } }), p);
  assert.equal(at240.power_w, 239);
  assert.equal(at240.decode_single, 264);
  assert.equal(at240.decode_agg, 374);
  assert.equal(at300.decode_single, 271);
  const r = evaluate(idx, preset([p], { "ai-02.r9700": { power_cap_w: 240 } }));
  // 239 W Glimmer + ai-01's idle R9700 (20 W).
  assert.equal(r.summary.watts, 239 + 20);
  assert.equal(r.summary.aggTps, 374);
});

test("every bench key in models.json exists in the campaign evidence", () => {
  const byok = load("../executor/r9700-campaign/byok-results.json");
  const keys = idx.models.items.flatMap((it) => it.variants.flatMap((v) => (v.bench || []).map((b) => b.key).filter(Boolean)));
  assert.ok(keys.length > 0);
  for (const k of keys) assert.ok(byok[k], `missing run root ${k}`);
});

test("drop resolution picks a compatible variant and rejects impossible targets", () => {
  assert.equal(variantForDevice(idx, "glimmer-1.5", "mac.gpu", "paiton-r9700").id, "splash-mac");
  assert.equal(variantForDevice(idx, "glimmer-1.5", "ai-01.igpu", "paiton-r9700"), null);
  assert.ok(compatibleDevices(idx, "npu-asr").every((d) => d.endsWith(".npu")));
  const r = evaluate(idx, preset([{ item: "glimmer-1.5", variant: "paiton-r9700", device: "mac.gpu" }]));
  assert.ok(codes(r).includes("INCOMPATIBLE"));
});
