# Plan: Hybrid engine

Status: spec only (Dec 29). No engine code and no hardware work yet. The engine bake-off is running in parallel and picks the base engine; hardware windows are pre-approved once the base engine is picked (user, Dec 29: "don't wait for me. test stuff"). The project is exploratory (user, Dec 29: "I don't want to have hard metric milestones, just want you to experiment and see where we think there's opportunities").

## Prior decisions

- Dec 29 (user): "We have heterogeneous hardware to experiment with -- why can we not tune our own engine?" Approved: write this spec in parallel with the bake-off.
- Fork the best existing open engine; don't write one from scratch. Our layer is (1) expert placement and router bias from the user's own routing statistics, (2) a draft/MTP head tuned to the user's sessions, (3) prefix/agent-loop caching, (4) power-cap profiles.
- First model: Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview, native MXFP4 experts, BF16 trunk, MTP depth 3). Then Mistral 5 Flash quantized (user: "want to try the bigger mistral at quant"), which needs both boxes.
- Guardrails only, no speed gates: T=0 greedy token identity against the base engine for lossless changes; Michael Bench tune pass rate for lossy ones; the standing safety/restore rules. (An earlier draft's ≥15% gate, drop rule, stop-gates and 20 tok/s phase-2 threshold were removed by the user on Dec 29.)
- Measurement: cheapest test that answers the question first (roofline, microbench, probe); a Michael Bench tune run once an idea looks real; confirm only for a publishable row. Tune rows are exploratory and never pooled with scored rows.
- Standing user rules apply (Michael Bench `plan.md`): one model per GPU; draft/MTP on by default; drivers on the Mac on AC with the lid open under `caffeinate -i`; grading only on the Mac; no kernel/GTT/GRUB/BIOS changes without the user; restore the standing state after every window; ai-01 :8731 serves Clanker, so ai-01 outages are allowed in test windows but announced.
- Routing: anything touching the boxes is `R-local.device-io` (local executor session). Engine-neutral offline tools with synthetic fixtures are `R-cloud-default`.
- Earlier Nano evidence (Dec 18, exploratory): llama.cpp HIP 15 tok/s decode / 192 tok/s prefill; Vulkan with a Q4_0 trunk requant and no MTP 43 / 625 (quality unvalidated).

## How we work

1. **Setup (once):** take in the bake-off winner as the reference (H0) on ai-02 and import it into vhs-models. Build the shared tools: receipt + log check, exactness comparator, window guard + R9700 power tool, smoke, routing-stats aggregation, planner/cost model.
2. **Loop:** pick the open hypothesis in `experiments.md` with the highest expected upside per hour, run its quick measurement, write a receipt, then update its result and opportunity estimate and re-rank. Build an engine change only when the quick measurement says the upside is real. Check correctness (identity or pass rate) before calling anything an opportunity.
3. **Report:** a short opportunity summary to the user whenever the ranking changes materially, e.g. "H1: trunk on the R9700 measured at +X% decode; next: H4".

Code layout (user, Dec 29: "in vhs models please"): all code lives in the existing private satellite repo `Kixantrix/vhs-models`, under `hybrid-engine/`:
- `hybrid-engine/engine/`: the base engine imported with `git subtree` at the pinned commit (upstream kept as a remote so rebases stay cheap; upstream LICENSE kept).
- `hybrid-engine/tools/`: profiler aggregation, planner, cost models, exactness comparator, window guard, power tool.
- `hybrid-engine/tests/`, `hybrid-engine/smoke/`, `hybrid-engine/scenarios/`.

The spec stays here in kerrigan, next to Michael Bench and me-bench, which it depends on. Session data, weights and draft heads are never committed to either repo.

## Risks

- **PCIe handoff latency.** Weights are parked on the R9700 (architecture.md, design principle), so decode depends on small-message round-trip latency and per-layer sync over 72 sublayers, not on bulk bandwidth. The link is measured at Gen4 x4 (7.2 / 7.0 GB/s H2D / D2H on ai-02, Dec 30; the sysfs Gen5 x16 reading was misleading), which only affects load time. H1 measures this first.
- **Mixed-arch process.** One process driving gfx1151 and gfx1201 needs a ROCm container that supports both. Check before building on it.
- **Base engine fit.** The winner may lack a gfx1201 path (Crucible) or Nano support may be preview-quality. The bake-off result decides how much executor work H1/H2 need.
- **Baseline moves.** Published engines improve quickly. Re-measure H0 before reporting any opportunity rather than reusing old numbers.
- **Overfitting.** Workload-tuned placement and drafting can look good on the data they were tuned on. Held-out splits and the exclusion of scored tasks are mandatory.
- **Phase 2 link.** USB4 is ~9 Gb/s per cable, TCP only, ~0.7–1.0 ms ping, no RDMA. Lucebox found per-step cross-box messages dominate. H8 may well end at its microbenchmark.

## Decisions (user, Dec 29)

1. **Phase-1 box: ai-02.** Its R9700 is idle and Clanker doesn't depend on it. ai-01 is not used in phase 1.
2. **Reference weights:** compare each engine at its best published configuration; exactness is measured against the base engine on the same weights; any trunk requant is quality-gated on Michael Bench tune pass rate against the native BF16 trunk.
3. **No hard metric milestones:** exploratory; findings reported as opportunities. Useful comparison axes are decode/prefill tok/s, TTFT, median time to verified completion and energy, always against H0.
4. **Power:** R9700 caps only (hwmon `power1_cap`, runtime). No SoC/iGPU limits (`ryzenadj`).
5. **Router bias:** an idea (H6) like any other, ranked by expected upside; lossy, so pass-rate checked.
6. **Phase 2 (Flash):** the user paused Flash on off-the-shelf engines "until we build a custom inference setup for it" (Dec 30), so Flash is this project's phase-2 target. Single-box resident split first (H10), two-box over USB4 (H8) as the fallback. No go threshold; ranked by expected upside.
7. **Windows:** "don't wait for me. test stuff". Box windows are approved once the bake-off picks the base engine; no per-window go. Standing rules (announce ai-01 outages, restore, Mac on AC) still apply.
8. **Code layout:** `Kixantrix/vhs-models` (see Code layout). Spec stays in kerrigan.
