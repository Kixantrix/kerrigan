# Me-bench

Self-hosted toolchain for choosing the best model setup for *your* work: your workloads, your harness, your code, your environment, local or cloud models, scored on quality, time, cost and energy so the answer is a return-on-investment decision.

Generalises [Michael Bench](../michael-bench/spec.md) from one developer to any person or company.

## Goal

A team that has just bought hardware (e.g. a DGX Station or Strix Halo boxes) or is choosing between cloud models can, in about a day of setup, build a private bench from its own work and get a defensible answer to: **which model + runtime + harness + hardware setup gives the best return for our work, and for which kinds of work?**

## Problem

- Public leaderboards rank models on other people's tasks, in other people's harnesses, on other people's hardware. They don't predict fit for a specific team.
- Hardware benchmarks (llama-bench, GuideLLM, MLPerf Client) measure speed but not whether the work gets done.
- Existing "bench from your repo" tools (ab-eval, codeprobe, the Databricks playbook) mine tasks and run agents, but they don't tell you whether a failure is the model, a broken task or a broken harness. They also don't join quality with time, cost and energy across cloud and local setups.
- Bad tasks are common (SWE-bench Pro V2 retired or repaired 480 of 731), so scores without task review are misleading.

## Users

- **Engineering leads / platform teams** deciding cloud vs local spend, which models to license, or whether new hardware pays off.
- **Individual developers** with local hardware who want their own "Michael Bench".
- **Consultants** running model-selection reviews for clients, on the client's machines.

## Scope

1. **Bring your own work.** Mine tasks from your repos' merged PRs and issues (base fails, real change passes), import task folders you author, and import selected public evals for comparison.
   - **Session mining.** Agent sessions (Copilot CLI/app, Claude Code, Codex, OpenHands logs) are a richer source than PRs:
     - they capture work that never becomes a PR: research, planning, debugging, ops, reviews, Q&A;
     - they carry the real prompts, clarifications and tool use;
     - they show the true mix of work (which work types, how often, at what context sizes).
   - Each session becomes:
     - (a) a verifiable task when it ends in an accepted diff or commit with tests, using the same mechanical gate as PRs;
     - (b) a rubric task, with checks distilled from the accepted outcome and the user's corrections, graded by a judge panel and disclosed as judge-graded;
     - (c) a replay-only trace for speed, cost and context profiling, with no grading.
   - Multi-turn sessions replay with a simulated user built from the transcript's own follow-ups.
   - **Workload weighting:** the session-derived mix weights the scorecard, ROI and delegation matrix toward the work the user actually does.
   - **Privacy gate:** before anything becomes a task, secrets and personal data are redacted, and the user approves each session or source.
2. **Bring your own harness.** Run the agents your team actually uses (Claude Code, Codex, Copilot CLI, OpenHands, Aider, custom) via Harbor's agent adapters, plus plain model calls via Inspect for non-agentic work.
3. **Bring your own models and hardware.** Cloud APIs and any OpenAI-compatible local server (llama.cpp, vLLM, SGLang, MLX/MTPLX, Halogen, Lucebox…), on the user's own machines.
4. **Trust layer.**
   - **Task admission review:** mechanical (base fails, oracle passes) plus a multi-model audit for contradictions, leaked answers, overspecification and untested requirements, with versioned task fixes.
   - **Failure attribution:** model vs task vs harness, with harness faults rerun and task faults excluded and disclosed.
5. **Multi-factor measurement.**
   - **Quality:** pass rate with confidence intervals and repeats.
   - **Time:** time to a verified result.
   - **Tokens and cost:** tokens, cost per passed task, and cached %.
   - **Speed:** input and output tok/s, and time to first token.
   - **Energy:** energy per passed task.
   - **Capacity:** concurrency sweeps and context-depth probes.
6. **Decision output.**
   - **Scorecard:** a best-run-per-setup scorecard.
   - **ROI view:** cost per passed task including amortised hardware and energy, against cloud alternatives, and a payback period for hardware.
   - **Delegation matrix:** which setup to use for which kind of work.
