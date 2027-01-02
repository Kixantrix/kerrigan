# Me-bench

Self-hosted evals that pick the best model setup for **your** work: your harness, your code, your hardware, local or cloud models. Results are scored on quality, time, cost and energy so the answer is a return-on-investment decision.

Status: ME-002 to ME-011 and ME-015: skeleton, PR miner, admission review, runner (Harbor, Inspect, rubric), attribution, meters (usage and energy), report with ROI and delegation matrix, public evals, egress guard, session miner, and Copilot judges. Spec: [`specs/projects/me-bench/`](../specs/projects/me-bench/spec.md). Michael Bench is the reference implementation; [`inventory.md`](../specs/projects/me-bench/inventory.md) maps its modules to Me-bench.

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
| `me-bench attribute results/<run> --setups setups.yaml --tasks tasks/` | Labels every non-pass as model, task or harness, writing a receipt for each. |
| `me-bench report results/<run> [--setups setups.yaml] [--mix mix.json]` | Scorecard per setup and condition (Markdown + JSON). With `--setups` it adds the ROI view and the delegation matrix; with `--mix` it weights by your work mix. |
| `me-bench public import DATASET@VERSION --store tasks/ --limit N` | Imports a stable subset of a Harbor registry dataset as public-eval tasks, reported separately. |
| `me-bench --egress-log FILE [--egress-enforce] <command>` and `me-bench egress check FILE --setups setups.yaml` | Logs (or blocks) every host a command and its Python subprocesses contact, then checks the log against the configured endpoints. |
| `me-bench sessions list --summary [--exclude ID]` | Aggregate-only dry run: counts by month, class, work type and redaction kind, plus parse errors. No previews. |
| `me-bench sessions list --image-attachments [--exclude-prefix P]` | Aggregate-only: sessions with image attachments and image counts per repo and month, plus attachment-type counts. Images are detected from attachment metadata (type, MIME type, file extension) and never read. Always skips `a45ee9a4*` and `aedc6f27*` session dirs without opening them. |
| `me-bench judges probe --setups setups.yaml` | One real call per judge to check it answers with no tools. This uses quota. |
| `me-bench sessions list\|approve\|mine` | Mines your agent sessions (explicit sources, redaction, approval). |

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

## Failure attribution (`me-bench attribute`)

Every final non-pass gets a hashed receipt in `attributions.jsonl`.

- **Deterministic rules decide first:**
  - infrastructure or harness errors → harness;
  - every model request failed → harness;
  - agent budget timeout → model.
- **Judge panel for the rest:** the attributors in the profile's `attribution` section see the instruction, admission findings, verifier output, trajectory tail, meters and other setups' outcomes on the same task. A cause counts only if at least two families agree with confidence ≥0.7; otherwise it's `unresolved`.
- **Harness and unresolved** non-passes are rerun once when you resume the run with the same `--run-id`.
- **Task faults** exclude the task for every setup.
- The report shows per-cause counts, attribution coverage and disclosures.

## Public evals (ME-008)

`me-bench public import swebench-pro@1.0 --store tasks/ --limit 20` runs `harbor download` (export mode). It picks a stable, hash-ordered subset and copies it into your task store.

- **Labelling:** `[metadata.mebench]` is appended to each copy with `source = "public-eval"`, `privacy = "public"` and `split = "held-out"`. The upstream task files are otherwise untouched, and tasks with an inline `metadata` table are rejected.
- **Offline import:** `--from DIR` imports an already-downloaded dataset without network access.
- **Running:** public tasks run without a me-bench admission receipt, since they are reviewed upstream, and the run discloses that. They appear only in the report's own "Public evals" section and in no work-type, weighting or delegation table.

## Egress (ME-009)

`--egress-log FILE` records every name lookup and connection by me-bench and its Python subprocesses, using CPython audit hooks. Subprocesses such as Harbor, Inspect and agents' Python tools pick this up through a generated `sitecustomize`.

