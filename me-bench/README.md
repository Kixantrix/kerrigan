# Me-bench

Self-hosted evals that pick the best model setup for **your** work: your harness, your code, your hardware, local or cloud models. Results are scored on quality, time, cost and energy so the answer is a return-on-investment decision.

Status: ME-002 skeleton, ME-003 miner and ME-004 admission review. Spec: [`specs/projects/me-bench/`](../specs/projects/me-bench/spec.md). Michael Bench is the reference implementation; [`inventory.md`](../specs/projects/me-bench/inventory.md) maps its modules to Me-bench.

## Install and test

```sh
cd me-bench
uv run --offline pytest        # after one online `uv sync`; no network, Docker or models needed
# or, with pyyaml, jsonschema and pytest installed:
PYTHONPATH=src python -m pytest
```

## CLI

| Command | Status |
|---|---|
| `me-bench init [setups.yaml]` | Writes an editable example profile (environment detection: later). |
| `me-bench validate [setups.yaml]` | Validates a profile against the schema and semantic checks. |
| `me-bench mine REPO --out tasks/` | Mines Harbor-format tasks from merged PRs and runs the mechanical gate. |
| `me-bench admit tasks/ --setups setups.yaml` | Admission review; writes a hashed receipt per task. |
| `me-bench run` / `report` | Stubs (ME-005, ME-007/ME-011). Exit code 2. |

## Mining (`me-bench mine`)

Each merged PR (squash `Title (#N)` or `Merge pull request #N`) with first parent `base` becomes a Harbor task (`task.toml` schema 1.4):

- `instruction.md` comes from the PR title and body. `--prs prs.json` (from `gh pr list --state merged --json number,title,body`) overrides the commit text.
- `environment/` holds the base tree vendored as `repo.tar.gz`, plus a Dockerfile from a builder:
  - `python` (default) detects requirements and the project, and installs pytest.
  - `image` takes `--image` plus optional `--setup` steps.
  - `dockerfile` uses the repo's own Dockerfile.
  - `swe-rebench` takes a SWE-rebench-V2 `install_config` via `--install-config`.
- `solution/solution.patch` is the non-test diff (the oracle). `tests/files/` holds the PR's test files, hidden from the agent and overlaid by `tests/test.sh`.
- `[metadata.mebench]` records the work type (from the title), the split (stable hash; `--held-out` fraction) and provenance.
- **Mechanical gate:** Harbor's `nop` agent must fail and the `oracle` must pass `--flake-repeats` times.
- **Rejections are recorded with a reason in `mining-report.json`:** `no_test_change`, `no_source_change`, `too_large`, `tests_deleted_only`, `environment_unbuildable`, `base_passes`, `oracle_fails` and `flaky`.
- **Environment failures** are reported as errors, never as task verdicts.

`--executor harbor` (default) runs the gate through `harbor run` in containers. `--executor host-unsafe` runs the scripts directly on this machine for trusted fixtures only.

## Admission (`me-bench admit`)

Evidence is applied in this order:

1. **Mechanical gate:** reused from the miner's receipt when the task is unchanged.
2. **Deterministic leakage checks** (hidden tests visible in the image, `COPY tests/solution`, oracle lines in the instruction) and `harbor lint`.
3. **`harbor check`:** the LLM rubric, mapped onto finding kinds.
4. **Model auditors** (`admission.auditors` in the profile, at least two families): contradiction, leakage, overspecified test, untested requirement.
5. **Blind-solve adjudication** when results are supplied (the runner is ME-005).

Leakage and contradiction reject a task. Overspecified tests and untested requirements admit it with findings. Too few families leaves it provisional.

Receipts (`mebench-admission.json`) are content-hashed and cached. A task whose `predecessor` names an earlier version retires that version, with evidence, once it is admitted.

## Profiles (`setups.yaml`)

A profile is one person's or team's bench: `hardware` (with optional economics and energy meter), `endpoints` (cloud APIs, Copilot or OpenAI-compatible local servers with their runtime), `harnesses` (Harbor agents, Inspect, or a native adapter) and `setups` (model × endpoint × harness × recipe × sampling × limits × price). Schema: [`src/mebench/schemas/setups.schema.json`](src/mebench/schemas/setups.schema.json). Examples: [a team profile](src/mebench/examples/setups.example.yaml) and [Michael's profile](src/mebench/examples/michael.profile.yaml).

- Secrets are never stored: only `api_key_env` names, and `${VAR}` references in `agent_env`.
- A missing price or meter is reported as n/a, never zero.
- `recipe` (weights, quant, draft head, KV, serving flags) is first-class, so setups that share a `base_model` form a recipe sweep.

Tasks are plain Harbor tasks with Me-bench metadata under `[metadata.mebench]` in `task.toml` ([schema](src/mebench/schemas/task-metadata.schema.json)), including a `split` label; `held-out` tasks are never exported as training data.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE) (code derived from Kerrigan's Michael Bench, MIT).
