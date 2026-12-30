# Hybrid engine tasks

None dispatched. Box tasks are `R-local.device-io` and run in a local executor session after the user's go; offline tasks are `R-cloud-default` (synthetic fixtures only, no session data, no hardware).

| ID | Task | AC | Routing | Depends on |
|---|---|---|---|---|
| HE-001 | Take in the bake-off result: winner, commit, image digest, weights hash, launch config, tune numbers on the phase-1 box. Write the baseline receipt. | AC-HE-001 | R-local.device-io | bake-off |
| HE-002 | Fork the winner (own repo), add the feature-flag scaffold (all off = upstream), and confirm baseline parity on the box. | AC-HE-001 | R-local.device-io | HE-001 |
| HE-003 | Exactness comparator and the fixed T=0 prompt set (≥32 prompts, ≥512 tokens, including tool-call and 128K prompts). | AC-HE-002 | R-cloud-default | — |
| HE-004 | `routing-stats.json` schema, offline aggregation from router traces, held-out split, scored-task exclusion and approval checks. | AC-HE-003 | R-cloud-default | — |
| HE-005 | Placement planner and bandwidth/latency cost model (`budgets.yaml` → `placement.yaml`), with skewed and uniform fixtures. | AC-HE-004 | R-cloud-default | HE-004 |
| HE-006 | Window guard (preflight, ai-01 announcement record, always-restore) and power profile tool against a fake sysfs tree. | AC-HE-008, AC-HE-011 | R-cloud-default | — |
| HE-007 | Link cost model for phase 2 (pipeline vs expert-parallel) from given latency/throughput. | AC-HE-012 | R-cloud-default | HE-005 |
| HE-008 | On the box: measure R9700 PCIe throughput and latency both ways, cross-device sync cost, free memory per device. Write `budgets.yaml`. Rerun the planner; stop and report if the prediction is under +15%. | AC-HE-004 | R-local.device-io | HE-002, HE-005 |
| HE-009 | Routing profiler hook in the fork; run on the approved replay set to produce real `routing-stats.json`. | AC-HE-003 | R-local.device-io | HE-002, HE-004 |
| HE-010 | Hybrid executor following `placement.yaml`, plus server endpoints and smoke on a test port. | AC-HE-002, AC-HE-004, AC-HE-005 | R-local.device-io | HE-008, HE-009 |
| HE-011 | Tune the native MTP head on the session train split; evaluate acceptance and speed on held-out sessions. | AC-HE-006 | R-local.device-io | HE-010 |
| HE-012 | Agent-loop prefix cache. | AC-HE-007 | R-local.device-io | HE-010 |
| HE-013 | Power profiles on the box with energy per passed task. | AC-HE-008 | R-local.device-io | HE-006, HE-010 |
| HE-014 | Michael Bench tune gate vs the re-measured best published engine. Write go/drop to `plan.md`. | AC-HE-010, AC-HE-011 | R-local.device-io | HE-011 – HE-013 |
| HE-015 | (Optional, user OK) Router bias with quality comparison. | AC-HE-009 | R-local.device-io | HE-014 |
| HE-016 | Confirm run (full 26) only for a publishable row. | AC-HE-010 | R-local.device-io | HE-014 |
| HE-017 | Phase 2: USB4 link microbenchmark over thunderbolt0+1 and Flash split prediction against the user's threshold. | AC-HE-012 | R-local.device-io | HE-007, HE-014 (go) |
| HE-018 | Phase 2: Flash 2-bit two-box split, smoke, exactness vs a reference engine, tune measurement. | AC-HE-013 | R-local.device-io | HE-017 (go) |

Waves: offline HE-003, HE-004, HE-006 in parallel (no shared files), then HE-005, then HE-007. Box tasks run one at a time on one box (one window at a time).