- **Enforcement:** `--egress-enforce` also blocks any non-loopback host that isn't one of the profile's endpoint or hardware hosts, or an `--egress-allow` host. A blocked host is stopped at the lookup, so no packet leaves.
- **Checking:** `me-bench egress check FILE --setups setups.yaml` lists the hosts that were contacted and exits 1 on any unexpected host.
- **Not covered:**
  - non-Python subprocesses (git, docker, node);
  - traffic inside agent containers, which Harbor's container network policy governs;
  - image builds, which are the disclosed build-time exception.

## Rubric tasks

Rubric tasks come from session mining.

- **Answering:** every setup except `native` ones answers them with a plain call to its own endpoint, through the metering proxy. Multi-turn tasks replay the simulated user. This is disclosed: the answer is not produced through the setup's agent harness.
- **Grading:** the judges in the profile's `rubric` section grade each answer against the rubric criteria.
  - Judges must span at least `min_families` families, and none may share the setup's family.
  - A criterion counts as met only when a strict majority of judges say so; a split panel means not met.
  - A trial passes when every criterion is met. Its reward is the fraction of criteria met.
- **Reporting:** results get their own report section ("Judge-graded rubric tasks") and are never pooled with test-graded tasks. Transcripts are kept in `results/<run>/rubric/`.

## Copilot as a judge

Setups on an `api: copilot` endpoint can be auditors, attributors and rubric judges.

- **How it calls Copilot:** it runs the Copilot CLI in non-interactive mode from an empty temporary directory:

  ```
  copilot -p <prompt> -s --model <id> --available-tools= --no-ask-user --no-custom-instructions --disable-builtin-mcps --stream=off --no-auto-update --log-level=none --sync-session=off
  ```

  Set `cli` on the endpoint to use another executable.
- **Rate limits:** rate-limit errors feed the shared judge pacing (429 backoff, then defer).
- **No tools:** an empty `--available-tools=` isn't documented as "no tools", so run `me-bench judges probe` once per CLI version.

## Energy (ME-010)

`hardware[].energy_meter` chooses a sampler that runs for each trial window on that machine:

- `amdgpu-hwmon`: GPU package; over ssh for remote boxes; Michael Bench's sampler.
- `nvml`: GPUs.
- `rapl`: CPU package; an energy counter, so counter wraps are skipped.
- `powermetrics`: macOS SoC power; needs passwordless `sudo`.
- `smart-plug`: an HTTP JSON reading, using `device` as the URL plus `json_path`; whole-machine wall power.

Energy is integrated over the window. The report shows energy per pass with its scope and coverage. A missing meter, a failed meter, or partial measurement makes energy n/a with the reason.

## ROI and delegation (ME-011)

`me-bench report --setups setups.yaml` adds two sections.

- **ROI**, for setups with `price: {mode: hardware}` on hardware with `economics`:
  - **Cost per pass** = (amortised hardware for the busy hours + metered energy × electricity rate) ÷ passes. Amortisation = purchase ÷ (lifetime years × 8,760 h × utilisation).
  - **Payback** is measured against the cheapest cloud setup with an equal or better pass rate. The monthly saving is the saving per pass times the passes the box can do per month.
- **Delegation matrix**, per work type: the recommended setup is the cheapest among setups statistically tied for the best pass rate (by Wilson interval). Its tier is:
  - `insufficient`: fewer than 5 trials;
  - `established`: at least 10 trials, and its Wilson lower bound beats every other setup;
  - `provisional`: otherwise.

## Judge pacing

All judge calls (admission auditors and attribution) share one limiter per profile.

- Calls run one at a time, at least `judges.min_spacing_s` apart (default 30 s).
- On HTTP 429 they back off for `judges.backoff_s` (default 120/300/600/900 s; a longer `Retry-After` wins).
- If the backoff runs out, the remaining judge work is deferred: admission stays provisional and attribution writes no receipt. Re-running the command picks up where it stopped.

