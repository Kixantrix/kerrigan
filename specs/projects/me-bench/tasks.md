# Me-bench tasks

Wave order follows the plan milestones. ME-001–ME-007, ME-010, ME-011 and ME-015 are implemented, plus the rubric runner and Copilot judges, in `me-bench/` (local session, 2026-12-13), with Docker integration in `.github/workflows/me-bench.yml`; the rest are not yet dispatched.

| ID | Task | AC | Depends on |
|---|---|---|---|
| ME-001 | Inventory Michael Bench modules and map each to "extract", "replace with Harbor/Inspect/GuideLLM", or "drop". | — | — |
| ME-002 | Standalone package skeleton (CLI, config, setups.yaml schema), Apache-2.0. | AC-ME-001 | ME-001 |
| ME-003 | Miner emitting Harbor task format, reusing an environment builder. | AC-ME-002 | ME-002 |
| ME-004 | Admission review: mechanical check + multi-model audit + versioned successors. | AC-ME-003 | ME-003 |
| ME-005 | Runner integration with Harbor agents and Inspect; frozen conditions; preflight. | AC-ME-004 | ME-002 |
| ME-006 | Failure attribution panel and deterministic receipts. | AC-ME-005 | ME-005 |
| ME-007 | Meters and report: CIs, time, tok/s, cached %, cost per pass, n/a handling. | AC-ME-006 | ME-005 |
| ME-008 | Public eval import via Harbor adapters, reported separately. | AC-ME-009 | ME-005 |
| ME-009 | Egress test. | AC-ME-011 | ME-005 |
| ME-010 | Energy meters (hwmon, powermetrics, RAPL, NVML, smart plug). | AC-ME-010 | ME-007 |
| ME-011 | ROI model and delegation matrix. | AC-ME-007, AC-ME-008 | ME-007 |
| ME-012 | Rebuild Michael Bench as a Me-bench configuration (the user's own profile), confirm the same decisions, then retire the Michael Bench-specific code. | all | ME-011 |
| ME-013 | Pilot playbook and 3–5 pilots. | — | ME-012 |
| ME-014 (stretch) | Recipe sweeps, training export with a held-out split, and an eval-in-the-loop API. | AC-ME-012 | ME-011 |
| ME-015 | Session miner: import agent session logs (Copilot, Claude Code, Codex, OpenHands), redact and get user approval, classify each session into a verifiable task, a rubric task or a replay trace, replay with a simulated user, and derive the workload mix for weighting. | AC-ME-013 | ME-004, ME-005 |
