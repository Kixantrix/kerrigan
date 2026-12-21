# Me-bench inventory of Michael Bench (ME-001)

Read-only survey of `benchmarks/michael/` and `tests/projects/michael_bench/` at commit 419cdc2 (2026-12-13), mapping each module to **extract** (copy into `me-bench/` with attribution and generalise), **replace** (use Harbor, Inspect or GuideLLM instead) or **drop** (specific to one experiment or superseded). Each row also says where the piece lands so Michael Bench can be rebuilt as a Me-bench profile (ME-012; draft profile in [`me-bench/src/mebench/examples/michael.profile.yaml`](../../../me-bench/src/mebench/examples/michael.profile.yaml)).

Nothing under Michael Bench was modified. The executor's live windows hash those sources, so any edits there wait until ME-012 and an idle executor.

## Summary

- **Size.** About 42,000 lines of Python in 389 files. About 17,900 lines are core modules (including roughly 6,800 in the executor). The rest are 70 task packages, their Harbor exports and per-task grader harnesses. Tests add about 8,100 lines in 17 files.
- **Extract (the trust and decision layer Me-bench owns).** Admission and attribution automation, metrics (Wilson, pass@k), the miner, the Harbor export/verify adapter, the ledger, frozen conditions and preflight, meters and probes, the delegation matrix and scorecards. About 7,000 lines, which should shrink a lot once the round-specific branches are removed.
- **Replace.** The Inspect engine proof and MB-005 CLI become Inspect proper. The Docker grader, its containment proofs and the bespoke public-anchor conversion become Harbor (separate verifier sandbox, `harbor run`, dataset adapters). Throughput microbenchmarks become GuideLLM.
- **Profile-only.** The native MXC transport (`local_transport/`, `native_transport/`, `replay_trial/`) is Michael's sandboxed harness. Me-bench keeps it as a `runner: native` plug-in for his profile rather than core, and generic users get Harbor agents instead.
- **Drop.** Dozens of one-off executor scripts (six dated safety proofs, four condition writers, round-specific runners and publishers, 14 shell scripts). Their logic survives in the extracted condition and preflight modules.

## Harbor today (verified from the repo, 2026-12-13)

Source: https://github.com/harbor-framework/harbor (the `laude-institute/harbor` URL redirects there).

- **Release:** v0.28.0 (2026-12-04), Apache-2.0, `pip install harbor`, Python ≥3.12. The last commit was on 2026-12-12.
- **Task format.** A task is `instruction.md`, `task.toml` (`schema_version = "1.4"`), `environment/` (Dockerfile or compose), an optional `solution/solve.sh` and `tests/test.sh`.
  - `task.toml` sections: `[task]`, a free-form `[metadata]`, `[verifier]` (`environment_mode = "separate"`, `network_mode`), `[agent]`, `[environment]`, optional `[[steps]]` and `artifacts`.
  - The reward goes to `/logs/verifier/reward.txt` or `reward.json`. The `oracle` agent runs `solve.sh` and `nop` does nothing, which gives us the admission base/oracle gates for free.
  - Michael Bench's exporter already writes schema 1.4 (`curriculum/harbor.py`, `SCHEMA_VERSION = "1.4"`). Me-bench metadata goes under `[metadata.mebench]`, which Harbor treats as free-form.
- **Agents.**
  - `BaseAgent` (`name`, `version`, `setup`, `run`), with `BaseInstalledAgent` preferred.
  - Built-ins include claude-code, codex, copilot-cli, copilot-sdk, openhands, aider, goose, gemini-cli, cursor-cli, opencode, mini-swe-agent, qwen-code, terminus-2, oracle and nop.
  - Custom agents: `-a module.path:Class` (or `import_path` in the job config).
  - Models: `-m provider/model` via LiteLLM, plus `--base-url` / `model_base_url` for OpenAI-compatible local servers.
- **Datasets.** About 88 adapter directories in `adapters/` and 80 datasets in `registry.json`. Harbor Hub is the default registry, and `harbor datasets list` shows what's available.
- **Jobs.**
  - `harbor run` (`-d/-t/-a/-m`, `--n-concurrent`, `--env docker|podman|apple_container|…`, `-c config.yaml`).
  - `JobConfig` (schema 2) and the `Job`/`Trial` Python API.
  - `TrialResult` records phase timings plus `AgentContext` (`n_input_tokens`, `n_cache_tokens`, `n_output_tokens`, `cost_usd`).
  - Trajectories are saved in ATIF format.
