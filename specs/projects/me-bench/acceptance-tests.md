# Me-bench acceptance tests

| AC | Test | Scenario |
|---|---|---|
| AC-ME-001 | `init_detects_environment` | On a clean container with Docker and fake endpoints, `init` finds harnesses, endpoints and meters and writes an editable config in under 10 minutes. |
| AC-ME-002 | `mine_emits_admitted_tasks` | Given a fixture repo with PRs that do and don't have tests, every emitted task fails at base and passes with the real change, and the others are rejected with reasons. |
| AC-ME-003 | `audit_flags_seeded_defects` | Seeded tasks with a contradiction, a leaked answer, an overspecified check and an untested requirement are each flagged; a successor retires its predecessor with evidence. |
| AC-ME-004 | `cross_setup_run_records_condition` | One task runs on a fake cloud endpoint and a fake local endpoint through the same agent; both produce graded results with usage, timings and frozen conditions. |
| AC-ME-005 | `failures_are_attributed` | Fixture runs with a model error, a broken task and a harness crash are attributed correctly; the harness fault is rerun and the task fault excluded, both disclosed. |
| AC-ME-006 | `report_metrics_and_na` | The report shows every metric per setup, with n/a (never zero) where a meter is absent. |
| AC-ME-007 | `roi_math` | Known hardware price, lifetime, utilisation and electricity inputs give the expected amortised cost per pass and payback period. |
| AC-ME-008 | `delegation_tiers` | Synthetic results produce the expected established / provisional / insufficient tiers per work type. |
| AC-ME-009 | `public_eval_kept_separate` | A Harbor public-eval subset runs beside private tasks and appears in a separate section, never pooled. |
| AC-ME-010 | `energy_on_real_hardware` | On a real GPU box, energy per pass is measured with coverage reported (scenario test, attested locally). |
| AC-ME-011 | `no_unexpected_egress` | With egress logging on, a full run contacts only the configured model endpoints. |
| AC-ME-012 | `recipe_sweep_and_export` | Two recipe variants of a fake model produce a ranked recipe report; export writes RL environments and SFT/preference records and never includes held-out tasks. |
| AC-ME-013 | `session_mining` | Fixture Copilot and Claude Code session logs with seeded secrets: secrets are redacted, unapproved sessions are skipped, each session is classified correctly as verifiable, rubric or replay, and the work-type mix matches the fixture. |
