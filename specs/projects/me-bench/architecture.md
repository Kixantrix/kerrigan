# Me-bench architecture

## Overview

A thin, opinionated layer over existing open tools. Me-bench owns the parts no existing tool does (task review, attribution, multi-factor measurement, ROI and delegation output, provenance) and delegates the rest.

```mermaid
flowchart LR
  subgraph Inputs
    R[Your repos / PRs] --> M[Miner]
    A[Authored tasks] --> T
    P[Public evals<br/>Harbor adapters] --> T
  end
  M --> Q[Admission review<br/>mechanical + multi-model audit]
  Q --> T[(Task store<br/>Harbor format, versioned)]
  T --> X[Runner<br/>Harbor agents / Inspect]
  S[Setups: model x runtime x harness x hardware] --> X
  X --> G[Isolated grader]
  X --> MET[Meters<br/>usage, timings, energy, memory]
  G --> AT[Failure attribution]
  MET --> AN[Analysis]
  AT --> AN
  AN --> O[Scorecard · ROI · Delegation matrix]
```

## Components & interfaces

| Component | Owns / reuses | Interface |
|---|---|---|
| **Miner** | Owns PR → task selection and hidden-test extraction. Reuses the SWE-rebench-V2 builder or SWE-smith for Docker environment construction where they fit. | `me-bench mine <repo> --since … --max N` → Harbor task directories |
| **Admission review** | **Owns** the mechanical check (base fails, oracle passes, flake repeats) and the multi-model audit (blind solve + auditors), versioned successors and retirement evidence. | `me-bench admit <task>` → admission receipt (JSON, hashed) |
| **Task store** | Harbor task format, plus Me-bench metadata: work type, provenance, version, admission receipt. | Files in a repo; content-hashed |
| **Setups** | Owns the declarative setup spec (model, endpoint, runtime, sampling, harness, hardware, price inputs). | `setups.yaml` |
| **Runner** | Reuses **Harbor** (~60 agent adapters, ~70 eval adapters, Docker sandbox) for agentic tasks and **Inspect** for non-agentic ones. Me-bench adds the frozen condition, preflight (one server per box, memory headroom) and budgets. | Harbor job API / CLI; Inspect eval API |
| **Grader** | Reuses Harbor's verifier containers. Owns independence: no network, read-only candidate, resource limits. | Grader report JSON |
| **Meters** | Owns the collectors: native usage and timings from the server; energy from GPU hwmon, macOS powermetrics, Intel/AMD RAPL, NVIDIA NVML or a smart plug; memory and swap. Reuses **GuideLLM** for serving-throughput sweeps and **llama-bench** for single-node speed. | Per-request records with coverage flags |
| **Attribution** | **Owns** the judge panel (cross-family models) and deterministic resolution receipts. Harbor's `quality_checker` and trace analysis are inputs. | Attribution receipt per non-pass |
| **Analysis & reports** | **Owns** the scorecard (Wilson CIs, best run per setup), ROI model, delegation matrix with tiers, concurrency and context-depth sections. | `me-bench report` → Markdown + JSON |

## Tradeoffs

- **Layer over Harbor rather than fork it:** we get Harbor's agent and eval coverage for free and stay compatible with it. The risk is that Harbor adds mining or audits itself; the mitigation is to offer our miner and audits upstream as plugins.
- **LLM judges for audits and attribution** cost money and can be wrong, so deterministic evidence always wins and panels are advisory, as in Michael Bench.
- **Energy coverage varies by platform,** so it's reported as "n/a" with coverage rather than estimated.
- **Private tasks reduce, but don't remove, contamination** risk; a leakage audit flags tasks whose answers are publicly visible.
- **Repeats improve confidence but multiply cost,** so the default is 1 repeat for screening and 3 for decisions, with budget caps.

## Security & privacy notes

- Runs entirely on the user's machines; no telemetry; only user-configured model endpoints are contacted.
- Agents run in sandboxed containers without host credentials; generated code never runs on the host.
- Task stores and prompt caches contain private source: documented as sensitive, never uploaded.
- API keys come from the environment or a secrets file and are never written to results.
- Grading containers have no network.