7. **Reproducibility.** Frozen run conditions and provenance hashes, so results can be rerun and audited.
8. **Safety for private code.** Runs entirely on the user's machines, no telemetry, sandboxed agents, generated code never runs on the host.
9. **Stretch: feed model optimization pipelines.** Once a user finds a model they like, Me-bench is the measuring stick for improving it:
   - **Recipe sweeps:** run the same bench across quantizations, sampling settings, draft heads, context and KV settings, and serving flags, and report the best recipe on the same quality/time/cost/energy axes. Michael Bench already did this by hand for Qwen4 builds and sampling profiles.
   - **Export to training:** export admitted tasks and their verifiers as RL environments (Harbor format, which RL trainers already consume), and attributed agent traces as SFT/preference data, e.g. for LoRA fine-tunes or calibration text for `halogen quant`.
   - **Eval-in-the-loop:** a stable API or CLI that an optimization pipeline can call to score each candidate checkpoint or recipe.
   - **Guardrail:** a held-out split that is never exported, so improvements are measured on tasks the model wasn't tuned on, with contamination checks.

## Non-goals

- A cloud-hosted SaaS or public leaderboard.
- Rebuilding what exists: Harbor (task format, agent adapters, public eval adapters), Inspect (non-agentic evals), SWE-rebench / SWE-smith builders (environment construction), GuideLLM (serving throughput), llama-bench (single-node speed).
- Running training or fine-tuning itself: Me-bench feeds and measures optimization pipelines (scope item 9), it doesn't replace them.
- Contrived difficulty benchmarks: tasks come from real work.
- Model serving or hardware provisioning (the user brings their servers).

## Acceptance criteria

| ID | Criterion | Level | Environment |
|---|---|---|---|
| AC-ME-001 | `me-bench init` on a fresh machine with Docker detects available harnesses, model endpoints and hardware meters, and writes a config the user can edit, in under 10 minutes. | e2e | cloud-linux |
| AC-ME-002 | `me-bench mine <repo>` produces Harbor-format tasks from merged PRs; every emitted task passes the mechanical admission check (base fails, oracle passes) or is rejected with a reason. | integration | cloud-linux |
| AC-ME-003 | The multi-model admission audit flags contradiction, leakage, overspecification and untested requirements on a seeded fixture set, and supports versioned successors that retire the predecessor with evidence. | integration | cloud-linux |
| AC-ME-004 | A run executes one task across ≥2 setups (a cloud model and a local OpenAI-compatible endpoint) through the same Harbor agent, grades in an isolated container, and records native usage, timings and the frozen condition. | integration | cloud-linux |
| AC-ME-005 | Every non-pass is attributed to model, task or harness with evidence; harness faults are rerun and task faults excluded, both disclosed in the report. | integration | cloud-linux |
| AC-ME-006 | The report shows, per setup: pass rate with Wilson CI, median time to verified result, input/output tok/s, cached %, cost per pass and energy per pass (n/a when unmeasured, never zero). | integration | cloud-linux |
| AC-ME-007 | Given hardware price, lifetime, utilisation and electricity rate, the ROI view computes amortised cost per passed task and payback versus the cheapest cloud setup at equal or better quality. | unit | cloud-linux |
| AC-ME-008 | The delegation matrix assigns each work type to a recommended setup with its tier (established / provisional / insufficient evidence). | unit | cloud-linux |
| AC-ME-009 | Public eval import runs at least one Harbor adapter (e.g. SWE-bench Pro subset) beside private tasks and reports it separately, never pooled. | integration | cloud-linux |
| AC-ME-010 | A local-hardware run on real hardware measures energy from an available meter (GPU hwmon, powermetrics, RAPL, NVML or smart plug) and reports its coverage. | scenario | local-attested-gpu-box |
| AC-ME-011 | Nothing leaves the user's machines except calls to model endpoints the user configured; verified by a network-egress test. | integration | cloud-linux |
| AC-ME-012 (stretch) | A recipe sweep across ≥2 variants of one model (e.g. two quantizations or sampling profiles) reports the best recipe on the standard axes; admitted tasks export as RL environments and attributed traces as SFT/preference data, with a held-out split that is never exported. | integration | cloud-linux |
| AC-ME-013 | Session mining imports a fixture set of agent session logs, redacts seeded secrets, and only uses sessions the user approved. It turns them into verifiable tasks, rubric tasks (disclosed as judge-graded) and replay traces, and produces a work-type mix that weights the scorecard. | integration | cloud-linux |

## Success metrics

- Time from `init` to first trustworthy scorecard on a team's own repo: ≤1 day.
- Share of failures attributed (not "unknown"): ≥90%.
- Michael Bench rebuilt on Me-bench gives the same decisions as today's results.
- 3–5 pilot teams make a real model or hardware decision with it.

## Open questions

- Product name.
- License: Apache-2.0 to match Harbor, Inspect and the competitors?
- Contribute the miner and audits upstream to Harbor as plugins, or ship as a separate layer?
- Business model: consulting and support around an open-source core?
