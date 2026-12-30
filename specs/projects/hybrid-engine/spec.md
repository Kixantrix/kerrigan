# Hybrid engine

An experimental, tuned fork of the best open MoE inference engine for the user's home cluster (two Strix Halo boxes, each with an iGPU and one Radeon AI PRO R9700). Our layer adds workload-derived expert placement across both GPUs in a box, a draft/MTP head tuned to the user's own sessions, agent-loop prefix caching and power-cap profiles.

User ask (Dec 29): "We have heterogeneous hardware to experiment with -- why can we not tune our own engine?" Approved: start the spec in parallel with the running engine bake-off. First model: Mistral 5 Nano. Next: "want to try the bigger mistral at quant" (Mistral 5 Flash, quantized).

Related: Michael Bench (measurement loop and standing rules, `specs/projects/michael-bench/plan.md`) and Me-bench (session mining, `specs/projects/me-bench/`), both on branch `kixantrix-michael-bench`.

## Goal

Experiment with Mistral 5 Nano on one Strix box (ai-02: iGPU + R9700) and find where a tuned hybrid engine has real opportunities over the best published engine on the same hardware. Each idea is a hypothesis with a quick measurement and an opportunity estimate, and the next experiment is the one with the highest expected upside. Results are reported as opportunities, not pass/fail. Correctness and the safety/restore rules are the only hard guardrails.

User (Dec 29): "I don't want to have hard metric milestones, just want you to experiment and see where we think there's opportunities."

## Problem

- Published engines target one device class: Crucible (gfx1151 only), Radiance (gfx1201/gfx1151 kernels), Paiton (R9700 via vLLM). Only Lucebox is designed for R9700 + Strix, and its cluster mode needs 100 GbE RDMA, which we don't have.
- Nano's BF16 trunk (~9 GB) is read on every token. At the iGPU's ~256 GB/s that alone caps decode near 28 tok/s; at the R9700's ~640 GB/s it is ~14 ms/token. Where each tensor lives decides the speed.
- Expert routing is skewed by workload. Placement and drafting tuned on generic text leave speed on the table for the user's actual work (coding agents, long agent loops, verbose reasoning; ~134K output tokens per AA task).

## Users

The user, their agents (Copilot CLI BYOK, Clanker) and Michael Bench windows, via an OpenAI-compatible endpoint on the home boxes.

## Scope

Phase 1: Nano on ai-02. Phase 2: Mistral 5 Flash, 2-bit quantized (144–158 GB). The user paused Flash on off-the-shelf engines "until we build a custom inference setup for it" (Dec 30), so it is this project's phase-2 target. First a resident single-box iGPU + R9700 split on ai-02 (H10); the two-box split over USB4 (H8) only if one box can't hold it. Phase 2 is just another set of hypotheses, taken up when its expected upside ranks highest.

**Base.** Fork the bake-off winner at a pinned commit (code in `Kixantrix/vhs-models`, `hybrid-engine/`). Upstream behaviour stays reachable with our changes switched off, and serves as the reference for every experiment.

**Hypotheses** (the living list, with results, is in `experiments.md`):

- H1 a parked hot set on the R9700 (trunk, KV, shared expert, MTP head), with only activations crossing PCIe;
- H2 workload-derived hot routed experts added to that parked set;
- H3 a draft/MTP head tuned to the user's sessions;
- H4 agent-loop prefix caching;
- H5 R9700 power-cap profiles;
- H6 router bias toward resident experts (lossy idea);
- H7 trunk requant (lossy);
- H8 Flash 2-bit split across both boxes over USB4;
- H9 placement stability: how often the parked hot set would need to change across the user's workload;
- H10 Flash Q2_K fully resident on one box (iGPU + R9700, parked hot set on the R9700), replacing SSD expert streaming.

**Supporting tools:**

- routing profiler (expert-selection stats from the user's workload);
- placement planner and bandwidth/latency cost model (predicts the upside before building);
- T=0 exactness comparator;
- experiment receipt;
- window guard and R9700 power tool;
- OpenAI-compatible serving with a smoke test, so Michael Bench (tune mode) and Copilot CLI BYOK run unchanged.

**Measurement:** use the cheapest measurement that can answer the question first (roofline, microbench, single probe, 8-task tune subset). Use a Michael Bench tune run only when an idea looks real. Run confirm only if the user wants a publishable row.

## Guardrails

- **Lossless changes** (placement, hybrid execution, draft/MTP, prefix cache, power caps) must keep T=0 greedy token identity against the base engine on the same weights.
- **Lossy changes** (router bias, trunk requant) must report a Michael Bench tune pass-rate comparison against the unchanged configuration, labelled lossy.
- **Standing user rules:**
  - one model per GPU;
  - draft/MTP on by default;
  - the driver runs on the Mac, on AC with the lid open, under `caffeinate -i`;
  - grading on the Mac only;
  - no kernel, GTT, GRUB or BIOS changes;
  - R9700-only power caps;
  - restore the standing state after every window;
  - announce ai-01 outages.

## Non-goals

- Writing an engine from scratch or new attention/GEMM kernels beyond what placement needs.
- Kernel, GTT, GRUB or BIOS changes (the user decides those).
- Host ROCm installation; the engine runs in containers.
- Two co-resident models on one GPU (one model per GPU).
- Grading on the home boxes (grading runs on the Mac only).
- Training or modifying the base model's weights other than the draft/MTP head.
- Hard speed targets or pass/fail milestones (user, Dec 29: "just want you to experiment and see where we think there's opportunities").
- Upstreaming, packaging for other users, or other hardware. (Me-bench may consume results later.)
- Replacing a host's standing model. That stays the user's or home-lab session's call.

## Acceptance criteria

Minimal and verifiable. These cover recording and safety, not speed targets.

- **AC-HE-001 Experiment receipt.** Every experiment run writes a receipt with:
  - hypothesis id;
  - box;
  - engine commit and image digest;
  - weights hash;
  - config (placement / draft head / profile hashes);
  - reference config;
  - measured numbers for both (decode and prefill tok/s, TTFT, and energy where metered);
  - correctness check result.

  A receipt missing any field is rejected.
- **AC-HE-002 Lossless correctness.** A change labelled lossless has a T=0 token-identity result against the base engine on the fixed prompt set in its receipt. If identity fails, it isn't reported as a lossless opportunity.
- **AC-HE-003 Lossy correctness.** A change labelled lossy has a Michael Bench tune pass-rate comparison against the unchanged configuration (same tasks) in its receipt.
- **AC-HE-004 Experiment log.** `experiments.md` lists every hypothesis with its status, quick measurement, result (with a link to the receipt) and opportunity estimate. Each new experiment gets a one-line reason it was picked (expected upside).
- **AC-HE-005 Standing state restored.** After every window, the host's `/health` and model id match the pre-window snapshot, and the R9700 `power1_cap` reads back as it was.
- **AC-HE-006 Data hygiene.** Routing stats and draft-head training use only approved, redacted me-bench sessions. Michael Bench scored tasks are excluded. Draft-head weights, session data and model weights are never committed.
- **AC-HE-007 Server smoke.** Every engine build that serves a bench run first passes the smoke (`/health`, `/v1/models`, chat, streamed chat, one tool call).

## Decisions

User decisions of Dec 29 are in `plan.md` → Decisions. Code lives in `Kixantrix/vhs-models` under `hybrid-engine/`.
