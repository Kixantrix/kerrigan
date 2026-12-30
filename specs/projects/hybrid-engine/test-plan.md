# Test plan: Hybrid engine

Code and tests live in `Kixantrix/vhs-models` under `hybrid-engine/`. See `acceptance-tests.md` for the AC → test map and `docs/test-strategy.md` for levels and environments.

## Levels

- **Unit (cloud-linux):** receipt validator and experiment-log check, exactness comparator, routing-stats aggregation and privacy checks, placement planner, link cost model, prefix-key logic, draft evaluator, window guard, power tool against a fake sysfs tree. Synthetic fixtures only; no session data and no GPU.
- **Integration (local-attested-strix-r9700):** fork with all flags off vs upstream on the box (parity); profiler hook → planner → executor round trip on a small prompt set.
- **Smoke (local-attested-strix-r9700):** `hybrid-engine/smoke/smoke.sh <url>`: `/health`, `/v1/models` id, one short chat, one streamed chat, one tool call. Required before any tune run.
- **Scenario (local-attested-strix-r9700, -strix-pair):** exactness on the box and standing-state restore (the guardrails). Experiments H1–H10 are not pass/fail tests; each writes a receipt and a log row.
- **E2E:** Michael Bench tune runs through Copilot CLI BYOK against the test endpoint once an idea looks real, and for the pass-rate check on lossy changes. Confirm runs only for publishable rows.

## Tooling

- Python + pytest for offline tools (same toolchain as kerrigan `benchmarks/michael/`).
- Engine fork's own test suite runs in its container build.
- Michael Bench tune/confirm drivers on the Mac under `caffeinate -i`; grading on the Mac (Colima).
- Evidence: one JSON receipt per window (engine commit, image digest, weights hash, placement hash, draft-head hash, power profile, box, timings, pre/post standing state).

## Risk areas / focus

- Token identity across devices: reduction order differs between gfx1151 and gfx1201 kernels, so the same math can round differently. If identity fails only from cross-device reduction order, record it and decide with the user whether to accept a top-1-agreement threshold instead. Never relax it silently.
- Overfitting: held-out sessions for hit rate and draft acceptance; Michael Bench scored tasks excluded from all tuning data.
- Restore after failure: kill the engine mid-window and confirm the guard restores the standing model and power caps.
- Measurement noise: comparisons against H0 alternate order and use the same box, tasks and context settings; re-measure H0 before reporting an opportunity.
