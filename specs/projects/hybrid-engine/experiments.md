# Hybrid engine experiment log

A living log. Each hypothesis gets a quick measurement first, then a result and an opportunity estimate. The next experiment is the open one with the highest expected upside per hour of effort. Findings are opportunities, not pass/fail. Box receipts will live in `Kixantrix/vhs-models` `hybrid-engine/receipts/` (AC-HE-001).

Upside estimates are rooflines from the spec's numbers until a result replaces them.

**Design principle (user, Dec 29: "r9700 would need to have largely parked hot weights").**
- The R9700 holds a static, resident hot set: the BF16 trunk, KV, the shared expert, the hot routed experts and the MTP head. It is loaded once at startup, swapped rarely, and never streamed per token.
- Per token, only activations and partial sums cross PCIe.

See `architecture.md`.

## Reference

| ID | Config | Box | Result | Receipt |
|---|---|---|---|---|
| H0 | Bake-off winner, best published config, draft/MTP on | ai-02 | pending bake-off | — |
| H0-F | Flash reference (executor, Dec 30): Q2_K (147 GiB, kept on ai-02) on the iGPU with SSD expert streaming, 131K context, 60 GB expert cache, MTP on. ds4 (antirez) is single-GPU only under ROCm, so it can't split across iGPU + R9700. | ai-02 | Decode 10.6 / 11.0 tok/s (code / prose), prefill ~100–105 tok/s. TQ2: decode 11.2 / 11.5, prefill ~145, 8K TTFT 56–79 s. 262K context with an 82 GB cache fails a fixed 38.7 GB allocation. | executor evidence (Michael Bench) |

## Hypotheses

| ID | Hypothesis | Lossless? | Quick measurement (cheapest first) | Upside estimate | Status | Result | Opportunity |
|---|---|---|---|---|---|---|---|
| H1 | Parked hot set on the R9700 (trunk, KV, shared expert, MTP head); cold experts on the iGPU; only activations cross PCIe | yes | Small-message (4–64 KB) iGPU↔R9700 round-trip latency and per-layer sync cost, repeated many times per step; roofline with measured numbers. Bulk bandwidth only matters for load and re-placement time. | High: with a BF16 trunk ~40 → ~17 ms/token (~2x decode before MTP); smaller if H0 already uses a quantized trunk. Deciding number: 72 sublayers × ~2 handoffs per step at 20–50 µs each = 3–7 ms per step. | **measured (Dec 31)** | Bulk link (ai-02, Dec 30, executor): **PCIe Gen4 x4, 7.2 GB/s H2D, 7.0 GB/s D2H**. The DPM table was right; sysfs Gen5 x16 was misleading. Handoff: **12.5 µs chained (8 KB), ~0.7 ms per Nano step**; see Overnight. | Confirms parking. Streaming the 9 GB trunk per token would take ~1.25 s (<1 tok/s); Radiance's one-card mode was skipped for this reason. A ~25 GB parked set loads in ~3.5 s. The remaining H1 question is per-layer handoff latency. |
| H2 | Workload-derived hot routed experts added to the parked set | yes | Routing skew from a replay of approved sessions: hit rate of the top experts that fit in ~14 GB, on a held-out split | Medium: depends on skew; ~1.2 GB of expert reads per token, so it matters most after H1. | **measured (Dec 31)** | Nano routing is near-uniform (load-balancing bias): a 24 GiB hot set hits 59% vs 54% uniform. See Overnight. | Low for Nano as "hot experts"; it becomes a capacity split (Track A: +70% decode with llama.cpp). |
| H3 | Draft/MTP head tuned to the user's sessions | yes | Native MTP acceptance rate and accepted length on held-out sessions | Medium: large if native acceptance on agent/coding text is low. | open | — | — |
| H4 | Agent-loop prefix cache (turns and shared system prompt/tool schema) | yes | Offline: prompt-token reuse across consecutive calls in Copilot traces | High | **measured (offline)** | See H4 result below | **High: a prerequisite, not an option.** Without reuse, agent loops are unusable locally. The incremental upside over a per-slot cache is retention: idle gaps, sub-agents and multi-session slots, plus an SSD tier. |
| H5 | R9700 power-cap profiles | yes | tok/s and energy per task vs a `power1_cap` sweep on a fixed probe | Low–medium: energy and noise, little speed. | open | — | — |
| H6 | Router bias toward resident experts | no (lossy) | Hit-rate gain vs bias strength offline, then tune pass rate | Unknown: only interesting if H2's hit rate is low. | open | — | — |
| H7 | Trunk requant (e.g. Q8/INT4) | no (lossy) | Bytes per token and tok/s on a probe, then tune pass rate vs the BF16 trunk | Medium–high speed; quality is the question. May already be what H0 does. | open | — | — |
| H8 | Flash 2-bit, layer (pipeline) split across both boxes over USB4 | yes vs a single reference engine on the same weights | USB4 message latency/throughput microbench for hidden-state-sized messages; cost model for pipeline vs expert-parallel split | Unknown. Pipeline ≈ one message per boundary per step (~2 ms/step); expert-parallel ≈ ~95 per step (~75 ms). Opens a bigger model rather than a speedup. | **measured (Dec 31)** | USB4 RTT 0.25 ms; llama.cpp RPC pipeline across boxes: 12.2 tok/s vs 18.8 single box. See Overnight. | Capacity only (bigger quant/context), not speed, on llama.cpp RPC. |
| H10 | Flash Q2_K fully resident on ai-02: iGPU + R9700 (~156 GiB), parked hot set on the R9700 (trunk, shared expert, hot experts, MTP head), cold experts on the iGPU, no SSD streaming; only activations cross the 7 GB/s link | yes vs H0-F on the same Q2_K weights | Memory-fit plan first: 147 GiB of weights leaves ~9 GiB across both devices for KV, compute buffers and runtime overhead. Find the largest context that fits; then decode/prefill vs H0-F. | High if it fits: H0-F is SSD-bound (~11 tok/s decode, ~100–145 prefill). Resident weights remove the SSD path. A roofline of ~8 GB read per token at iGPU bandwidth is ~30 tok/s before MTP, or ~3x H0-F, and more with the parked set on the R9700. Prefill should improve most. Main risk is fit: context may be limited, as the 262K/38.7 GB failure hints. | **measured (Dec 31)** | IQ2_XS (not Q2_K: does not fit) resident on HIP: 18.3–18.8 tok/s decode, 275 tok/s 8K prefill (H0-F 11 / 100–145). Vulkan attempt hung ai-02. | Medium: +70% decode over SSD streaming but under the 20 tok/s rule; needs a better engine or quant. |
| H9 | Placement stability: one fixed hot set covers most calls | n/a (measurement) | From routing stats over approved replays: hit rate of a single fixed hot set vs a per-window, per-session and per-work-type optimum; how often re-placement would pay for its reload time | Decides whether H1/H2's parked set can stay fixed. If coverage is stable, it is a simple startup placement; if not, scheduled re-placement by work type. | **moot for Nano (Dec 31)** | Near-uniform routing (H2): any fixed placement is as good as another. | — |

## H4 result (Dec 29, offline, aggregates only)

**Method.** me-bench `sessions.discover` over the Copilot session-state root, with a45ee9a4 and aedc6f27 excluded. Read-only: only `session.usage_record` numbers (input, cache-read and output tokens per model call). No session text was read into the output. The script and its JSON output stay on the Mac (session files `h4/`), not in the repo.

- **Data:** 45 sessions, 14,253 model calls, 3.68B prompt tokens.
  - Models by calls: GPT-6.1 Sol 6,077, Claude Opus 5.5 5,365, Claude Sonnet 5.5 2,639, local models 163.
  - Token counts are from those models' tokenizers.
- **Reusable prefix share:**
  - **91.2%** of prompt tokens were served from the provider's prompt cache. This is measured, and a lower bound: the cache expires and model switches break it. The per-session median is 92.4% (p10 80.3%).
  - **98.6%** if every call extended the previous prompt plus its output. This is an append-only upper bound; compaction breaks it.
- **Typical turn delta:**
  - New (uncached) tokens per call: median **1,291**, p90 7,799, mean 22,815. The mean is dominated by cache misses after idle gaps and model switches.
  - With ideal retention: median 392, p90 3,438, mean 3,562.
  - Prompt growth per call: median 1,136, p90 4,266.
- **Prompt size:** median **188.5K** tokens per call (p90 554K).

**Implied prefill saving at 1,000–3,500 tok/s:**

| | No reuse | Measured reuse (91.2%) | Ideal reuse (98.6%) |
|---|---|---|---|
| Median call, 1,000 tok/s | 189 s | 1.3 s | — |
| Median call, 3,500 tok/s | 54 s | 0.37 s | — |
| All 45 sessions, 1,000 tok/s | 1,021 h | 90 h | 14 h |
| All 45 sessions, 3,500 tok/s | 292 h | 26 h | 4 h |

**Reading.**
- Prefix reuse is not optional for the user's agent loops: without it a median call waits about 1–3 minutes for prefill.
- A per-slot cache (likely already in H0; check) gets most of the 91%.
- The remaining opportunity is the gap between measured and ideal reuse: mean new tokens per call fall from 22.8K to 3.6K, about 6x less prefill. Closing it means:
  - retaining KV across idle gaps (an SSD/RAM tier);
  - sharing prefixes between sub-agents and sessions;
  - not evicting on slot switches.
- Nano's KV is cheap (8 KV layers), which makes long retention affordable.

## Picks