- **Extension points.**
  - `BaseJobPlugin` (`on_job_start`, `on_job_end`), passed with `--plugin module:Class`.
  - Trial hooks: `on_trial_started`, `on_environment_started`, `on_agent_started`, `on_agent_ended`, `on_verification_started`, `on_trial_ended` and `on_trial_cancelled`.
  - Custom environments, registries and metrics.
- **Overlap and threats.**
  - `harbor lint` does static task checks.
  - `harbor check` is an LLM rubric that covers behaviour in the description and tests, anti-cheating, and tests or solution in the image.
  - `harbor analyze` does trial analysis.
  - No PR-to-task mining was found.
  - Me-bench's distinct pieces remain mining, audit verdicts tied to receipts and successors, model/task/harness attribution, multi-factor meters, ROI and the delegation matrix.

Not verified: the exact env var names for endpoint auth, and the full on-disk `jobs/<name>/` layout.

## Module map

| Module | Lines | What it does | Decision | Me-bench destination |
|---|---:|---|---|---|
| `contracts/manifests.py` | 312 | JSON interchange (suite/target/condition manifests), validation | Extract (slim) | `mebench.contracts`: result/condition records; task side becomes Harbor `task.toml` + `[metadata.mebench]` |
| `contracts/historical_import.py` | 151 | Lossless import of pre-v1 results | Drop | Michael-profile migration script only (ME-012) |
| `curriculum/automation.py` | 285 | Audit/blind/adjudicate/attribution/panel prompts, strict verdict schemas, decision rules, calibration agreement | **Extract** (core) | `mebench.admit` (audit) + `mebench.attribution`; inputs also from `harbor check`/`analyze` |
| `curriculum/admit.py` | 37 | Admission record (oracle/base gates + model-gate requests) | Extract | `mebench.admit.receipt` |
| `curriculum/live.py` | 188 | Orchestrates audits/attribution through MXC | Extract, rewire | `mebench.admit` runner; models called via Inspect, not MXC |
| `curriculum/metrics.py` | 139 | Wilson CI, pass@k, pass^k, observed difficulty | **Extract** (as is) | `mebench.analysis.metrics` |
| `curriculum/mining/mine.py` + `Dockerfile` | 183 | Merged-PR → instance (base fails, reference passes) | **Extract**, generalise | `mebench.mine`; emit Harbor tasks; environment from SWE-rebench-V2/SWE-smith builders where they fit |
| `curriculum/harbor.py` | 318 | Export packages to Harbor 1.4; verify any Harbor task; oracle/base admission | Extract | `mebench.harbor` (export + admission via Harbor `oracle`/`nop`) |
| `curriculum/harbor_grade*.py` | 149 | Trusted verifier entry inside Harbor's separate sandbox | Extract | `mebench.harbor.verifier` template |
| `curriculum/anchors_provision.py` | 465 | Provisions public anchors through `harbor run` | Replace | Harbor datasets/registry (ME-008) |
| `curriculum/anchors_convert*.py`, `anchors_materialize.py`, `anchors_subset.py` | 1,724 | Convert Harbor/SWE-bench Pro anchors to native packages | Replace | Run public evals natively in Harbor; keep `anchors_subset.py` only if native transport needs it (profile) |
| `curriculum/harbor/` (exports) | data | 60+ exported Harbor tasks | Keep as data | Michael's private task store (profile), re-labelled with `[metadata.mebench]` |
| `engine_proof/proof.py` | 359 | MB-002 Inspect mock compatibility proof | Replace | Inspect itself (`runner: inspect`) |
| `cli/__main__.py`, `cli/worker.py` | 712 | MB-005 credential-free CLI + Inspect worker in Docker | Replace | `me-bench` CLI + Inspect/Harbor |
| `ledger_report/api.py` | 518 | Append-only ledger, retries, interrupted attempts, usage semantics, comparisons | **Extract** | `mebench.ledger` (results store, best-run-per-setup selection) |
| `replay_grader/api.py`, `owner.py`, `bootstrap.py`, `harness.py` | 494 | Docker grader with independent lifecycle owner | Replace | Harbor separate verifier sandbox (no network); keep independence checks as a test |
| `replay_grader/clauses.py`, `policy.py`, `ts_policy.py`, `specs.py` | 592 | Trusted clause evaluation, per-task grader specs | Extract `clauses.py`; rest profile | `mebench.grading.clauses` (rubric/clauses in verifiers); per-task specs stay with Michael's tasks |
| `replay_grader/final_diff.py` | 140 | Canonical final-state patch | Extract | `mebench.grading.diff` |
| `replay_grader/harbor_adapter.py`, `swebenchpro_adapter.py` | 185 | Verifier output → strict per-test rows | Extract (harbor), replace (swebenchpro) | `mebench.harbor.observe`; SWE-bench Pro via Harbor adapter |
| `replay_grader/calibrate.py` | 57 | Base must fail, reference must pass receipts | Replace | Harbor `oracle`/`nop` runs inside `mebench.admit` |
| `replay_grader/harnesses/*` | ~2,300 | Per-task answer-free harnesses | Keep as data | Michael's task store (inside each task's `tests/`) |
| `replay_trial/curriculum.py`, `api.py`, `validator.py`, `handoff.py` | 1,051 | Native MXC trial prep, frozen condition digest, collection | Profile + extract digest | `runner: native` plug-in for Michael; `validator.digest` → `mebench.conditions.digest` |
| `local_transport/*` | 1,028 | MXC sandbox transport, local provider slots, scans | Profile | `runner: native` plug-in (Michael's harness) |
| `native_transport/*` | 491 | Synthetic Docker broker, supervisor | Profile / drop | Superseded by Harbor environments for generic users |
| `tasks/packages.py`, `tasks/curriculum.py` | 712 | Package/calibration tools, agent-visible export filter | Extract (export filter, hashing) | `mebench.tasks` (content hashes, agent-visible file sets, `split` gate) |
| `tasks/*` (70 packages, hidden/, dependencies/) | data | Michael's tasks | Keep as data | Michael's private task store |
| `matrix/generate.py` | 985 | Condition-separated delegation targets, failure modes, energy, request metrics, cost (Copilot nano-AIU) | **Extract** (core) | `mebench.analysis.matrix` + `mebench.meters.usage`; nano-AIU → `price.mode: credits` |
| `matrix/pooled.py` | 112 | Pooled secondary routing view with tiers | Extract | `mebench.analysis.matrix` (established/provisional/insufficient tiers) |
| `scorecards/generate.py` | 1,083 | Per-model scorecards, CIs, throughput, anchor split | **Extract** | `mebench.report` (public evals separate, never pooled) |
| `executor/local_window_controller.py`, `remote_window_controller.py`, `controllers/remote_window_controller.py` | 1,524 | Sequential windows: quiescence, server trends (swap/memory), budgets, release | **Extract** (core ideas) | `mebench.run.window` (preflight, quiescence probes, stop guards) |
| `executor/controllers/mac_preflight.py` | 71 | Refuse if another model server / bench VM is resident; memory baseline | **Extract** | `mebench.run.preflight` (`hardware.exclusive`) |
| `executor/make_condition_*.py` (+ controllers copy) | 222 | Frozen condition JSON incl. sampling profiles and disclosures | Extract (schema), drop scripts | `setups.yaml` → frozen condition; `disclosures`, `sampling_profile`, `recipe` |
| `executor/controllers/mac_fit_sampler.py`, `mac_fit_report.py`, `mac_chain.py` | 257 | Memory fit gates (phys_footprint, wired, swap) and quant chain | Extract sampler; chain → recipe sweep | `mebench.meters.memory`; `mac_chain` logic → recipe sweep (ME-014) |
| `executor/controllers/context_depth_probe.py`, `concurrent_long.py` | 241 | Quality/speed vs prompt length; concurrent long sessions | **Extract** | `mebench.probes.context_depth` |
| `executor/controllers/decode_microbench.py`, `prefill_decode_evidence.py`, `concurrency_evidence.py` | 290 | Aggregate tok/s by concurrency; prefill/decode | Replace | GuideLLM (serving sweeps) / llama-bench; keep a thin importer |
| `executor/controllers/prompt_cache_evidence.py`, `cache_disk_sampler.py` | 111 | Prompt cache on/off and disk wear | Extract (optional probe) | `mebench.probes.prompt_cache` |
| `executor/controllers/twobox_evidence.py`, energy fields in `remote_window_controller.py` | ~120 | 1 Hz amdgpu hwmon power over ssh | **Extract** | `mebench.meters.energy` (`amdgpu-hwmon`); add nvml/powermetrics/rapl/smart-plug (ME-010) |
| `executor/controllers/identity_check.py`, `overrefusal_probe.py` | 70 | Greedy identity spot-check; XSTest-style over-refusal | Extract | `mebench.probes` (pre-run endpoint identity; optional over-refusal) |
| `executor/controllers/prove_harbor_containment.py` | 104 | Proves grader container constraints | Replace | Harbor verifier config + an ME-009 egress test |
| `executor/local_attribution_v15.py` | 25 | Cloud judges for local non-passes | Drop | Covered by `mebench.attribution` |
| `executor/run_mbr3m.py` (+ controllers copy) | 1,065 | Round-specific cohort runners | Drop | Generic `me-bench run` with budgets and screening/decision repeats |
| `executor/publish_*.py`, `controllers/publish_cloud_v3.py`, `finalize_supplemented.py` | 699 | Seal immutable archives per round | Extract (sealing idea), drop scripts | `mebench.ledger.seal` (content-hashed result bundles) |
| `executor/local_safety_*.py`, `controllers/local_safety_conc2*.py` | 420 | Dated per-window safety proofs (6 copies) | Drop | One `mebench.run.preflight` |
| `executor/*.sh`, `local_tasks_*.json`, disclosures | data | Window scripts and task lists | Drop / profile | Michael profile config |
| `scripts/smoke.sh` | — | Michael Bench smoke | Replace | `me-bench` smoke (`init && run --demo`) |

## Tests (`tests/projects/michael_bench/`)

| Test file | Follows module | Decision |
|---|---|---|
| `test_curriculum.py`, `test_curriculum_native.py`, `test_anchor_native.py` | curriculum, automation, anchors | Port audit/attribution/metrics cases to `me-bench/tests`; anchor cases replaced by Harbor |
| `test_ledger_report.py`, `test_manifests.py`, `test_historical_import.py` | ledger, contracts | Port ledger + slim manifest cases; drop historical import |
| `test_matrix.py`, `test_scorecards.py` | matrix, scorecards | Port (core of AC-ME-006/007/008) |
| `test_replay_grader.py`, `test_replay_trial.py`, `test_task_packages.py` | grader, native trial, packages | Port clauses/diff/package hashing; rest stays with the native plug-in |
| `test_local_transport.py`, `test_native_transport.py`, `test_local_inference.py` | MXC transport | Stay with Michael's native plug-in |
| `test_mac_preflight.py` | preflight | Port |
| `test_cli.py`, `test_engine_proof.py` | MB-005 CLI, Inspect proof | Drop (replaced) |

## Rebuilding Michael Bench as a profile (ME-012)

1. **Setups.** His cloud models via Copilot (`api: copilot`, `price.mode: credits` at $0.01 per credit), the standing Mac llama.cpp Qwen4 UD-Q3_K_XL and Halogen Flash-Next on both Strix boxes, plus trial recipes (MTPLX 3.0.0 Bare-Speed, Halogen Qwen4) and the disabled native Inkling, are all expressible in the v1 schema. The draft is in `michael.profile.yaml`, which the test suite validates.
2. **Tasks.** His `curriculum/harbor/` exports are already Harbor 1.4. Add `[metadata.mebench]` (work type from `metadata.family`, version from the `-vN` suffix, `split`) and move them to a private task store.
3. **Harness.** Wrap `local_transport/` + `replay_trial/` as a `runner: native` plug-in so his existing condition stays comparable. Optionally add a Harbor `copilot-cli` harness as a second condition.
4. **Decisions check.** Regenerate his scorecards and matrix from the sealed ledgers through `mebench.report` and diff the decisions against the current published ones.
5. **Retire.** Do this only after the diff is clean and the executor is idle.

## Open decisions

- **Name and package:** `me-bench` (directory and CLI) and `mebench` (Python import). Is that final for PyPI, and is `me-bench.dev` in the schema `$id` a placeholder?
- **License:** Apache-2.0 for the package. The code it derives from is Kerrigan MIT, so the MIT notice is kept in `NOTICE`.
- **Harbor plugin vs separate layer (accepted 2026-12-13).** A separate layer that calls Harbor through its public seams (task format, `-a module:Class` agents, `BaseJobPlugin` and trial hooks for meters and conditions, `JobConfig`). The miner and audits can also be offered upstream as a Harbor plugin or `harbor check` rubric. `harbor check` overlaps with our audit, so ME-004 should consume its output rather than duplicate it.
- **Python floor (accepted 2026-12-13):** Harbor needs ≥3.12. The skeleton allows ≥3.11 (no Harbor import yet). Raise it to 3.12 when ME-005 adds the Harbor dependency.
- **Repo:** the plan says to move Me-bench to its own repo when building starts. For now it lives in the top-level `me-bench/` directory, outside the repo's `tests/` CI path.
