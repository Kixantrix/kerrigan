# Placement planner

An interactive map of which model or service runs on which part of the home AI hardware. You drag cards onto devices (ai-01, ai-02, the USB4 link between them, and the Mac). Each device shows memory, SSD, power and CPU budget, and warns when a layout breaks a standing rule. Layouts are saved as presets: general use, evals and testing, and so on.

It's a static page with no build step, no backend and no CDN, so it works offline.

## Open it

```bash
cd benchmarks/michael/placement
python3 -m http.server 8765
# open http://localhost:8765/
```

It needs HTTP (not `file://`) because it fetches the JSON files.

## Use it

- **Place:** drag a card from *Models & services* onto a device. While you drag, every device that can take the card previews its fill (a dashed ghost on its bar) and a badge: `fits`, `2nd LLM`, `over`, `RAM watch`, and so on. Devices that can't run the card are dimmed.
- **Keyboard / touch:** focus a card (or a placed chip) and press <kbd>Enter</kbd>, or click it; then choose **Place here** on a highlighted device. <kbd>Esc</kbd> cancels. On a chip, <kbd>Delete</kbd> removes it and <kbd>I</kbd> opens details. Dragging a chip back onto the tray removes it.
- **Engine and power:** a chip's dropdown switches engine where a device has several (Flash-Next: Halogen or Crucible). Each R9700 has a power-cap selector (210/240/270/300 W; ★ = the agreed 240 W). Glimmer's watts, decode and prefill follow the measured power sweep.
- **Details:** the `i` button opens every number for a card with its source file.
- **Presets:** the selector loads one. **Save** (or <kbd>⌘/Ctrl</kbd>+<kbd>S</kbd>) writes it. The **Preset** menu has Save as, Rename / describe, Duplicate, Delete, Export JSON, Import JSON, Discard changes, Clear and Reload shipped presets. Presets live in `localStorage` (`mbench.placement.v1`).
- **Shipping a preset:** Export it, save the file in `presets/`, and add the file name to `presets/index.json`.

## What the indicators mean

| Indicator | How it is computed |
|---|---|
| Device bar | Sum of placed footprints (GiB) against the device's memory. Solid = measured or reported; hatched = lower bound from weights on disk (resident size never recorded); striped = engine reserves the whole card (`reserve: "device"`; none today). |
| Host RAM | iGPU GTT + CPU/NPU items, against 128 GiB (GTT is system RAM). The amber tick on ai-01 is the ~100 GiB line where it has had GPU-queue evictions. |
| SSD | Free space from the latest disk notes, minus downloads for weights not already on that disk. |
| Power | Measured watts only: the R9700 lane at its cap, plus ~20 W per idle R9700. Other lanes are counted as "unmeasured", never guessed. |
| Agent throughput | Sum of each LLM's aggregate decode at its stated concurrency (single-stream decode if no aggregate is measured). |

Warnings: over capacity (device, host RAM, SSD, CPU), weights that would stream over the R9700's PCIe Gen4 x4 (~7 GB/s) link, more than one LLM on a GPU, ai-01 host-RAM pressure, a 2-box model using USB4, voice next to a CPU-heavy slice, rejected or untested variants, and unmeasured footprints (info).

## Data

- `data/hardware.json`: hosts, devices, capacities, link, SSD free space. Every value has a `src`.
- `data/models.json`: cards, each with variants per device/engine: memory at context × concurrency, SSD, power, decode/aggregate/prefill, bench pass rates and medians, AA index, engine, quant, status and sources. Unsourced fields are `null` and show as "unmeasured". `aa_index` is per model, with the Artificial Analysis version, source URL and date checked (theopenweights.com, AA v5.1.1, 2026-12-29). Flash-Next's 28.2 comes from Mistral's model card on AA v5.0.2 and is flagged `version_mismatch` (shown as `AA 28.2*`).
- `presets/*.json`: the shipped starters (`current-standing`, `general-use-proposed`, `evals-testing`, `deepseek-both-boxes`), listed in `presets/index.json`.

Sources: `scorecards/r9700-campaign-summary.md`, `executor/r9700-campaign/` (README, `byok-results.json`, `lane-power2.json`, `pcie-and-restore-checks.json`, concurrency JSONL), `scorecards/overview.md` and per-model scorecards, `specs/projects/michael-bench/plan.md`, `specs/projects/hybrid-engine/`, and the Dec 30 home-lab and coordinator notes (SSD free space, ai-01 eviction history, service ports, harness caps).

### Refreshing from new bench results

```bash
python3 tools/update_from_evidence.py --check   # exit 1 if models.json is stale
python3 tools/update_from_evidence.py           # apply
```

It matches each bench entry's `key` to a run root in `executor/r9700-campaign/byok-results.json` and rewrites pass, total and median on that line only. Run roots that no card references are listed, so you can add them to a variant's `bench` list. Other fields (memory, power, throughput) are edited by hand in `models.json` with a `src`.

## Tests

```bash
node --test benchmarks/michael/placement/tests/
```

They cover the fit and warning engine (`model.js`, no DOM): capacity, PCIe streaming, one model per GPU, 2-box spans and the USB4 link, ai-01 RAM pressure, SSD downloads and floors, power-cap profiles, drop resolution, and that every shipped preset and bench key resolves.

## Design

A dark instrument panel: two neutrals, one teal accent, and amber/red only for warnings; monospace tabular numbers. Hosts are rack columns, with the USB4 link as a bridge that lights up when a 2-box model uses it. The one distinctive element is the **fit preview while dragging**: you see where a model fits, and why not, before you let go. It works at ~900 px (side panel: the tray becomes a horizontal strip and the summary 3 × 2), full screen, and down to phone width.