| Date | Experiment | Why it was picked (expected upside per hour) | Outcome |
|---|---|---|---|
| Dec 29 | H4 offline trace analysis | Offline, no hardware, minutes of work, largest roofline upside. | 91.2% measured / 98.6% ideal reuse; median delta 1.3K tokens; the next H4 step is to check H0's cache behaviour and measure retention on the box. |
| Dec 30 | H1 bulk link check (executor, ai-02) | Precondition for the parked-set design. | Gen4 x4, 7.2 / 7.0 GB/s: per-token streaming is out; parking confirmed. |
| Dec 31 | H1 handoff, H2 skew, Nano split, Flash resident, multi-box, Nano KV (overnight, executor) | User: "experiment overnight"; cheapest decisive measurements first. | Nano split is the best upside (~1.7× decode, ~2.2× prefill measured on llama.cpp); Flash on one box is 18.8 tok/s; multi-box is capacity-only; Nano KV is not a constraint (1M at 8/8; ~11M tokens warm). |
| next | Split-capable fast engine for Nano (Crucible-class kernels + iGPU/R9700 layer placement) | Measured ×1.7 on llama.cpp; Crucible is 3× faster than llama.cpp on the iGPU. | — |

## Overnight Dec 30–31 (executor, tune mode, user direction "experiment overnight")

All numbers are measured unless marked as a roofline. Receipts are in
`benchmarks/michael/executor/hybrid-engine/overnight-1231/`: scripts, raw JSONL and tool sources. Boxes:
- ai-01: Clanker stopped (user, plan.md bff3b5f3). Qwen4 Halogen stayed on its iGPU, and its R9700 was free.
- ai-02: Flash-Next Halogen stopped for the night.

Unauthenticated servers bound to 127.0.0.1. The one cross-box RPC server bound to the USB4 address only and was torn down
after each config.

### H1: iGPU ↔ R9700 handoff latency (ai-01, measured)

HIP microbench `h1_handoff.cpp`, ROCm 10.1 (strixfold-rocm image). Peer access between the R9700 and the 8060S iGPU is
available (`hipDeviceCanAccessPeer` true both ways).

| Measure | 4 KB | 8 KB | 16 KB | 32 KB | 64 KB |
|---|---|---|---|---|---|
| Peer round trip + host sync | 30.6 µs | 31.2 | 32.5 | 36.7 | 45.4 |
| Host-staged round trip (no P2P) | 85.7 | 85.8 | 85.8 | 49.8 | 59.0 |
| One pipeline boundary (kernel → peer copy → event wait → kernel → sync) | 38.5 | 38.7 | 39.6 | 41.4 | 46.0 |
| **Chained handoff, one host sync per step** (K=64) | — | **12.5 µs** | — | — | **22.0 µs** |

The launch+sync floor is 24.5 µs on the R9700 and 7.4 µs on the iGPU; a chained kernel alone costs 2–3 µs.

**Nano implication.** Nano has 72 layers, but only its **28 MoE layers** need a split. Its routed experts use a 768-wide
latent, so a token's handoff is about 1.5 KB at N=1 and about 6 KB at N=4. With 2 handoffs per MoE layer that is
56 × 12.5 µs ≈ **0.7 ms per decode step**, about 6% of today's ~11 ms step. The spec's 3–7 ms estimate was pessimistic.

### H2: Nano routing skew (ai-01, measured; result: **no useful skew**)

**Method.**
- `h2_route.cpp` uses a libllama eval callback on `ffn_moe_topk-<layer>` (llama.cpp 2bbde6cd1 HIP).
- Model: ggml-org MXFP4 GGUF @f3fb9c7e, on the iGPU.
- Corpus: Nano's own agent sessions from the Dec 30 full-26 runs (low and high effort). The token stream is the user prompt,
  Nano's reasoning, answers and tool calls (`gen`), and tool results (`ctx`).
- Split by task hash: 26 trials to fit the hot set, 26 held out. 12,000 tokens per trial in 16K teacher-forced windows.
- Train: 124K gen + 176K ctx tokens. Test: 106K gen + 203K ctx tokens.

**Results.**
- Each MoE layer selects exactly 10 of 512 experts per token, and per-layer totals check out. Layers are uncorrelated
  (r ≈ 0.03).
- **The routing is nearly flat:**
  - a layer's top 10% of experts take 11.2% of its routed reads; its top 25% take 28%;
  - every expert is used, with a common floor of about 1,650 selections per layer on the test split;
  - the coefficient of variation is 0.11. This is the signature of the load-balancing bias (`use_load_balancing_bias`).
- **Expert size** (from the GGUF): 3.19 MiB per expert (MXFP4 up+down), 1.6 GiB per layer, 44.6 GiB across 28 layers.

Fixed hot set fitted on train, measured on held-out generated tokens:

| R9700 hot-set budget | Experts | Share of experts | Hit rate (held-out gen) | Uniform | Oracle (fitted on test) |
|---|---|---|---|---|---|
| 14 GiB | 4,497 | 31.4% | 35.0% | 31.4% | 35.0% |
| 20 GiB | 6,425 | 44.8% | **49.7%** | 44.8% | 49.7% |
| 24 GiB | 7,710 | 53.8% | **59.2%** | 53.8% | 59.2% |
| 26 GiB | 8,352 | 58.3% | 63.8% | 58.3% | 63.8% |

**Reading.**
- A fixed hot set beats a random one by only about 5 points, and fitting on the test set itself gains nothing more.
- For Nano, "hot experts" reduces to a **capacity split**: the R9700's share of routed reads ≈ its share of experts + ~5 points.
- H6 (router bias toward resident experts) and H9 (placement stability) are moot for Nano. Placement can be static and
  arbitrary, for example whole layers.

### Track A: Nano split across iGPU + R9700 (ai-01, measured with llama.cpp; Crucible is single-GPU)

**Setup.** llama.cpp 2bbde6cd1 HIP with the same MXFP4 GGUF. llama.cpp keeps each layer's 512 experts in one tensor, so `-ot`
places whole MoE layers' experts. The trunk is small: 5.1 GiB of non-expert tensors.

**N=1** (`llama-bench`, pp2048/tg128, fa on, no MTP):

| Config | Prefill (tok/s) | Decode (tok/s) |
|---|---|---|
| A0: iGPU only | 826 | 31.1 |
| A1: trunk on R9700, all experts on iGPU | 1,343 | 45.0 |
| A2: + 13 expert layers on R9700 (22 GiB) | 1,736 | 52.1 |
| **A3: + 15 expert layers on R9700 (26 GiB)** | **1,797** | **53.3** |

**N=4** (llama-server, 4 slots × 32K, 512-token decode, `conc_bench.py`):

| Config | Aggregate decode | Per stream |
|---|---|---|
| A0 | 70.0 tok/s | 17.6–21.7 |
| A3 | **118.8 tok/s** | 29.8–35.3 |

**Gains:** +71% decode at N=1, +70% at N=4, +118% prefill.

**Not measured:** llama.cpp + MTP. The separate MTP GGUF fails to load as a draft model in this build.

**At agent-like depth** (~64K-token prompts, llama-server under the new `mb_guard`):

| Config | N=1 decode | N=1 prefill (TTFT) | 4 × 64K cold prefill, total |
|---|---|---|---|
| A0: iGPU only | 26.9 tok/s | ~580 tok/s (110 s) | 340 s |
| A3: split | **47.1 tok/s (+75%)** | **~1,420 tok/s (45 s, ×2.45)** | **137 s (×2.5)** |

- The split's advantage holds and grows with depth.
- llama.cpp prefills concurrent long prompts one after another, so N=4 decode at depth isn't a clean measurement (the
  aggregate figure mixes in other streams' prefill).
- A3 at 4 × 128K did not fit (R9700 context creation failed); 4 × 64K did.

**Same client against Crucible** (ai-02 iGPU, 4 × 262K, MTP on): N=1 90 tok/s; N=4 140 tok/s (effort none) / 164 tok/s (high).

**Roofline for a Crucible-class engine with the split** (not measured):
- Applying llama.cpp's measured split ratios (×1.7 decode, ×2.2 prefill) to Crucible's iGPU numbers gives about
  **150 tok/s at N=1, 240–280 tok/s aggregate at N=4, and about 6,000 tok/s prefill**, against today's 90 / 140–164 / ~2,840.
- A bandwidth roofline agrees to within ~15%:
  - 1.9 GB of trunk on the R9700: ~3.4 ms per step;
  - 0.9 GB of routed reads per token, 59% from the R9700 and 41% from the iGPU, in parallel: ~1.8 ms;
  - handoffs (H1): 0.7 ms;
  - total ≈ 5.9 ms per token, or ~170 tok/s before MTP.
- **This needs a split-capable engine.** Crucible is single-device and llama.cpp's iGPU kernels are about 3× slower than
  Crucible's.

### H10 / Track B: Mistral 5 Flash resident on one box (ai-02, measured)

**Weights:** Xylolabs IQ2_XS @4ff9d767 (128.72 GiB, sha256-verified). It is **112.2 GiB of routed experts plus 16.5 GiB
dense**, across 36 MoE layers of ~3.1 GiB each, and it has **no MTP tensors**. Disclosed: the draft/MTP-on default is not
possible with this GGUF; and IQ2_XS rather than Q2_K, because the 147 GiB Q2_K cannot be fully resident in one box's 124 GiB
GTT + 32 GB VRAM.

**Engine:** llama.cpp 2bbde6cd1 HIP, 131,072 context, 1 slot, `gen_bench`.

