# Hybrid engine tasks

None dispatched. All code goes to `Kixantrix/vhs-models` under `hybrid-engine/` (issues and PRs there). Box tasks are `R-local.device-io`: local executor session on ai-02 (both boxes for H8), pre-approved once the base engine is picked. Offline tasks are `R-cloud-default`: Copilot cloud agent on vhs-models, synthetic fixtures only, no session data, no hardware.

## Setup

| ID | Task | AC | Routing | Depends on |
|---|---|---|---|---|
| HE-001 | Import the bake-off winner into `hybrid-engine/engine/` with `git subtree` (upstream remote, LICENSE kept). Add a feature-flag scaffold (all off = upstream). Record H0 on ai-02 with a receipt. | AC-HE-001, AC-HE-005, AC-HE-007 | R-local.device-io | bake-off, HE-002, HE-004 |
| HE-002 | Receipt schema + validator and the `experiments.md` log check. | AC-HE-001, AC-HE-003, AC-HE-004 | R-cloud-default | — |
| HE-003 | Exactness comparator and the fixed T=0 prompt set. | AC-HE-002 | R-cloud-default | — |
| HE-004 | Window guard, R9700 power tool (fake sysfs), smoke script. | AC-HE-005, AC-HE-007 | R-cloud-default | — |
| HE-005 | Routing-stats aggregation with data-hygiene loaders; placement planner and bandwidth/latency cost model (incl. the USB4 split model). | AC-HE-006 | R-cloud-default | — |

## Experiments (pick order follows `experiments.md`, not this table)

| ID | Experiment | AC | Routing |
|---|---|---|---|
| HE-E1 | H1 parked hot set on R9700: microbench small-message (4–64 KB) iGPU↔R9700 round-trip latency and per-layer sync cost, many times per step; roofline with measured numbers; build only if upside looks real. Bulk bandwidth only for load time. | AC-HE-001, 002, 005 | R-local.device-io |
| HE-E2 | H2 hot-expert placement: routing skew from approved replays, then placement build. | AC-HE-001, 002, 006 | R-local.device-io |
| HE-E3 | H3 tuned MTP head: native acceptance first, then tuning on the train split. | AC-HE-001, 002, 006 | R-local.device-io |
| HE-E4 | H4 agent-loop prefix cache: offline reuse analysis, then cache. | AC-HE-001, 002 | R-local.device-io (trace analysis on the Mac over approved sessions, then the box) |
| HE-E5 | H5 R9700 power-cap sweep. | AC-HE-001, 005 | R-local.device-io |
| HE-E6 | H6 router bias (lossy). | AC-HE-001, 003 | R-local.device-io |
| HE-E7 | H7 trunk requant (lossy). | AC-HE-001, 003 | R-local.device-io |
| HE-E9 | H9 placement stability: from routing stats over approved replays, hit rate of one fixed hot set per time window/session/work type vs a per-window optimum, and how often re-placement would pay. | AC-HE-001, 006 | R-local.device-io (needs the profiler hook on the box) |
| HE-E10 | H10 Flash Q2_K resident on ai-02: memory-fit plan (weights + KV + compute buffers within GTT 124 GiB + R9700 31.9 GiB), parked hot set on the R9700, cold experts on the iGPU, no SSD tier; compare with the SSD-streaming reference (H0-F). | AC-HE-001, 002, 005 | R-local.device-io |
| HE-E8 | H8 Flash 2-bit over USB4: link microbench + cost model, then split. | AC-HE-001, 002, 005 | R-local.device-io (both boxes; announce ai-01) |

Waves: HE-002 – HE-005 run in parallel (separate files). Box experiments run one window at a time.
