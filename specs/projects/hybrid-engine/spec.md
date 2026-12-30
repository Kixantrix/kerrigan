# Hybrid engine

A tuned fork of the best open MoE inference engine for the user's home cluster (two Strix Halo boxes, each with an iGPU and one Radeon AI PRO R9700). Our layer adds workload-derived expert placement across both GPUs in a box, a draft/MTP head tuned to the user's own sessions, agent-loop prefix caching and power-cap profiles.

User ask (Dec 29): "We have heterogeneous hardware to experiment with -- why can we not tune our own engine?" Approved: start the spec in parallel with the running engine bake-off. First model: Mistral 5 Nano. Next: "want to try the bigger mistral at quant" (Mistral 5 Flash, quantized).

Related: Michael Bench (measurement loop and standing rules, `specs/projects/michael-bench/plan.md`) and Me-bench (session mining, `specs/projects/me-bench/`), both on branch `kixantrix-michael-bench`.

## Goal

Serve Mistral 5 Nano on one Strix box (iGPU + R9700) at least **15% faster than the best published engine on the same hardware**, with no loss of correctness, measured on Michael Bench. If the margin isn't reached, drop the project and keep the published engine.

## Problem

- Published engines target one device class: Crucible (gfx1151 only), Radiance (gfx1201/gfx1151 kernels), Paiton (R9700 via vLLM). Only Lucebox is designed for R9700 + Strix, and its cluster mode needs 100 GbE RDMA, which we don't have.
- Nano's BF16 trunk (~9 GB) is read on every token. At the iGPU's ~256 GB/s that alone caps decode near 28 tok/s; at the R9700's ~640 GB/s it is ~14 ms/token. Where each tensor lives decides the speed.
- Expert routing is skewed by workload. Placement and drafting tuned on generic text leave speed on the table for the user's actual work (coding agents, long agent loops, verbose reasoning; ~134K output tokens per AA task).

## Users

The user, their agents (Copilot CLI BYOK, Clanker) and Michael Bench windows, via an OpenAI-compatible endpoint on the home boxes.

## Scope

Phase 1: Nano on one box (ai-02 proposed; see Open decisions).

1. **Base engine.** Fork the bake-off winner at a pinned commit. Upstream behaviour stays reachable with our layer switched off.
2. **Routing profiler.** Records per-layer expert selection while replaying the user's workload (Michael Bench tune tasks and Copilot session traces that `me-bench` already mines) and writes a routing-stats file.
3. **Placement planner.** From routing stats and per-device memory budgets, decides what lives on the R9700 (trunk, KV, hot experts) and what lives on the iGPU, and predicts per-token time from a bandwidth model.
4. **Hybrid execution.** One model spread across the iGPU and R9700 of one box (Michael Bench option B), following the planner's placement.
5. **Router bias (lossy, optional).** Bias routing toward resident experts. It changes outputs, so it is gated on quality, not exactness.
6. **Tuned draft/MTP head.** Fine-tune Nano's native MTP head (depth 3) or a small drafter on the user's sessions. On by default (standing rule).
7. **Agent-loop prefix cache.** Reuse KV across turns of the same agent loop and across sessions sharing a system prompt/tool schema.
8. **Power-cap profiles.** Named profiles (for example `quiet`, `balanced`, `max`) applied at runtime and restored afterwards, with energy per task measured.
9. **Serving.** OpenAI-compatible `/v1/chat/completions` (streaming, tool calls) and `/health`, so Michael Bench and Copilot CLI BYOK run unchanged.

Phase 2 (after phase 1 passes its gates): Mistral 5 Flash, 2-bit quantized (144–158 GB), split across both boxes over the USB4 link. A link feasibility check comes first.

## Non-goals

- Writing an engine from scratch or new attention/GEMM kernels beyond what placement needs.
- Kernel, GTT, GRUB or BIOS changes (the user decides those).
- Host ROCm installation; the engine runs in containers.
- Two co-resident models on one GPU (one model per GPU).
- Grading on the home boxes (grading runs on the Mac only).
- Training or modifying the base model's weights other than the draft/MTP head.
- Upstreaming, packaging for other users, or other hardware. (Me-bench may consume results later.)
- Replacing a host's standing model. That stays the user's or home-lab session's call.

## Acceptance criteria

Phase 1 (Nano, one box):

- **AC-HE-001 Baseline frozen.** The bake-off winner, its commit, container image digest, weights hash, launch config and its Michael Bench tune numbers on the target box are recorded as the baseline. Our fork with every feature off matches that baseline to within noise (±3% decode tok/s).
- **AC-HE-002 Exactness.** At T=0 on the fixed exactness prompt set, the fork's output is token-identical to the unmodified base engine with each lossless feature (placement, hybrid execution, draft/MTP, prefix cache, power profile) on, alone and all together.
- **AC-HE-003 Routing profile.** The profiler turns a fixed replay set into a deterministic routing-stats file (same input → same file). Inputs come from the approved, redacted me-bench session set, and the Michael Bench scored tasks are held out.
- **AC-HE-004 Placement plan.** For the measured budgets, the planner produces a placement that fits the R9700 with ≥2 GiB headroom and the iGPU within its GTT budget, reports the predicted hot-expert hit rate on held-out traces, and predicts decode time within 20% of measurement.
- **AC-HE-005 Hybrid serving.** The engine serves Nano across the iGPU and R9700 on one box with no other model resident on either GPU, survives a 4-session concurrent tune run at 256K context each, and passes the server smoke.
- **AC-HE-006 Draft/MTP head.** The tuned head's acceptance rate on held-out sessions beats the native head's, and end-to-end decode is faster. Outputs remain exact (AC-HE-002).
- **AC-HE-007 Prefix cache.** On a replayed multi-turn agent loop, cached turns cut time to first token by ≥50% versus cache off, with identical outputs.
- **AC-HE-008 Power profiles.** Each profile applies and restores cleanly, and the report gives tok/s and energy per passed task for each.
- **AC-HE-009 Router bias quality.** If router bias is used, Michael Bench tune pass rate with bias is not lower than without (same tasks, same seeds), with the comparison disclosed as lossy. Otherwise router bias stays off.
- **AC-HE-010 Performance gate.** In Michael Bench tune mode, on the same box, the full hybrid configuration beats the best published engine's best configuration by ≥15% on decode tok/s and on median time to verified completion, with no pass-rate loss. A Michael Bench confirm run (full 26) follows only for a publishable row. Missing the margin records a drop decision in `plan.md`.
- **AC-HE-011 Standing state.** Every window restores the host's standing model and service, confirmed by `/health` and model id after the window; any ai-01 outage is announced before it starts.

Phase 2 (Flash, two boxes), not started until AC-HE-010 passes:

- **AC-HE-012 Link feasibility.** A link microbenchmark (per-message latency and throughput for hidden-state-sized messages over thunderbolt0+1) and the planner's cost model predict Flash decode tok/s for a layer (pipeline) split versus an expert-parallel split. Go only if the prediction meets a threshold the user sets.
- **AC-HE-013 Flash split serving.** Flash 2-bit serves across both boxes, passes the server smoke and exactness against the same quantized weights on one reference engine, and is measured in tune mode.

## Gates and kill criteria

- **Exactness** (AC-HE-002): lossless features must keep greedy token identity at T=0. A feature that can't is either fixed or reclassified as lossy and quality-gated.
- **Margin** (AC-HE-010): below 15% over the best published engine → drop. Don't maintain a fork for a small gain.
- **Upstream catch-up:** if a published engine ships equivalent placement for R9700 + Strix with comparable speed, stop and adopt it.

## Open decisions

See `plan.md` → Open decisions.
