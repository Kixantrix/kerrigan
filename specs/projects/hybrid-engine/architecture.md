# Hybrid engine architecture

## Overview

Code: `Kixantrix/vhs-models` `hybrid-engine/` (engine subtree + tools). This repo holds the spec only.

A thin layer on a forked open engine. Offline tools decide *where* weights live and *what* to draft from the user's own workload. The forked engine executes that plan across the two GPUs of one box (phase 1) and later across both boxes (phase 2). Each idea is an experiment measured against the reference engine (H0); Michael Bench (tune mode) measures from the Mac once an idea looks real.

```mermaid
flowchart LR
  subgraph Mac
    MB[Michael Bench tune/confirm<br/>driver + grading]
    MEB[me-bench session miner<br/>redact + approve]
  end
  subgraph Offline tools
    PROF[Routing profiler] --> STATS[(routing-stats.json)]
    STATS --> PLAN[Placement planner] --> PL[(placement.yaml)]
    DT[Draft/MTP tuner] --> HEAD[(draft head weights)]
  end
  subgraph Box["Strix box (container)"]
    ENG[Forked engine + our layer]
    R97[R9700 gfx1201<br/>31.9 GiB @ ~640 GB/s]
    IGPU[8060S iGPU gfx1151<br/>GTT 124 GiB @ ~256 GB/s]
    ENG --- R97
    ENG --- IGPU
  end
  MEB --> PROF
  MEB --> DT
  PL --> ENG
  HEAD --> ENG
  MB -->|OpenAI API| ENG
  PWR[Power profile tool] --> Box
  GUARD[Window guard] --> Box
```

### Design principle: parked hot set on the R9700

User (Dec 29): "r9700 would need to have largely parked hot weights."

- **Static resident set.** The R9700 holds a hot set that stays put: the BF16 trunk, KV, the shared expert, the hot routed experts and the MTP head. It is loaded once at startup and swapped rarely (re-placement), never streamed per token.
- **Only activations cross PCIe.** Per token, only activations and partial sums cross PCIe (hidden-state-sized, about 4–64 KB per handoff, many handoffs per step). Cold experts run on the iGPU against GTT-resident weights; the R9700 never reads weights over PCIe in the decode loop.
- **Consequence for measurement.** The PCIe number that decides decode speed is small-message round-trip latency and per-layer sync cost, not bulk bandwidth. Bulk bandwidth only affects load time and occasional re-placement. Measured on ai-02 (Dec 30): PCIe Gen4 x4, 7.2 GB/s H2D / 7.0 GB/s D2H, so a ~25 GB parked set loads in ~3.5 s.
- **Consequence for placement.** A fixed hot set chosen from the user's routing stats must cover most calls. How often it would need to change is measured directly (H9).

### Phase 1 budget (Nano on one box; estimates to be measured)

| Item | Size / rate | Note |
|---|---|---|
| BF16 trunk (attention, DeltaProduct, shared expert, LM head) | ~9 GB read per token | The dominant per-token read. |
| Routed experts (512, MXFP4) | ~48 GB total; ~1.2 GB active per token (top-10) | Skewed by workload; skew is what we exploit. |
| KV (8 sparse-MQA layers only) | ~4 KB/token → ~4 GB for 4 × 256K | Small enough to sit on the R9700. |
| iGPU-only roofline (BF16 trunk) | ~10 GB / 256 GB/s ≈ 40 ms → ~25 tok/s | Before MTP. |
| Hybrid roofline | parked trunk + hot experts on R9700 (~15 ms) ‖ cold experts on iGPU (~2 ms) + per-layer activation handoffs | ~50–60 tok/s before MTP if the hit rate is high and handoffs are cheap. 72 sublayers × ~2 handoffs per step at 20–50 µs each = ~3–7 ms per step, so handoff latency is the deciding number. |

Crucible reports 85–92 tok/s on the iGPU alone, which implies ≤2.8 GB read per token, so it must use a quantized trunk. The baseline comparison must therefore use the same weights on both sides (see `plan.md` Decisions, "Reference weights").

## Components & interfaces