| Config | R9700 VRAM | iGPU GTT | Decode (code / prose) | 8K prefill | 32K prefill (TTFT) | Decode at 32K |
|---|---|---|---|---|---|---|
| Original sweep A/B/C (experts on iGPU) | — | — | **OOM**: a 127.2 GiB iGPU buffer exceeds the 126,976 MiB GTT | | | |
| D0: dense on R9700, experts on iGPU | 18.5 GB | 115.3 GB | 18.3 / 18.3 tok/s | 275 tok/s | 156 tok/s (205 s) | 10.2 |
| D2: + 2 expert layers on R9700 | 26.7 GB | 107.0 GB | 18.6 / 18.6 | 278 | 156 (205 s) | 10.9 |
| D3: + 3 expert layers on R9700 | 30.9 GB | 102.9 GB | 18.8 | — | — | — |

**Against H0-F** (ds4, SSD streaming): decode **+70%** (18.8 vs ~11) and 8K prefill **+90–170%**. It still misses the standing
Flash rule (≥ ~20 tok/s), so the 8-task was **not run**. Decode at 32K depth falls to ~11 tok/s.

### H8: Flash across both boxes over USB4 (measured)

**Link** (ai-02 → ai-01, ICMP, 8 KB): RTT avg **0.25 ms** on 10.40.0.x, 0.33 ms on 10.40.1.x (min 0.16 ms), 40 Gb/s per link.
That is roughly 15–20× an in-box handoff (H1). Per-layer expert exchange across boxes is ruled out (~28 ms per step for
Flash); a pipeline split costs one hop per boundary.

E1 config: llama.cpp RPC, `ggml-rpc-server` on ai-01's R9700, bound to 10.40.0.2. Layer split: ai-02 R9700 → ai-01 R9700 →
ai-02 iGPU (`-ts 26,24,78`, `-ub 256`), 2 USB4 hops per token.
- Earlier attempts E1 and E1b ran out of compute-buffer memory on the R9700s (all attempts are preserved).
- E1c result:
  - decode **12.2 tok/s** (one-box D3: 18.8);
  - 8K prefill 226 tok/s; 32K prefill 145 tok/s; decode at 32K 7.2 tok/s;
  - load time 70 s, sending ~24 GiB of weights over USB4.
- Reading: on llama.cpp, a pipeline split across boxes **costs** single-stream speed. Layers still run in sequence, the iGPU
  still holds 78 GiB, and RPC synchronises per graph split. Multi-box buys **capacity** (a bigger quant or longer context), not
  decode speed.
- Teardown: the RPC unit stop did not stop its container. `:50052` (USB4 address only) stayed up about 8 minutes past the end
  of the config, until the container was stopped explicitly. Fixed in the scripts: stop the container itself.

### Vulkan backend (llama.cpp server-vulkan b13741, RADV)

- **Nano on ai-01:**

  | Config | N=1 | N=4 aggregate |
  |---|---|---|
  | A0v: iGPU only | 32.7 tok/s | 66.6 tok/s |
  | A3v: split | 45.6 | 104.1 |

  HIP is better for the split: A3 reached 53.3 / 118.8.
- **Flash on ai-02 (V3/V0, same placement as D3/D0): the box hung.** ai-02 has been unreachable on all interfaces since about
  10:12Z, most likely host-RAM exhaustion: Vulkan reports the iGPU as 127.5 GiB on a 125 GiB host. **Rule:** no Vulkan iGPU
  load above ~100 GiB on these boxes. A power cycle has been requested. No result.

### Track C: Nano KV capacity and long context (ai-02 iGPU, Crucible 0.63.0, measured)

**KV per token.** Native maximum context is **1,048,576**. Eight fresh ~152K-token sessions each added **~810 MiB of GTT, about
5.5–6 KB per token** (8 fp8 attention layers plus the DSA indexer; GDP/Mamba state is fixed per slot). 1M tokens of KV is
about 5.5 GB. Crucible's `cache_bytes` (~20 KB per token) counts more than KV.

**Capacity frontier** (`--fit off`; the KV pool is paged and allocated on use):
- Every layout started: 1×1M, 2×1M, 4×512K, 4×1M, 4×262K, 6×262K, 8×262K, 12×262K, 16×262K and 8×512K.
- Each slot adds about **248 MiB** of fixed state (GTT at start: 58.6 GB for 1 slot, 62.3 GB for 16).
- The real limit is total live tokens: about 124 GiB of GTT − ~59 GiB of weights and state ≈ **64 GiB ≈ 11M tokens of KV**, for
  example 4 × 1M live with room to spare, or 16 × 262K ≈ 4.2M.

**Depth** (MBR5 context-depth probe, sequential; effort `medium`, which renders as high):

| Depth (prompt tokens) | Retrieval | Code edit | Prefill | Decode |
|---|---|---|---|---|
| 32K | 8/8 | exact | 2,917 / 2,800 tok/s | 107–109 tok/s |
| 128K | 8/8 | exact | 2,681 | 101 |
| 256K | 8/8 | exact | 2,379 | 98 |
| 512K | 8/8 | exact | 2,180 / 2,091 | 84–86 |
| **~1M (989,493)** | **8/8** | not scored | **1,835 (539 s)** | **79** |