## Session mining (`me-bench sessions`)

Sources are always given explicitly:

- `--copilot` is a Copilot `session-state` directory, with `events.jsonl` and `workspace.yaml` per session.
- `--store` is the Copilot session-store database, opened read-only.
- `--claude` is a Claude Code `projects` directory.

Me-bench never reads a default location.

1. **`sessions list`** is a dry run. It shows redacted previews, each session's likely class and work type, and its approval state. It writes nothing.
2. **`sessions approve KEY… --approvals approvals.json`** approves sessions (or whole sources with `--source`). `--reject` turns approvals down. `--redact-term` adds extra terms to redact, such as names or an employer.
3. **`sessions mine --approvals approvals.json --out DIR`** processes approved sessions only.

- `--episodes` splits each session into one episode per new request. A new request is a human or agent-delegated message that isn't a correction, an acknowledgement, an answer, an autopilot continuation or mid-turn steering. A commit also closes the current episode. Episodes are then classified separately, and approving a session approves all of its episodes.
- `--app-db ~/.copilot/data.db` adds GitHub Copilot app metadata: model and token/credit totals only, no content. Local app sessions have their transcripts in `session-state/<id>/events.jsonl`, while remote ones keep them on their host.
- `--summary` shows counts by origin (human or agent-delegated).

Every output is built from the redacted session. Redaction covers:

- secrets: GitHub, OpenAI and Anthropic tokens, AWS keys, Google and Slack tokens, private keys, JWTs, bearer tokens, URL passwords and `key=value` secrets;
- personal data: emails, phone numbers, non-loopback IPs, home-directory user names, and the extra terms.

Each approved session is classified:

- **verifiable:** an accepted commit that changes tests and source. It goes through the PR miner and the mechanical gate into `DIR/tasks/`, and is rejected if the change itself contains a secret.
- **rubric:** an accepted outcome without tests. `DIR/rubric/<task>/rubric.json` holds criteria from the request, the user's corrections and the accepted outcome. These tasks are judge-graded and disclosed as such. The runner skips them until the rubric runner exists.
- **replay:** anything else. `DIR/replays/*.json` holds a profile for speed, cost and context, and is never graded.

Multi-turn sessions keep `user/script.json` and `user/persona.md`. These carry the transcript's own follow-ups, for a simulated user such as Harbor's `--user-persona-path`.

`DIR/mix.json` holds the work-type mix of the approved sessions, and `me-bench report --mix DIR/mix.json` adds a pass rate weighted by that mix.

The Copilot CLI log format is unversioned (github/copilot-cli#3551), so the parser reads unconfirmed fields defensively. Tests use only synthetic logs.

## Known limitations (v1)

- **Verifier mode:** mined tasks verify in the agent's environment (`environment_mode = "shared"`), because the whole repo is the artifact. A separate verifier sandbox needs an artifact design.
- **Network at build time:** `RUN` steps that install packages use the network when the image is built. This is the one disclosed exception to "only configured model endpoints are contacted" (AC-ME-011).
- **Copilot judges:** Copilot CLI judge calls are tested against a fake CLI only. Check the real CLI with `me-bench judges probe` before relying on it.
- **Rubric tasks:** these are answered by a plain model call, not through the setup's agent harness, and the report says so.
- **Sequential trials:** trials run one at a time. `concurrency` is recorded, but concurrency sweeps come later.
- **Energy:** meter scopes differ (GPU only, CPU package, SoC or wall), so the report shows each scope. Rows measured with different scopes aren't comparable.
- **Metering proxy in Docker:** with `--env docker`, the proxy binds to the container-reachable host interface only: loopback behind the Docker Desktop/Colima host gateway on macOS, the bridge gateway on Linux. Every trial's proxy needs its own random path token. Binding to `0.0.0.0` needs the explicit `--meter-bind-all` flag and is disclosed in `run.json`. `--no-meter` turns the proxy off.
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
