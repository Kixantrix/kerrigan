# Plan: Hybrid engine

Status: spec only (Dec 29). No engine code and no hardware work yet. The engine bake-off is running in parallel and picks the base engine; hardware windows wait for the user's go.

## Prior decisions

- Dec 29 (user): "We have heterogeneous hardware to experiment with -- why can we not tune our own engine?" Approved: write this spec in parallel with the bake-off.
- Fork the best existing open engine; don't write one from scratch. Our layer is (1) expert placement and router bias from the user's own routing statistics, (2) a draft/MTP head tuned to the user's sessions, (3) prefix/agent-loop caching, (4) power-cap profiles.
- First model: Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview, native MXFP4 experts, BF16 trunk, MTP depth 3). Then Mistral 5 Flash quantized (user: "want to try the bigger mistral at quant"), which needs both boxes.
- Gates: T=0 greedy token identity against the base engine for lossless features; ≥15% over the best published engine on the same hardware on Michael Bench, otherwise drop (proposed margin; see Open decisions).
- Measurement is Michael Bench: tune mode first, confirm (full 26) only for a publishable row; tune rows are exploratory and never pooled with scored rows.
- Standing user rules apply (Michael Bench `plan.md`): one model per GPU; draft/MTP on by default; drivers on the Mac on AC with the lid open under `caffeinate -i`; grading only on the Mac; no kernel/GTT/GRUB/BIOS changes without the user; restore the standing state after every window; ai-01 :8731 serves Clanker, so ai-01 outages are allowed in test windows but announced.
- Routing: anything touching the boxes is `R-local.device-io` (local executor session). Engine-neutral offline tools with synthetic fixtures are `R-cloud-default`.
- Earlier Nano evidence (Dec 18, exploratory): llama.cpp HIP 15 tok/s decode / 192 tok/s prefill; Vulkan with a Q4_0 trunk requant and no MTP 43 / 625 (quality unvalidated).

## Milestones

| M | Outcome | Tasks | ACs | Where |
|---|---|---|---|---|
| M0 | Bake-off winner frozen as the baseline; fork pinned. | HE-001, HE-002 | AC-HE-001 | local |
| M1 | Offline tools with synthetic fixtures: exactness comparator, routing-stats schema, placement planner, window guard, power tool, link cost model. | HE-003 – HE-007 | AC-HE-002/003/004/008/011/012 (unit parts) | cloud |
| M2 | Measured budgets (PCIe link speed, free memory, sync latency), then hybrid executor on one box plus server smoke. Early stop: if the planner's prediction with measured numbers is below +15%, stop here and report. | HE-008 – HE-010 | AC-HE-002, 004, 005 | local |
| M3 | Tuned draft/MTP head, prefix cache, power profiles on the box. | HE-011 – HE-013 | AC-HE-006, 007, 008 | local |
| M4 | Tune-mode gate → go or drop. Router bias only if M4 is close and the user agrees. Confirm run only for a publishable row. | HE-014 – HE-016 | AC-HE-009, 010, 011 | local |
| M5 | Phase 2: USB4 link feasibility for Flash, then the two-box split only if it clears the user's threshold. | HE-017, HE-018 | AC-HE-012, 013 | local |

Code layout (proposed): the engine fork lives in its own repository (a GitHub fork of the winner, so rebasing on upstream stays cheap). Engine-neutral tools and tests live in this repo at `hybrid-engine/`, next to `benchmarks/michael/`.

## Risks

- **PCIe link.** The R9700 reports Gen5 x16, but the DPM table shows Gen4 x4 (~8 GB/s). Per-layer cross-device sync over 72 sublayers could eat the gain. Measure first (HE-008); the planner uses measured numbers.
- **Mixed-arch process.** One process driving gfx1151 and gfx1201 needs a ROCm container that supports both. Check before building on it.
- **Base engine fit.** The winner may lack a gfx1201 path (Crucible) or Nano support may be preview-quality. The bake-off result decides how much executor work M2 is.
- **Baseline moves.** Published engines improve quickly. Re-measure the baseline at M4 rather than reusing the M0 numbers.
- **Overfitting.** Workload-tuned placement and drafting can look good on the data they were tuned on. Held-out splits and the exclusion of scored tasks are mandatory.
- **Phase 2 link.** USB4 is ~9 Gb/s per cable, TCP only, ~0.7–1.0 ms ping, no RDMA. Lucebox found per-step cross-box messages dominate. Phase 2 may well end at the feasibility check.

## Open decisions

1. **Phase-1 box.** Recommend **ai-02**: its R9700 is idle and Clanker doesn't depend on it, so windows only stop Flash-Next on Halogen and restore it. ai-01's R9700 runs the Clanker decider and its :8731 serves Clanker.
2. **Reference weights.** Crucible's 85–92 tok/s implies a quantized trunk, not the native BF16 one. Recommend: compare each engine at its best published configuration, measure exactness against the base engine on the same weights, and quality-gate any trunk requant on Michael Bench tune pass rate against the native BF16 trunk.
3. **Margin metric.** Recommend ≥15% on both decode tok/s and median time to verified completion, with no pass-rate loss.
4. **iGPU/SoC power limits.** R9700 caps via hwmon are runtime-only. Changing Strix SoC limits (for example with `ryzenadj`) is closer to firmware territory. Recommend R9700-only profiles unless the user approves SoC limits.
5. **Router bias.** It is lossy. Recommend off by default and tried only if M4 lands just under the margin.
6. **Phase-2 threshold.** The user sets the predicted Flash decode rate that justifies building the two-box split (for example ≥20 tok/s single stream).
7. **Relation to the R9700 A/B question.** This project is Michael Bench's option B (one model across iGPU + R9700) for Nano. Hardware windows for it wait for the user's go, like the rest of that A/B testing.