| Component | Runs on | Input → output | Notes |
|---|---|---|---|
| Base engine fork | Box, container | — | Bake-off winner, pinned commit and image digest. Our changes behind flags; all-off = upstream behaviour. |
| Routing profiler | Box (engine hook) | approved replay set → `routing-stats.json` | Schema: model id, weights hash, source-set hash, per-layer expert counts, top co-activation pairs. Deterministic. Contains counts only, no text. |
| Placement planner | Anywhere (pure Python) | `routing-stats.json` + `budgets.yaml` (measured free memory, bandwidths, PCIe and sync latencies) → `placement.yaml` | `placement.yaml`: tensor → device map, per-device bytes, predicted hit rate on a held-out split, predicted ms/token. Greedy by bytes-weighted access frequency, then local search. |
| Hybrid executor | Box | `placement.yaml` → loaded model | Parked hot set on the R9700 (trunk, KV, shared expert, hot experts, MTP head), loaded once; cold experts on the iGPU (GTT). Per layer: route, split tokens by expert residency, run both devices concurrently, exchange activations/partial sums only (no weight traffic over PCIe), combine. Re-placement is an explicit, rare reload. |
| Router bias (idea H6, lossy) | Box | bias vector per layer | Small logit bonus to resident experts. Off by default; pass-rate checked (AC-HE-003). |
| Draft/MTP tuner | ai-02 R9700 (container, torch+ROCm) | approved sessions (train split) → head weights + eval report | Fine-tunes the native MTP head (depth 3) first; small separate drafter only if MTP tuning stalls. Exact by construction (verifier rejects bad drafts). |
| Prefix cache | Box | token-prefix hash → KV blocks | Shares KV for common system prompt/tool schemas and earlier agent-loop turns. RAM tier first; NVMe tier later only if measured worthwhile. |
| Power profile tool | Box host (small script, sudo) | `profiles.yaml` → applied caps; snapshot → restore | R9700 via hwmon `power1_cap` (runtime, not persistent). No iGPU/SoC limits (user decision). |
| Server | Box, container | OpenAI `/v1/chat/completions` (stream, tools), `/v1/models`, `/health` | Same shape as the standing Halogen endpoint so Michael Bench and Copilot CLI BYOK need only a URL. Test port, not :8731. |
| Window guard | Mac (driver) + box | preflight → run → restore | Reuses Michael Bench window rules: refuse if another model server is resident, Mac on battery/lid closed; announce ai-01 outages; always restore the standing state. |
| Link microbench + cost model (H8) | Both boxes | message size sweep → latency/throughput → predicted tok/s per split | Estimates pipeline vs expert-parallel upside before any build. |
| Experiment receipt + log | vhs-models `hybrid-engine/receipts/`, kerrigan `experiments.md` | run → receipt JSON → log row | Every result is recorded with config, commit, weights hash and numbers vs H0 (AC-HE-001, 004). |

## Tradeoffs

- **Fork vs write.** Forking keeps us on the critical path only for placement, drafting, caching and power. The cost is rebasing on upstream; we keep the layer behind flags and small.
- **Which base.** Crucible is the fastest on gfx1151 but has no gfx1201 path, so hybrid means adding R9700 execution. Lucebox already has hot/cold expert placement for R9700 + Strix, but its cluster mode assumes RDMA. The bake-off decides; the planner and profiler are engine-neutral either way.
- **Parked vs streamed weights.** Streaming weights to the R9700 per token would be bound by PCIe (measured 7.2 GB/s on ai-02, Gen4 x4: ~1.25 s per token for the 9 GB trunk alone), far below either device's memory bandwidth, so weights are parked and only activations move. The cost is that the hot set is fixed between re-placements, so its value depends on placement stability (H9).
- **Trunk on R9700 vs hot experts on R9700.** The trunk is the biggest per-token read and always hit, so it goes first; experts fill the remaining memory. The planner checks this against measured numbers rather than assuming it.
- **Exact vs lossy.** Placement, hybrid execution, drafting, caching and power caps are lossless and gated on token identity. Router bias and any trunk requant are lossy and gated on Michael Bench quality instead.
- **Workload tuning vs overfitting.** Routing stats and the draft head come from the user's sessions, so held-out splits and the exclusion of Michael Bench scored tasks are what make the gain real.
- **Phase 2 split.** A layer (pipeline) split sends roughly one hidden-state message per boundary per decode step (~1 ms each over USB4/TCP). Expert parallelism sends ~95 per step (Lucebox), which at ~0.8 ms is ~75 ms per step. Pipeline is the default hypothesis; the microbenchmark decides.
- **Single stream vs concurrency.** We optimise single-agent decode first (the user's agent loops), then check 4-way concurrency doesn't regress.

## Security & privacy notes

- **Session data is private.** Only sessions that passed me-bench's redaction and per-source approval are used. Raw traces never leave the Mac/boxes and are never committed.
- **Derived artefacts.** `routing-stats.json` holds counts only and may be committed after review. Draft-head weights can memorise session text, so they stay on the boxes, are never pushed or published, and are deleted on request.
- **Network exposure.** The test endpoint binds to the LAN/tailnet interface only, like the standing :8731. No public exposure and no telemetry. The USB4 link is a private point-to-point network.
- **Least privilege.** Engine containers get `/dev/kfd` and `/dev/dri` only, never `--privileged`. Only the power tool writes sysfs, as a small reviewed host script.
- **Supply chain.** Candidate engines are small third-party repos. Review the source before running, build from source in a container, and pin the commit, image digest and weights hash in every receipt.
- **Host safety.** No kernel, GTT, GRUB or BIOS changes. Power changes are runtime-only and restored by the window guard, including on failure.
