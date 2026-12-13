# Me-bench plan

## Prior decisions

- December 13 (user direction): build an open, self-hosted toolchain, not a cloud product. Focus: "evals that help you choose the best model for your work: in your harness, on your code, in your environment, with your models local or cloud", capturing quality, time to complete, energy and cost into an ROI decision (e.g. "we bought a DGX Station, which setup pays off best?"). Reuse existing repos where they fit.
- Draft the spec in Kerrigan; move to its own repo when building starts.
- Michael Bench is the reference implementation and proving ground.
- December 13 (user direction): long term, Me-bench *replaces* Michael Bench; the user's own bench becomes a Me-bench configuration ("Michael's profile": his repos, harnesses, Mac and Strix setups, cloud models). While Michael Bench windows are running on the Mac or Strix boxes, Me-bench development must not use that hardware (no model servers, Docker, or ssh to the boxes).

## Landscape (research, 2026-12-13)

- **Reuse:** Harbor (task format, ~60 agent adapters, ~70 public eval adapters), Inspect (non-agentic evals, local providers), SWE-rebench-V2 builder / SWE-smith (environment construction), GuideLLM (serving throughput), llama-bench / LocalScore (single-node speed).
- **Closest competitors:** codeprobe (Sourcegraph-backed, PR mining + recommendation), ab-eval (PR mining + base-fail/oracle-pass). Both tiny; neither does audits, attribution, energy or ROI.
- **Biggest threat:** Harbor adding mining and audits; mitigate by contributing upstream.

## Milestones

1. **Extract** Michael Bench pieces into a standalone package: miner, admission review, attribution, meters, report. Michael Bench keeps working on top of it.
2. **Harbor integration:** run Me-bench tasks through Harbor agents and adapters; emit Harbor task format; import public evals.
3. **v1 (minimal valuable):** init → mine → admit → run (cloud + local) → grade → attribute → scorecard with CIs, cost per pass, tok/s, time; frozen conditions.
4. **v1.1:** energy meters, ROI view, delegation matrix, concurrency and context-depth probes.
5. **Pilots:** 3–5 teams, including one on new GPU hardware (DGX-class or Strix Halo), each making a real decision.
6. **Stretch: optimization pipelines.** Recipe sweeps, export to RL environments and SFT/preference data, an eval-in-the-loop API, and a held-out split.

## Risks

- Demand is unproven: run the pilots before heavy investment.
- Eval cost: budget caps, screening at 1 repeat, decisions at 3.
- Task review effort is the expensive part: make the audit cheap and parallel.
- Model churn: rerun scheduling and a discovery feed.
- Private code: self-hosted only, no telemetry.
