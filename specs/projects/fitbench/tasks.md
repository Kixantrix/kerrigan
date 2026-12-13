# Fitbench tasks

Not yet dispatched. Wave order follows the plan milestones.

| ID | Task | AC | Depends on |
|---|---|---|---|
| FB-001 | Inventory Michael Bench modules and map each to "extract", "replace with Harbor/Inspect/GuideLLM", or "drop". | — | — |
| FB-002 | Standalone package skeleton (CLI, config, setups.yaml schema), Apache-2.0. | AC-FB-001 | FB-001 |
| FB-003 | Miner emitting Harbor task format, reusing an environment builder. | AC-FB-002 | FB-002 |
| FB-004 | Admission review: mechanical check + multi-model audit + versioned successors. | AC-FB-003 | FB-003 |
| FB-005 | Runner integration with Harbor agents and Inspect; frozen conditions; preflight. | AC-FB-004 | FB-002 |
| FB-006 | Failure attribution panel and deterministic receipts. | AC-FB-005 | FB-005 |
| FB-007 | Meters and report: CIs, time, tok/s, cached %, cost per pass, n/a handling. | AC-FB-006 | FB-005 |
| FB-008 | Public eval import via Harbor adapters, reported separately. | AC-FB-009 | FB-005 |
| FB-009 | Egress test. | AC-FB-011 | FB-005 |
| FB-010 | Energy meters (hwmon, powermetrics, RAPL, NVML, smart plug). | AC-FB-010 | FB-007 |
| FB-011 | ROI model and delegation matrix. | AC-FB-007, AC-FB-008 | FB-007 |
| FB-012 | Rebuild Michael Bench as a Fitbench configuration (the user's own profile), confirm the same decisions, then retire the Michael Bench-specific code. | all | FB-011 |
| FB-013 | Pilot playbook and 3–5 pilots. | — | FB-012 |
