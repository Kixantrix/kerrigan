# Me-bench

Self-hosted evals that pick the best model setup for **your** work: your harness, your code, your hardware, local or cloud models. Results are scored on quality, time, cost and energy so the answer is a return-on-investment decision.

Status: skeleton (ME-002). Spec: [`specs/projects/me-bench/`](../specs/projects/me-bench/spec.md). Michael Bench is the reference implementation; [`inventory.md`](../specs/projects/me-bench/inventory.md) maps its modules to Me-bench.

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
| `me-bench mine` / `admit` / `run` / `report` | Stubs (ME-003, ME-004, ME-005, ME-007/ME-011). Exit code 2. |

## Profiles (`setups.yaml`)

A profile is one person's or team's bench: `hardware` (with optional economics and energy meter), `endpoints` (cloud APIs, Copilot or OpenAI-compatible local servers with their runtime), `harnesses` (Harbor agents, Inspect, or a native adapter) and `setups` (model × endpoint × harness × recipe × sampling × limits × price). Schema: [`src/mebench/schemas/setups.schema.json`](src/mebench/schemas/setups.schema.json). Examples: [a team profile](src/mebench/examples/setups.example.yaml) and [Michael's profile](src/mebench/examples/michael.profile.yaml).

- Secrets are never stored: only `api_key_env` names, and `${VAR}` references in `agent_env`.
- A missing price or meter is reported as n/a, never zero.
- `recipe` (weights, quant, draft head, KV, serving flags) is first-class, so setups that share a `base_model` form a recipe sweep.

Tasks are plain Harbor tasks with Me-bench metadata under `[metadata.mebench]` in `task.toml` ([schema](src/mebench/schemas/task-metadata.schema.json)), including a `split` label; `held-out` tasks are never exported as training data.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE) (code derived from Kerrigan's Michael Bench, MIT).
