# Me-bench

Self-hosted evals that pick the best model setup for **your** work: your harness, your code, your hardware, local or cloud models. Results are scored on quality, time, cost and energy so the answer is a return-on-investment decision.

Status: ME-002 to ME-005 and ME-007: skeleton, miner, admission review, runner, meters and report. Spec: [`specs/projects/me-bench/`](../specs/projects/me-bench/spec.md). Michael Bench is the reference implementation; [`inventory.md`](../specs/projects/me-bench/inventory.md) maps its modules to Me-bench.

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
| `me-bench run tasks/ --setups setups.yaml` | Runs admitted tasks across setups (preflight, frozen conditions, budget, meters). |
| `me-bench report results/<run>` | Scorecard per setup and condition (Markdown + JSON). |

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

## Running (`me-bench run`)

- **What runs:** admitted Harbor tasks × enabled setups × repeats.
  - Repeats default to `budgets.screening_repeats`; `--decision` uses `decision_repeats`.
  - Setups with `runner: harbor` call `harbor run` with the setup's agent, model, `--base-url`, `--api-format` and `--effort`.
  - Setups with `runner: inspect` call `inspect eval` on Inspect task directories (`kind = "inspect"`), one trial per sample and epoch.
  - `runner: native` (Michael Bench's transport) is skipped until ME-012.
- **Frozen conditions:** each setup's resolved model, recipe, sampling, limits, endpoint, harness, hardware, disclosures, task hashes and tool versions are hashed. Rows with different condition hashes are never pooled.
- **Preflight:** for local endpoints on `exclusive` hardware, the endpoint must answer and no other model server may be resident (`ps`/`lsof` locally, `ssh … ps` for remote boxes). A refused setup is skipped and disclosed.
- **Budget:**
  - Per-token setups are estimated up front; the run is refused if the estimate exceeds `max_cost_usd` (also `--max-cost-usd`).
  - No new trials start once actual spend reaches the cap.
  - Credits and hardware-priced setups can't be estimated up front and are disclosed as such.
- **Faults:** errored trials (harness or infrastructure) are retried once, and both attempts are kept.
- **Resume:** re-running with the same `--run-id` skips finished trials.
- **Output:** results go to `results/<run-id>/run.json` and `trials.jsonl`.

## Meters and report

- **Metering proxy:** a transparent proxy sits in front of each endpoint, one per trial. It forwards requests unchanged and records per request: usage (input, output and cached tokens), time to first token, and server `timings` (llama.cpp style) for prefill/decode tok/s. Without server timings, decode tok/s falls back to stream timing; otherwise it's n/a.
- **Report:** per setup and condition, it shows:
  - pass rate with a Wilson 95% CI;
  - errors excluded from the pass rate and disclosed;
  - median time to a verified result;
  - input/output tok/s, time to first token and cached %;
  - cost per pass (all attempts' cost ÷ passes);
  - energy per pass.
- **Unmeasured values** are shown as `n/a (reason)`, never zero.
- **Sections:** public-eval tasks get their own section and are never pooled. There is a work-type breakdown, plus the conditions and disclosures.

## Known limitations (v1)

- **Verifier mode:** mined tasks verify in the agent's environment (`environment_mode = "shared"`), because the whole repo is the artifact. A separate verifier sandbox needs an artifact design.
- **Network at build time:** `RUN` steps that install packages use the network when the image is built. This is the one disclosed exception to "only configured model endpoints are contacted" (AC-ME-011).
- **Copilot auditors:** Copilot can't act as an admission auditor yet (no OpenAI-compatible API). Use an OpenAI-compatible endpoint or a LiteLLM proxy.
- **Sequential trials:** trials run one at a time. `concurrency` is recorded, but concurrency sweeps come later.
- **Energy and hardware cost:** energy per pass is n/a until ME-010, and hardware-priced cost per pass is n/a until the ROI view (ME-011).
- **Metering proxy in Docker:** agents in Docker reach the proxy through `--meter-bind 0.0.0.0 --meter-advertise host.docker.internal`, which exposes the proxy on the host's network while a trial runs. `--no-meter` disables the proxy.
- **Inspect tasks** aren't admission-reviewed (no oracle), and the report labels them that way.
- **`--executor host-unsafe`** runs repository code on the host, so use it for trusted fixtures only.

## CI

`.github/workflows/me-bench.yml` runs two jobs:

- **Offline tests:** the unit tests, with no network, Docker or models.
- **Docker integration** on ubuntu-latest (`tests/integration/harbor_fixture.py`):
  - it mines the fixture repo through real `harbor run -a nop/oracle` containers;
  - it admits the tasks with `harbor lint`;
  - it runs `harbor check` when an `ANTHROPIC_API_KEY` secret is configured.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE) (code derived from Kerrigan's Michael Bench, MIT).