The 1M code edit was refused twice at admission with HTTP 503 ("batch request queue is full"). Its prompt very likely exceeds
the 1,048,576-token context (code tokenizes denser than the probe's 4 chars/token estimate). Not scored; both attempts are kept.

**Retention** (H4's open question):
- Eight distinct ~152K-token sessions on a 4-slot server: twice the slots, 1.22M tokens.
- All eight stayed warm in the paged pool. Re-sending each resumed **fully cached in 20 ms** (cold: 57 s).
- GTT grew 7.3 GB for 1.22M tokens.
- In spare GTT (~64 GiB), that is about **50 idle sessions of the H4 median (188K)** kept warm, with no SSD tier needed.

**Answer to "have we reached Nano's KV limits?":**
- No. The bench's 25K–134K prompts use a small fraction.
- Nano holds 1M-token contexts with perfect retrieval, and decode only falls from ~107 to ~79 tok/s.
- The box can keep about 11M tokens of KV warm.
- The binding constraint at depth is prefill time (539 s for 1M cold), which H4-style retention removes.

### Operational finding: the TTM page pool hides freed GPU memory (both boxes)

After a large-GTT server exits, the kernel's TTM page pool keeps up to `ttm.pages_limit` pages (16.39M pages, **~62.5 GiB**) for
reuse.
- `drop_caches` doesn't free them, and MemAvailable doesn't count them.
- The next engine's memory fit then fails. Crucible refused a 4×262K start with a "46.2 GiB budget" after the Flash runs.
- **Fix:** `ttm_drain.sh` reads the debugfs `page_pool_shrink` until empty (32 s for 62.5 GiB). It is a read-only shrinker with
  no configuration change, and now runs in `cr_serve.sh` after `drop_caches`.
- This may also explain H0-F's earlier "29–33 GiB usable / 38.7 GiB allocation" failures.

## Split engine build: Crucible mod (Dec 31, user direction "focus on nano split … crucible mod")

**What:** Crucible v0.63.0 (the release behind our iGPU baselines, image `f56b6e3a`) with an `mb-split` NemoChonk plugin. Whole routed-expert layers are mirrored on the R9700 (gfx1201), and fused decode passes (≤16 rows, covering N=4 with MTP-3) run those layers' experts there. The iGPU keeps every expert, so prefill and wider passes are unchanged. Patch, tools and receipts: `benchmarks/michael/executor/hybrid-engine/crucible-split/`.

**Lossless:** every reported configuration gives byte-identical greedy output to stock on the probe prompts, at N=1 (MTP-5) and N=4 (MTP-3, fused multi-row). Per-layer shadow mode also showed bit-exact mixtures for decode widths 1–6.

**Box:** ai-02 (ai-01 was down during the build, then fetching weights). Same hardware class: Strix Halo 8060S plus R9700 on PCIe Gen4 x4. Client: `conc_bench.py` (2K-token prompts, 512-token decode, temperature 0), ctx 262144, streams 4.

| Config | R9700 VRAM | N=1 | N=4 none | N=4 high | Prefill 12K / 48K |
|---|---|---|---|---|---|
| Stock (same plugin, split off) | 0 | 88.6 | 136.8 | 161.7 | 2,978 / 2,865 |
| v1: 18 layers, SDMA copies, launch at W1 | 28.1 GiB | 100.4 | 155.9 | 189.2 | 2,929 / 2,823 |
| v2: 18 layers, peer-gather and direct peer write | 28.1 GiB | 101.4 | 158.0 | 192.7 | – |
| v3 "early start": 12 layers | 19.0 GiB | 99.5 | 193.2 | 194.3 | – |
| v3: 18 layers | 28.1 GiB | 105.4 | 211.2 | 212.0 | – |
| **v3: 19 layers (max fit), 3 reps** | 29.7 GiB | **105.9–106.4** | **215.2–215.4** | **215.1–215.9** | ≈ stock (by design) |
| v3: 18 layers + MTP draft experts | 29.8 GiB | 104.6 | 171.6 | 212.9 | – |

**What each step did:**
- **v1 bug, found and fixed.** Fused decode MX-rounds the routed W1 activations in place, inside a mixer kernel, before W2. The remote pipeline originally skipped this, giving 1–2 ulp differences that changed greedy trajectories.
  - Bisection steps: stage-wise shadow diffs (down, weights, W1, W2), then a main-TU recompute, then a post-W1 snapshot. `MXprep(W1)` matched stock bit for bit.
  - The R9700 path now runs `PrepareInput(mx)` between W1 and W2.
  - An earlier hypothesis, an aliasing race on the phase-arena `mixture`, was wrong. Its staging fix was kept because it's harmless.
- **v3 "early start" (overlap).**
  - The shortcut MoE reads only pre-mixer streams. At the top of each mixer, the R9700 gathers the shortcut, runs gate/down with mirrored Q8 weights (same `InputProjections` code), routes with the same `RouteRow` as `ScanRoute`, then runs W1 → MX prep → W2 → MixNorm. The result is written into an iGPU stage over peer access.
  - The iGPU joins only before the up-projection.
  - Timeline: the iGPU overlap window grew from 0.11–0.15 ms to 0.30–0.50 ms per mirrored layer, and stalls fell from 0.03–0.34 ms to 0.01–0.08 ms.
- **MTP draft experts on the R9700 don't help.** Draft steps are sequential, with no early-start window.
- **Correction:** an earlier "0–19" sweep row was refused by `mb_guard` (31.2 GiB > 31 GiB), and the previous 19-layer server answered. That row is invalid and is not shown here.

**GPU use** (rocprofv3 kernel trace, union of kernel intervals, 4 s steady N=4 decode window):

| Config | iGPU busy | iGPU idle | R9700 busy | Notes |
|---|---|---|---|---|
| v2, 18 layers | 81.9% | 181 ms/s | 14% | iGPU stalls on the join |
| v3, 19 layers | 90.7% | 93 ms/s | 19% | Remaining iGPU idle is launch gaps: ~18K kernels/s, p50 gap 4.9 µs, p95 9.2 µs |

- v3 iGPU time (ms/s): k54 trunk FrontDecode 196 + FrontDecodeGdp 165, ExpertProjection 119 (9 local layers, MTP draft, fused dense projections), FastMqa 90, InputProjections 86, head screen Coarse 61, OutputPair 55, SparseProjection 47.
- v3 R9700 time (ms/s): experts 142, gate/down/route ~16.
- Profiling instrumentation itself costs about 20% at N=4, so all throughput numbers are unprofiled.
- `gpu_busy_percent` reads about 99% on the iGPU even while it stalls, so it isn't a useful idle measure.

**Against targets:** N=4 is ~216 tok/s (+58% none, +34% high over Crucible on the iGPU alone), 77–90% of the 240–280 roofline band. N=1 is 106 versus ~150. The iGPU's non-expert work now dominates, and more R9700 experts don't fit (19 × 1,564 MiB).

**Prefill on the R9700 (step 3) is blocked under the lossless rule.**
- A bitwise micro-test (`tools/wmma_cmp.hip`, 8,192 random 16×16×16 BF16 tiles) compared the two architectures.
- gfx1151 and gfx1201 WMMA results are each within ~2e-3 of a float64 reference, but 46.9% of output elements differ bitwise between the two architectures.
- So a gfx12 port of the prefill expert panels cannot be byte-identical to stock prefill. Prefill stays on the iGPU.

**Operational notes:**
- Qwen4 Halogen was stopped on ai-01 at 18:35Z with a receipt.
- ai-02's Halogen Flash-Next auto-started after the user reboot and held 41 GiB of GTT; it was stopped at 19:17Z with a receipt.
- mb-guard is now an enabled, persistent user service on both boxes.
- ai-01's 18:56Z shutdown completed as a power-off, not a hang.

**Follow-up (21:25–21:45Z):**
- **20 layers.** Allocating only the tail of the R9700 `Scratch` struct (`perm`, `ordinal`, `tiles`) frees 427 MiB, and 20 layers then fit (31.5 GiB). Output is lossless. Two reps: N=1 106.7–106.8, N=4 high 214.6–215.5, N=4 none 215.4. That's flat against 19 layers.
- **Warm-up matters.** The first N=4 run after a load has uncached conc prompts and interleaved prefill, and gives ~171 at effort none. The earlier "18 + MTP 171.6" was this cold-start effect.
- **Fair MTP re-test.** 19 target layers + MTP, warmed: N=1 105.4–105.6, N=4 215.3–215.7 / 215.8–216.1. Equal to 20 target layers. Neither more layers nor MTP helps any more.
- **Stock rocprof (same window method).** iGPU 94.0% busy, idle 60 ms/s, gaps p50 4.2 µs / p95 7.7 µs. Expert kernels take 392 ms/s (ExpertProjection 273 + SparseProjection 119); the split leaves 166 ms/s. The remainder is mostly the fused dense projections (attention/GDP out-proj, shared-expert W1) plus the MTP draft and the local layers.
- **Conclusion: expert offload is saturated at ~215 tok/s for N=4.** Further gains need the iGPU trunk, attention or launch count to shrink.
- **perf on the engine thread (split, N=4).** About 22% of samples are BusyWaitSignal, ~23% are HIP runtime code, and 7.4% are `hsa_signal_destroy` (cross-device event signal churn). The engine isn't launch-saturated.
- **ai-01 weights.** The Nano HF checkpoint on ai-01 is SHA-256-identical to ai-02's. 37 GB of stale `.incomplete` partials from the pre-power-off download were deleted.

## Inverted split (Jan 1, user: "invert the split" — trunk, KV, head and MTP on the R9700)

**Build** (same patch, `MB_SPLIT_INVERT=1`; `build-inv`):
- The main engine is compiled for gfx1201, with `wmma_gfx12_shim.h` force-included.
  - The shim emulates gfx11 wave32 WMMA on gfx12: A/B halves are selected locally, and C/D are exchanged via `permlanex16`.
  - Validated against a float64 reference (`tools/wmma_shim_test.hip`). gfx11 needs replicated upper lanes, which `tools/wmma_upper.hip` confirms.
- The expert TU is compiled for gfx1151 (iGPU).
- Remote-group experts and their scales are allocated on the iGPU at load and adopted in place.
- Crucible's kernel parity suite passes on the R9700 with the shim (dsa, gdp, g64, linear, native_*, batch_decode). The tests that don't pass lack fixtures.

**Bugs found and fixed:**
- **iGPU→R9700 peer access returns bad data on this platform**, with the iGPU reading or writing R9700 VRAM, even though HIP reports peer access enabled. Shadow diffs showed the iGPU's copies of the R9700's routing/down fully mismatched.
  - Other causes ruled out: weights byte-identical across placements (plane hashes), event ordering (host sync), head screen, WMMA shim, and R9700 decode kernels (correct when the R9700 computes the experts).
  - Fix: the R9700 pushes inputs into iGPU buffers and pulls the mixture back. One-time mirrors are staged via the host. The working direction is the R9700 reading and writing iGPU memory, as in split-exact.
- **Prefill experts on the iGPU** (`mbrx_prefill`, via the native-prefill `NativeMixture` intercept) produced zeros at first. `PanelExperts` reads `Scratch::activation` (an activation lookup table filled at load), so the engine's Scratch tail is now copied once.
- `native_prefill=off` is broken on gfx1201 and not used. Stock-format handling: FP32 rows from the iGPU are packed with `PackInput<kLatent>` when the BF16 panel format is expected.
- **Prefill speed.** The shim's per-call accumulator conversion made `TileProduct` slow (784 ms/s busy). A native gfx12 path keeps the accumulators in gfx12 layout across K and converts once: 600 → 1,460 tok/s.

**Quality: numerically equivalent, not byte-identical** (gfx12 WMMA in the trunk).
- Prefill next-token: top-1 = stock on 8/8 prompts, top-20 overlap 16–20, max |Δlogprob| 0.18–0.43.
- Per-layer prompt routing overlap with stock: 94–99%.
- Greedy continuations are coherent and correct (primes/sum 129, Fibonacci, French). They diverge from stock after 1–260 characters.

**Numbers** (ai-02, same conc_bench client, warmed, `--ctx 262144 --streams 4 --no-vision --conversation-cache-mib 512 --memory-reserve-gib 1`):

| Config | R9700 VRAM | N=1 | N=4 none | N=4 high | Prefill 12K / 48K |
|---|---|---|---|---|---|
| Stock | – | 88.6 | 136.8 | 161.7 | 2,978 / 2,865 |
| split-exact (19 layers on R9700) | 29.7 GiB | 106 | 215.6 | 216.4 | ≈ stock |
| Inverted, 0 expert layers on R9700 (28 on iGPU) | 12.1 GiB | 158.1 | 229.2 | 229.3 | 469 / 489 (experts read over PCIe) |
| **Inverted, 6 expert layers on R9700** | 21.3 GiB | 166.8–169.3 | 237.8–238.8 | 237.2–238.2 | 1,487 / 1,446 |
| Inverted, 8 on R9700 | 23.8 GiB | 160.0 | 236.6 | 236.1 | – |
| Inverted, 10 on R9700 | 27.1 GiB | 172.2 | 237.9 | 237.5 | – (leaves ~4.5 GiB for KV) |

**Utilisation** (rocprof, 6 R9700 layers, N=4 decode; this run gave 228 tok/s under the profiler):
- R9700: 63% busy. WMMA trunk FrontWmmaSplit(+Gdp) 217 ms/s via the shim, FrontDecode/Gdp 163, FastMqa 48, head screen ~56.
- iGPU: 44% busy. Experts 349 ms/s.
- Both devices wait on each other at the per-layer hand-off. The iGPU expert chain (0.38–0.65 ms at 4–8 rows) exceeds the R9700 mixer window (0.23–0.30 ms).
- Prefill (12K): R9700 72% busy (TileProduct 422, home-layer experts 131, GatherRows 90 ms/s); iGPU 23% busy.

**Next:**
- Native gfx12 variants of the WMMA trunk decode kernels (FrontWmmaSplit*, CoarseWmma), which pay the shim's accumulator conversion on every call.
- gfx12 tuning of TileProduct (its bank layout targets gfx1151).
- Fewer prefill hand-offs (chunks of 870 rows).

**Follow-up (01:00–01:50Z):**
- **Native gfx12 trunk WMMA.** `FrontWmmaSplitBlock` (FrontWmmaSplit and FrontWmmaSplitGdp) and `CoarseWmma` now keep their accumulators in gfx12 layout and convert once.
  - Greedy outputs are still correct.
  - Decode, warmed (the conc prompt differs per `reasoning_effort`, so the first run at each effort is cold): N=1 166.3–166.8, **N=4 250.0 / 249.8**; cold first runs 210–222.
  - Prefill is unchanged at 1,461 / 1,422.
- **Context-depth probe** (MBR5 `context_depth_probe.py`, the same seeds as the stock Track C run):

| Target depth | Task | Prompt tokens | Result | TTFT | Decode at depth |
|---|---|---|---|---|---|
| 128K | Retrieval | 129,717 | 8/8 | 102 s | 189 tok/s |
| 128K | Code edit | 156,819 | Exact | 132 s | 184 tok/s |
| 256K | Retrieval | 259,662 | 8/8 | 236 s | 187 tok/s |
| 256K | Code edit | — | Not run: ~314K tokens exceeds the 262,144 context (HTTP 400) | — | — |
| 512K (ctx 1,048,576, 1 stream) | Retrieval | 519,044 | 8/8 | 592 s | 147 tok/s |
| 512K (ctx 1,048,576, 1 stream) | Code edit | 628,746 | Exact | 778 s | 143 tok/s |

  - Stock passed the same probes (8/8 and exact at 32K–512K; 8/8 at ~1M). No systematic quality loss.
  - Prefill at depth is 0.81–1.27K tok/s, against stock ≈ 2.9K. This is the remaining gap.

**Prefill tuning (01:50–03:40Z; coordinator: prefill ≥ stock, iGPU well above 23%, then TTFT under N=4):**
- **TileProduct gfx12 half-fragment loads.** Each lane reads only its own k-half from LDS: 1,460 → 2,270 tok/s at 12K.
- **Prompt mirror.** The 6 R9700-hosted expert layers are also mirrored in iGPU GTT, for prompts only (`g_prefill_map`). All prompt experts therefore run on the iGPU while the R9700 runs the trunk: 2,493 / 2,375.
- **Early prompt experts** (`mbrx_prefill_async`, `MB_SPLIT_NO_EARLY_PREFILL=1` disables it).
  - The layer loop makes an inputs-only `NativeMixture` call for the next E layer before the current mixer. The shortcut input is pre-mixer, so this projects, routes, pushes all rows and starts the iGPU experts, using a dedicated pack buffer so the mixer's packed input survives.
  - The E layer then only collects.
  - Logprobs are bitwise identical to the non-early build. 12K: 2,493 → 3,372.
- **Native gfx12 WMMA in the remaining shim-bound trunk kernels.** The `MB_JOIN`/`MB_WMMA_*`/`MB_ACC_FIX` helpers in `panel.h` keep accumulators native across K and convert once.
  - Covers PanelBody (Panel3072, PackedDense, DensePanelKernel, native_wide), brief::Dense, g64::TileProduct, LogitPanel, GatherRows (head index remap `AccRow`), and the PanelIndexScoresFp8* / select_stream scorers (one conversion per 8-WMMA loop).
  - Same arithmetic as the shim, so lp1 logprobs are bitwise identical before and after.
  - Small prompts had a 0.3–0.5 s floor from Panel3072 at ~0.9 ms per call via the shim. That floor is gone.

Prefill, single request, unique prompt (s; tok/s in brackets). Stock was measured the same session on the same box.

| Prompt tokens | Stock | Inverted, before (mirror) | + early | + native g12 panel | **+ native g12 gather/select** |
|---|---|---|---|---|---|
| ~100 | 0.19 | 0.33 | 0.50 | 0.14 | 0.19 |
| ~640 | 0.35 | 0.35 | 0.49 | 0.23 | 0.24 |
| ~1,640 | 0.67 | 0.70 | 0.76 | 0.47 | 0.48 |
| 12K | 3.95 (3,049) | 4.83 (2,493) | 3.57 (3,372) | 3.42 (3,518) | **3.12 (3,857)** |
| 48K | 16.8 (2,865) | 20.2 (2,375) | 16.2 (2,958) | 15.7 (3,064) | **12.8 (3,746)** |
| 188K | 72.6 (2,590, TTFT) | – | 88.4 (2,128) | 86.4 (TTFT) | **62.0 (3,035, TTFT)** |

TTFT under load (`tools/ttft_load.py`: 3 background streams decoding with ignore_eos, so the probe is the 4th; cold = unique prompt, warm = same prefix + ~1.3K new tokens, prefix cached; reasoning_effort low; receipts `ttft-*.jsonl`):

| Prompt | Stock idle | Stock N=4 | Inverted idle | **Inverted N=4** |
|---|---|---|---|---|
| 12K cold / warm | 4.04 / 0.63 | 6.28 / 0.89 | 3.21 / 0.43 | **4.41 / 0.58** |
| 48K cold / warm | 16.7 / 0.71 | 25.8 / 1.03 | 12.9 / 0.47 | **17.3 / 0.62** |
| 188K cold / warm | 72.6 / 0.86 | 105.3 / 1.22 | 62.0 / 0.72 | **77.8 / 0.87** |

(`bg_decode_tps` in those receipts counts SSE chunks per second, not tokens; MTP emits several tokens per chunk.)

- **Utilisation, prefill 12K** (rocprof): iGPU **70.9%** busy (PackedW2 784, PackedW1 696, FirstW1 496, PromptW2 277 ms over a 3.3 s window). R9700 38.6% (TileProduct 584, GatherRows 226, ScanUnits 221). The iGPU expert work is now the prefill bottleneck.
  - At 48K, before the gather/select change, both devices were at 58% and the R9700 was dominated by GatherRows 3.1 s and the index scorers 2.3 s.
- **Decode unchanged** (fresh server): N=1 160.7, N=4 252.3–253.1 (none/high).
  - The 512 MiB conversation cache, a limit forced by R9700 free memory, thrashes after long-prompt runs. Some 1.5K conc prompts then miss the cache, and N=4 reads ~210–235. This matters for agent sessions and is listed as a disclosed limitation of this config.
- **Quality vs stock:**
  - lp1: top-1 8/8, top-20 overlap 17–20.
  - Long prompts (`tools/lplong.py`, a secret code buried in 20K/90K filler): top-1 5/5, overlap 18–20, max |Δlogprob| 0.38–0.69.
  - Depth probe: 8/8 retrieval at 128K and 256K, code edit exact at 128K. The 256K code edit exceeds ctx (HTTP 400, as before). Prefill at depth is now 3,164 (128K) / 2,682 (256K), against 1,267 / 1,102 before.
  - Greedy remains coherent. n1≠n4 as for stock (batch-dependent numerics).

**KV/cache tier and N-scaling (03:30–05:40Z):**

*Conversation cache / warm sessions.* On Nano v0.63 a warm session is KV pages retained in the paged pool (411,904 B per 64 tokens, ~6.4 KB/token), plus a GDP checkpoint in the host-side cache budget. In the inverted config the pool sits in R9700 VRAM.
- 10 idle sessions of ~67K tokens: all resumed fully cached in 0.06–0.13 s (`retention-inv-state.jsonl`).
- 30 sessions, cyclic: 0/30 resumed (`retention30-*`). This held with the 512 MiB budget and with 16 GiB; the 16 GiB run needed a patch so the budget is charged to host memory only (`MB_SPLIT_INVERT` branch in the pool fit, nemochonk_backend.h).
- Crucible's `--state-dir` spill tier (tested on tmpfs) restores nothing: spill checkpoints are gated on `!NeedsRebase()`, which is false in default non-exact serving.
- All KV in iGPU GTT (`MB_KV_DEVICE=1`; the R9700 reads and writes the pages over PCIe) works but costs:
  - Decode at 1.5K context: N=1 146 vs 160.7, N=4 218 vs 253.
  - Prefill at 48K: 2,412 vs 3,746 tok/s.
  - Rejected for live KV. Next is a hybrid pool: live pages in R9700 segments, idle pages in GTT segments, relocated on resume (the pool has RelocateActivePage/RelocateColdPage).

*N-scaling.* Aggregate decode tok/s over N streams (`tools/nsweep.py`: conc_bench 512 tokens, reasoning off, warmed). Stock and split-exact ran at 8×262K; inverted at 8×128K (a disclosed config, because of R9700 VRAM).

| N | Stock | split-exact (19 layers) | Inverted, stock MTP policy | **Inverted + `MB_DRAFT_DEPTHS=3,3,3,1,0,0,0,0`** |
|---|---|---|---|---|
| 1 | 90.6 | 106.4 | 159.9 | **160.0** |
| 2 | 124.3 | 149.9 | 215.6 | **215.2** |
| 3 | 150.0 | 187.6 | 253.9 | **253.7** |
| 4 | 168.3 | 216.0 | 254.2 | **276.6** |
| 5 | 182.8 | 236.0 | ~244 | **266.0** |
| 6 | 191.3 | 248.5 | 240.3 | **284.4** |
| 7 | 197.9 | 255.5 | ~248 | **300.4** |
| 8 | 205.2 | 271.5 | 258.1 | **315.3** |

- **Per-request MTP depth on the inverted split** (`"spec"`):
  - N=2: AR 179, MTP-1 212, MTP-2 215, MTP-3 216.
  - N=3: AR 225, MTP-1 251, MTP-2 250, MTP-3 254.
  - N=4: AR 251, **MTP-1 271**, MTP-3 254.
  - N=5: **AR 266**, MTP-1 257, MTP-2 244.
  - N=6: **AR 289**, MTP-1 244, default 240.
  - N=7: **AR 303**, MTP-1 248.
  - N=8: **AR 320**, MTP-1 259, MTP-3 258.
- Crucible's server adapts drafts per step. At N=8 the default and MTP-3 both ran ~12 rows per pass (about 1 draft per stream); N=4 averaged 7 rows. **The unfused 32-row case (N=8×MTP-3) never occurs**, because the scheduler caps it.
- `CRUCIBLE_PACKED_ROWS` has no effect for this backend. The per-slot depth comes from the plugin's `BatchDraftDepth` (stock: 3 below 6 streams, 2 at 6–7, 1 at 8). `MB_DRAFT_DEPTHS` overrides it (non-exact only).
- **Raising the fused cap to 32 rows is not worth it here.** AR beats MTP at N≥5 even though the ≤16-row MTP passes are fused. On the split, a wider verify pass costs more than its accepted drafts return: more unique experts on the iGPU, and the MTP head on the R9700.
- Stock (iGPU) and split-exact are nearly indifferent between AR and MTP at N=8 (204 vs 205, 273 vs 272). Their depth policy needs no change.
- **Busy %.** iGPU sysfs `gpu_busy_percent` was 71% at N=1, 81–85% at N=2–4 and 89% at N≥5 on the inverted split, 94–99% on stock and split-exact. The R9700's sysfs counter reads a flat 100% whenever a queue is resident, so it's unusable; use rocprof for the R9700 (62.7% at N=4; 38.6% in 12K prefill). split-exact's R9700 reads 41–48%.

**Hybrid KV pool (05:00–06:10Z): live pages on the R9700, idle pages in iGPU GTT.**
- Enabled with `MB_KV_HYBRID=1 MB_KV_DEVICE=1 MB_KV_EXTRA_GIB=<GTT tier>` and the inverted split.
  - Pool segments below K (auto-sized from R9700 free memory, one kept spare; 25 × 402 MiB here) are allocated on the R9700. The rest (`MB_KV_EXTRA_GIB`; 61 segments at 24 GiB) go in iGPU GTT, and the R9700 reads and writes them through the working peer direction.
  - All segments stay allocated (no idle contraction).
- `KvPagePool::PromoteActivePages` moves any active page out of the GTT segments. When the R9700 segments have no free page, it first moves the least valuable cold page there (eviction-leaf order, then up each cached chain) out to GTT.
  - The copies and page-table rebinds use the pool's own shrink path (`CopyRelocatedPage` + `RebindSequences`, in `KvSegmentController::PromoteFastPages`).
  - It runs at step boundaries only: after admission, and at the start of each decode step and each prefill call. Copy-on-write and append paths hold page ids, so it never runs there.
- Correctness: lp1 logprobs are bitwise identical to the non-hybrid build.
- **Retention, 40 sessions of ~67K tokens** (~17 GiB of KV against ~9.8 GiB of R9700 tier):
  - Before: 0/30 resumed (cyclic LRU).
  - Now: **40/40 resumed fully cached, TTFT median 0.20 s (max 0.24 s)**. That includes ~2,110 page copies per resume (demote plus promote, ~430 MB each way).
  - Cold prefill always runs on R9700 pages: 18.8–19.0 s, against 35 s for the one session whose pages sat in GTT before the prefill hook.
  - Decode of resumed sessions at 67K depth: 135–168 tok/s, content-dependent and stable across repeats (session 0: 134.8/135.4; session 20: 150.8/150.9).
- Cost with the R9700 tier full of cold pages: prefill 3,801 / 3,692 tok/s at 12K/48K (−1.5%); decode N=1 160.5, N=4 250–255. A new page that lands in GTT during decode costs a 2-copy fix at the next step.
- Capacity is ~6.4 KB/token: 9.8 GiB of R9700 tier plus the GTT tier. 24 GiB gives ~5.3M tokens, or ~28 warm 188K sessions; 40 GiB gives ~44.

**Hybrid pool at 188K and rebalance (06:10–07:50Z):**
- **16 sessions of ~187K tokens** (~19 GiB of KV; 40 GiB GTT tier, 25 R9700 segments): 16/16 resumed fully cached, **TTFT median 0.47 s** (max 0.52 s); cold 62.6 s. MemAvailable stayed at 37.7 GiB.
- **Rebalance**, with the hybrid pool (24 GiB GTT), `MB_DRAFT_DEPTHS=3,3,3,1,0,0,0,0`, 8×262K. The R9700 KV tier is whatever VRAM the expert layers leave:

| Expert layers on R9700 | R9700 KV tier | N=1 | N=4 | N=6 | N=8 | Prefill 12K | 4×130K decode | 4×188K decode |
|---|---|---|---|---|---|---|---|---|
| 6 | 22 segments (~1.4M tokens) | 159.9 | 271.1 | 297.8 | 331.2 | 3,712 | 261.1 | – |
| **8** | 14 segments (~917K tokens) | 161.1 | **283.0** | 300.6 | **335.2** | 3,740 | **261.8** | **253.5** |
| 10 | 6 segments (~393K tokens) | 162.6 | 287.7 | 306.6 | 343.4 | 3,742 | **105.0** | – |

  - When live KV exceeds the R9700 tier, the overflow stays in GTT and the R9700 reads it over PCIe. With 10 layers, 4×130K (520K live) drops to 105 tok/s.
  - **8 layers is the recommended config.** Its R9700 tier covers 4 agents at the H4 median (4×188K = 752K live), and it beats 6 layers at short contexts: N=4 +4%, N=8 +1%.
  - 10 layers suits only live context totals under ~390K.
- **Ping-pong (two staggered half-batches): analysed and not built.**
  - Decode kernels here are weight-read and latency bound. AR step time at N=2 is 11.2 ms, against 15.9 ms at N=4: halving the rows saves only ~30%.
  - With the R9700 62.7% busy at N=4 (rocprof), two half-batches would cost each GPU ~1.4–1.6× its current per-step work. On the R9700 that is ~0.9–1.0 of the step, so perfect overlap would at best break even.
  - Rebalancing (above) and the depth policy raise throughput more directly.
- **Utilisation, recommended config** (8 R9700 layers, hybrid pool, depth policy; rocprof, 512-token conc run):
  - N=4 (265 tok/s under the profiler): R9700 58.6% busy (FastMqa 53, FrontDecode<5,6> 46, FrontDecodeGdp<6> 40 ms/s); iGPU 45.5% (ExpertProjection 259 ms/s over the 5/6/8-row variants).
  - N=8 (327 tok/s): R9700 57.5% (FrontDecode<5,8> 131, FrontDecodeGdp<8> 106, FastMqa 63); iGPU 48.9% (ExpertProjection<8,6> 283, SparseProjection 101).
  - The iGPU's sysfs `gpu_busy_percent` (85–89%) overstates it against rocprof.
  - Neither device is saturated. The rest is per-layer hand-off latency and launch overhead (~22K kernels/s on the R9700). Next levers: fewer launches (graph capture of the decode step, fusion) and gfx12 tuning of the 8-row FrontDecode/Gdp GEMVs that lead at N=8.

**Decode critical path at N=8 (07:30–08:10Z, recommended config):**
- Per-layer timeline (rocprof trace, one N=8 decode step): in each iGPU-hosted expert layer, the iGPU chain takes ~600 µs (ExpertProjection<8,6> 343–445 µs, SparseProjection 103–145 µs, GroupedDecode/WideQueue). The R9700 finishes its part of the layer in ~220 µs and waits.
  - The head screen `Coarse<8>` (~1.0 ms) runs after all layers with the iGPU idle.
- **The iGPU expert kernels are DRAM-bandwidth bound.** ExpertProjection median: 77 µs at 1 row (10 routed experts, ~7.7 µs each, ≈2 MB at ~260 GB/s); 135/173/220/259/306 µs at 2–6 rows; ~350–380 µs at 8 rows (~50 unique experts).
  - Kernel tuning on the iGPU side has little headroom. The lever is placement: more expert bytes on the R9700 (644 GB/s), which R9700 VRAM limits.
- Negative results (built, measured, default unchanged):
  - `MB_FRONT_WMMA_MIN=5`: 5–8-row trunk passes through the split-K WMMA kernel give N=1/4/6/8 160/205/210/251, against 161/283/301/335. At `=2`: 89/196/209/250. The per-row GEMV (FrontDecode) stays.
  - `MB_SCREEN_WMMA_MIN=2` (CoarseWmma for 2–8-row head screens) gives 134/239/262/303, against 162/275/302/338. Greedy output is identical (the screen only picks candidates for the exact rescore). Not adopted.

**R9700-first tuning round (08:00–09:00Z; user: R9700 busy % is the headline; iGPU load only where it adds tok/s):**
- **R9700 memory map** (recommended config; `MB_ALLOC_LOG`, allocation call sites):
  - Home expert arenas: 15.4 GiB.
  - KV tier: 14 × 402 MiB.
  - Decode trunk pack (k54): 1.75 GiB. Grouped Q8 matrices (head, indexer, MoE routing): 0.9 GiB.
  - **Prefill-only** weights: MXFP8 1.2 GiB plus GDP Q5 1.2 GiB.
  - Workspace: 1.43 GiB. Per-slot state: 8 × 212 MiB. Head-screen table: 0.4 GiB.
  - `--prefill` accepts only 16 or 0 for NemoChonk. Going from 8 to 4 streams frees ~0.8 GiB.
- **`MB_PREFILL_WEIGHTS_DEVICE=1`** (prefill-only arenas in GTT; the R9700 reads them over PCIe during prompt passes; peer access enabled before load): frees 2.35 GiB (6 segments). lp1 is bitwise identical.
  - Prefill cost: ~100 tokens 0.19 → 0.45 s; 640 0.24 → 0.51 s; 1.6K 0.48 → 0.70 s; 12K −6%; 48K −4%.
  - With 10 R9700 layers (12 segments, ~786K live tokens): **N=1/4/6/8 = 163 / 289 / 307 / 343**. 4×130K deep: 266.
  - Against the recommended config: +2% at N=4, +2.4% at N=8, at ~+0.2 s TTFT on short cache tails. A disclosed throughput-leaning option, not the default.
- **Layer choice:** per-layer iGPU expert cost at N=8, with all 28 expert layers on the iGPU (W1+W2 µs), ranges from 862 (layer 0) down to 431 (layer 22). Layers 0–7 are already heavy. The best possible 8 (0, 1, 2, 3, 4, 5, 16, 18) saves only ~90 µs per step, so the current placement stands.
- **Prompt mirror** (the 8 R9700 expert layers duplicated in GTT for prompts): 12.3 GiB of GTT for **+28% prefill** (12K 3,830 vs 2,999; 48K 3,767 vs 2,902). Decode unaffected. `MB_SPLIT_NO_PREFILL_MIRROR=1` trades it back.
- **R9700 power cap:** not changed. The hwmon cap files return EBUSY here, and at ~57% busy the R9700 waits on iGPU hand-offs rather than being power-limited.
- **Where the ceiling is:**
  - At N=8, 20 iGPU expert layers × ~500–600 µs of DRAM-bound expert reads (~260 GB/s) are a serial chain. The R9700 (57–59% busy by rocprof) waits on it.
  - The remaining structural lever is pipelining two half-batches (ping-pong) so the R9700 works on one while the iGPU reads experts for the other.
  - In this regime a half batch costs the iGPU ~64% of a full one (320 vs 505 µs), so per-layer time would drop from ~725 to ~640 µs: an estimated +10–15% at N=8, with the iGPU near 100%. That is a multi-day engine change (two in-flight decode passes, separate workspaces, a two-deep bridge).
- **iGPU footprint, recommended config:**
  - GTT 67.3 GiB = ~31 GiB routed experts (20 layers) + 12.3 GiB prompt mirror + 24 GiB hybrid-KV tier + small buffers.
  - The KV tier is tunable (it holds warm sessions beyond the R9700's ~917K tokens at 6.4 KB/token; 24 GiB ≈ 28 warm 188K sessions). Without the mirror and with an 8 GiB tier: ~43 GiB.
  - iGPU busy (rocprof): 45.5% at N=4, 48.9% at N=8, with no competing work.
- **Ping-pong, refined estimate (09:20Z): not built; predicted loss.** This corrects the +10–15% estimate above, which compared only the expert kernels at 4 vs 8 rows.
  - Measured per iGPU-hosted layer at N=8: the iGPU chain is ~600 µs (ExpertProjection<8> 382 + SparseProjection<8> 124 + ~95 µs fixed per-call work). The R9700's post-join and hand-off add ~125 µs, so each layer takes ~725 µs.
  - A 4-row half costs the iGPU ~390 µs (ExpertProjection<4> ~250, SparseProjection<4> ~70, fixed ~80–95; fewer experts are shared across rows). Two halves therefore cost ~780 µs per layer, more than a whole layer takes today.
  - The R9700-only parts stretch as well. Estimated step at N=8: ~28 ms against 23.9 ms, ≈ −15%.
  - The only hideable slack (~125 µs post-join per layer) sits on a true data dependency: the next expert layer's early-start input.
  - Conclusion: decode at N=8 is at this architecture's ceiling (iGPU expert reads at DRAM peak, placement near-optimal). Further gains need a model-side lever (e.g. lower-bit experts for the iGPU-hosted layers, a quality change) or different hardware.

**Cross-box expert layers over USB4: roofline (09:45Z; coordinator: model first, build only on a clear win). Not built.**
- **Measured:** `tools/usb4_rtt.py`, stdlib echo bound to the thunderbolt-net addresses only; ai-02 → ai-01; 2,000 iterations; torn down afterwards.
  - Both cables have a **~130 µs p50 floor even at 64 B**, with a second mode at ~310–340 µs.
  - The N=8 per-layer payload (FP32 down rows 24 KB each way) takes **310–340 µs p50 (p99 ~400–410)**, except TCP on cable 1, which held 130 µs.
  - UDP fragments at MTU 1500 (max 65,522). No ethtool coalescing control exists (thunderbolt-net); the floor is driver and interrupt latency, outside the guardrails.
- **Model per iGPU-hosted layer at N=8** (today: iGPU chain ~600 µs, layer ~725 µs; R9700 experts at 8 rows ~210 µs; host/GPU hand-offs on both boxes ~80 µs):
  - Whole layer on ai-01's R9700: 310–340 + 210 + 80 ≈ 600–630 µs. Break-even to slightly worse, with a worse tail. At the 130 µs floor it would be ~420 µs (~+10%), but the floor doesn't hold reliably at 24 KB.
  - Expert-parallel split (about 28% of experts remote, balanced): ~460 µs per side, ~+13% at p50 in theory. Realistically ~5–8%: RTT tails and per-step routing imbalance hit 20 layers every step, and partial-mix combining changes summation order (numerically equivalent).
  - N=1 would regress unless it adapts: its iGPU chain (~180 µs) is shorter than one RTT.
- **Verdict:** no clear win. A multi-day change (a network hand-off in the decode pass, with GPU-side waits on host flags, plus an expert server on ai-01) for ≤ ~8% realistic at N=8, while it would occupy ai-01's R9700. The user may want that card for decision, TTS and STT models. This remains an option only.

**Jan 1 afternoon: the user asked whether more R9700 use could still raise tok/s.**
- **Higher concurrency** (recommended config at 16×64K, disclosed; AR at N≥5):

| N | Aggregate | Per stream |
|---|---|---|
| 8 | 337.4 | 42.1 |
| 12 | 287.9 | **24.0** |
| 16 | 334.7 | **20.9** |

  - No aggregate gain above 8, and per-agent speed drops well below the ~40 tok/s line. Not pursued.
- **Fractional per-layer expert split (roofline):** give every expert layer a fraction f of its experts on the R9700, instead of 8 whole layers there.
  - Inputs, all measured: iGPU ~10 µs per unique expert read (W1+W2) + ~95 µs fixed per layer; R9700 ~4 µs per expert + ~30 µs fixed; R9700 mixer ~220 µs at 8 rows; post-join ~125 µs; ~50 unique experts per layer at 8 rows and ~25–30 at 3–4.
  - Calibration: 20 × 725 + 8 × ~545 + ~5.0 ms other = 23.9 ms per step at N=8, matching the measured 335 tok/s.
  - With the same R9700 expert bytes (f ≈ 0.29): per layer ≈ max(iGPU 452, R9700 307) + 125 = 577 µs over 28 layers, a step of ≈ 21.2 ms.
  - Predicted: **N=8 +~13% (~378), N=4 +~10–12% (~313), N=1 +~9% (~175)**.
  - With the 10-layer memory budget (f ≈ 0.36): N=8 +~19%. A balanced f ≈ 0.49 would give +~30%, but needs ~9 GiB more R9700 VRAM.
  - Routing imbalance (uniform routing, ±~3 experts per side per step) costs little, because the R9700 side keeps ~145 µs of slack.

**Fractional per-layer expert split, `MB_FRACSPLIT` (Jan 1, 19:30–21:00Z; user: "build it").**
- **Mechanism:**
  - The expert layers in `MB_SPLIT_LAYERS` are adopted on the iGPU with every expert. For each of those layers, the experts with `((id*211)&511) < MB_FRACSPLIT` are also copied to the R9700, and their home-table entries are repointed.
  - Decode: the R9700 runs its resident experts' routes in the stock W1/W2 path, with the others masked to padding. The iGPU's early-start chain masks the R9700's experts and skips its MixNorm.
  - Join: `MbFracMerge` takes the iGPU's per-route outputs for its own routes (16-byte peer reads), then the stock MixNorm runs on the R9700. Each route comes from exactly one device, so the mix order and BF16 points are unchanged.
  - Skip semantics needed no kernel changes: out-of-range ids form the padding group in GroupKernel/DecodeGroup/ExpertBody and the W2 clear path. In frac mode a per-TU device flag skips those zero-writes. That is bitwise identical to the add version (greedy identical), but gave no speedup: it wasn't on the critical path.
  - Layers outside `MB_SPLIT_LAYERS` stay whole on the R9700 (hybrid placement K). Prefill is unchanged and lp1 is bitwise identical to the recommended build. Greedy is coherent and correct, diverging within 2–120 chars (different devices compute different experts: numerically equivalent).
- **Results** (8×262K, hybrid KV 24 GiB GTT tier, `MB_DRAFT_DEPTHS`; N=8 per-stream min in brackets; "pfw" = `MB_PREFILL_WEIGHTS_DEVICE=1`):

| Config | R9700 KV tier | N=1 | N=4 | N=8 | 4×188K | ~640-tok prefill |
|---|---|---|---|---|---|---|
| Recommended (8 whole R9700 layers) | 14 segments | 161 | 283 | 335 (42) | 253.5 | 0.24 s |
| frac 146/512 on all 28 | 14 | 157.3 | 293.7 | 355.9 (44.4) | – | ~0.24 s |
| **E: 2 whole + 120/512 on 26** | 13 | **164.9** | **285.2** | **353.3 (44.1)** | **256.0** | 0.30 s |
| C: 4 whole + 85/512 on 24 | 14 | 166.4 | 286.1 | 343.2 (42.8) | – | – |
| A: 174/512 on all + pfw | 14 | 160.3 | 304.3 | 369.3 (46.1) | – | ~0.5 s |
| **D: 2 whole + 148/512 + pfw** | 14 | **167.5** | **301.1** | **363.7 (45.4)** | **261.4** | 0.50 s |
| B: 210/512 on all + pfw (small KV tier) | 6 | 173.0 | 315.0 | 383.7 (47.9) | **48.7** (12/stream) | ~0.5 s |

- rocprof, frac 146 at N=8 under the profiler: R9700 **67.6%** busy (was ~57%), iGPU 57.1%. The iGPU-hosted layer dropped from ~725 to ~617 µs. The iGPU expert chain is still the critical path, and the R9700 finishes its share ~240 µs earlier, so a larger R9700 share helps until VRAM (the KV tier) runs out.
- B shows the limit: with only ~393K live tokens on the R9700, deep multi-agent decode collapses (4×188K: 48.7 tok/s). It fits only light-context use (4×90K: 288).
- **Proposed configs:**
  - Default: **E** (2 whole + 120/512). It beats the recommended config at every N (+2.5% N=1, +1% N=4, +5.5% N=8, +1% deep) with no prefill trade.
  - Throughput option: **D** (+4% / +6% / +8.6%, deep +3%, but ~+0.25 s short-tail TTFT from prefill weights in GTT).
  - Light-context option: B (+7% / +11% / +15%; never for deep multi-agent).

**Fractional split: finer sweep and short-tail TTFT (Jan 1, 20:00–21:20Z).**
- Sweep around D, all with prefill weights in GTT (bars: deep 4×188K ≥ D's 261; N=8 per-stream ≥ 40):

| Config | R9700 KV tier | N=1 | N=4 | N=8 (min/stream) | 4×188K |
|---|---|---|---|---|---|
| **D: 2 whole + 148** | 14 segments | 167.5 | 301.1 | 363.7 (45.4) | **261.4** |
| F: 3 whole + 135 | 13 | 156.5 | 299.5 | 363.1 (45.3) | 260.7 |
| G: 2 whole + 160 | 11 | 166.3 | 297.7 | 370.4 (46.2) | **188.2** |
| H: 2 whole + 175 | 8 | 162.6 | 310.5 | 375.9 (46.9) | **68.8** |

  - Below ~12–13 R9700 KV segments, deep multi-agent decode collapses: live KV spills to GTT. **D stays the agent default** (coordinator ruling).
- **Adaptive small-prefill (`MB_NATIVE_MIN_ROWS`):** prompt passes below the threshold skip native prefill and take the trunk-weight path. That path fails on gfx1201 in this build (redacted engine error on the first 637-token prefill, HTTP 503), the same breakage seen earlier with `native_prefill=off`. Not usable without repairing that path.
- **Per-arena prefill weights in GTT (`MB_PFW_ARENAS`)**, on E's layout (2 whole + 120, 16 segments):
  - Scaled only: 640 tokens 0.39 s, 1.6K 0.62 s, warm 12K+1.3K 0.60 s.
  - GDP only: 0.35 / 0.55 / 0.50 s.
  - Against none (E: 0.30 / ~0.5 / ~0.43 s) and both (D: 0.50 / 0.70 / 0.67 s).
  - Even a ~100-token pass pays +0.26 s with both arenas in GTT: the R9700 reads GTT at roughly 9 GB/s, once per pass. Per-pass staging would pay the same.
  - **Conclusion:** D-level decode with E-level short-tail TTFT is not reachable by placing prefill weights. Keep D for agent loops and E for chat (E meets the ≤0.30 s / ≤0.45 s targets).

**Vision on the split engine (Jan 1, 21:49–22:04Z). User direction: "Vision is a part of our setup."**
- Serving E without `--no-vision` works as shipped, but the vision tower's 3.11 GiB of weights and its 528 MiB workspace land on the trunk device (R9700). The R9700 KV tier then drops from **13 to 4 segments**, below the deep multi-agent floor.
- Fix: `MB_VISION_AWAY=1` (inverted mode only).
  - The vision tensors go into the expert device's (iGPU) arena, the same `Reserve` pass the remote experts use.
  - Peer access is enabled so the R9700 runs the encoder and reads those weights over PCIe. Only the 528 MiB workspace stays on the R9700.
  - Result: **12 R9700 KV segments**.
  - Plugin `inv-Evis-0101.so`, sha256 3da0fbf47080f5ee….
- Checks on **E+vision** (2 whole + 120/512, hybrid KV with a 24 GiB GTT tier, depth policy):
  - Synthetic probe: correct ("blue background, red circle left, white digit 7, green square right"), 0.8–2.1 s.
  - airball `switch-permissions-1280.png` (984×131): the description names the heading, the on-state toggle, the label and the helper text exactly (4.5 s, 431 reasoning tokens).
  - lp600 ×3: top-1 matches, top-20 overlap 20/20, max |Δlogprob| 0.0 against the text reference.

| | R9700 KV segments | N=1 | N=4 (min/stream) | N=8 (min/stream) | 4×188K | 640-token prefill | warm 12K+1.3K TTFT |
|---|---|---|---|---|---|---|---|
| E, no vision | 13 | 165 | 285 | 353 | 256 | 0.30 s | ~0.43 s |
| **E + vision (`MB_VISION_AWAY=1`)** | 12 | **165.1** | **292.7** (73.0) | **353.9** (44.2) | **256.2** (64.0) | 0.24–0.30 s | 0.436 s |

- Footprint: R9700 VRAM 32.3 of 34.2 GB used; iGPU GTT 76.3 GB used (experts + vision weights + the 24 GiB KV tier). Cold 12K prefill 3.13 s (3,847 tok/s).
- Vision costs nothing measurable in decode or TTFT. It is on by default for the deployed Nano configs from now on (standing requirement).

**Full 26 on E+vision at N=8, high effort (Jan 1, 22:04–22:52Z; admitted as `MB-R3/byok/v31-nano-splitE-vis-high-n8-strix`).**
- **24/26** scored. Both failures are coordinator-resolved model failures:
  - plan-dashboard-waves-v2: ignored-existing-state, ruling (A).
  - design-alethiometer-gear-mesh: wrong-domain-rule, ruling (A). Judge gpt-5.6-sol hit its 128-action budget in all 4 attribution attempts; that is a judge-harness issue to fix later.
- Wall 47.7 min; verified median 638 s (IQR 393–1112). 412/412 requests HTTP 200.
- Against stock Nano high on the same Strix v31 harness (N=4): 24/26, 94.1 min wall, median 597 s. Same pass count, about 2× faster wall time, per-task time ~7% higher at twice the concurrency.
- Two earlier attempts are preserved ungraded in owned state: mbr7-v31-nano-fracD-high-n8-full26 (switched to E) and mbr7-v31-nano-fracE-high-n8-full26 (vision off). Both were stopped on user decisions.

**Vision equivalence and image-task variance (Jan 1–2).**
- Greedy T=0, thinking off, "list every visible text", on 4 task images (`tools/image_lp.py`): stock Crucible (iGPU, vision on) and E+vision give **identical text** and identical prompt token counts on all 4. So do E+vision with the encoder weights on the R9700 and two passes of each config. The chat endpoint offers no logprobs, and the stock binary has no embedding dump, so greedy-text identity is the proxy.
- Airball image tasks (v31 r53 harness):

| Condition | Passes | Details |
|---|---|---|
| E+vision, 2 repeats | 1/6 | connect-previs-v2 passes in r2 |
| Stock control | 0/3 | — |
| r5b stock | 1/3 | single repeat |

  The same near-misses recur everywhere (voxel-v2 rings 2/4; shared-switch reuse/quality), so this is variance, not a split regression.

**R9700 power-cap sweep, E+vision (Jan 2, `tools/pwsweep.py`, `receipts/pwsweep-Evis.jsonl`).** GPU hwmon power (no wall meter); single runs.

| Cap | N=1 | N=4 | N=8 | R9700 W at N=8 | tok/J at N=8 | 640-token prefill | 12K prefill |
|---|---|---|---|---|---|---|---|
| 300 W | 165.6 | 286.4 | 355.7 | 257 | 1.03 | 0.23–0.28 s | 3.14 s |
| 270 W | 165.0 | 285.4 | 353.6 | 260 | 1.02 | 0.23 s | 3.15 s |
| 240 W | 163.8 | 282.9 | 349.5 | 236 | 1.07 | 0.23 s | 3.16 s |
| 210 W | 161.3 | 279.2 | 345.2 | 205 | 1.17 | 0.23 s | 3.17 s |

- No knee inside the allowed 210–300 W range. The 210 W floor costs ~3% decode and saves ~50 W (+13% tok/J). Prefill doesn't change. The iGPU draws ~54–89 W regardless.
- The cap was restored to 300 W. hwmon's power1_average lags, so the short windows are ±10 W.

**Co-residence with the Clanker voice/decision stack (Jan 2).** See `benchmarks/michael/executor/hybrid-engine/colocation/README.md`.
- Decider on the iGPU, R2T2 STT on the NPU, Kokoro TTS on CPU, all next to E+vision.
- Idle stack: no measurable Nano cost. Simulated call load: −4% / −6% / −6% at N=1/4/8, N=8 per-stream 41.9 tok/s, TTFT +0.02 s.
- Under Nano load: decider 100 → 157 ms, STT +20–30%, TTS RTF 0.13 → 0.17.
- Memory: iGPU GTT 86.6 GB used; MemAvailable 26 GiB.
- Chinese: coherent and correct; the voice round trip works.
