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
| H1 | Parked hot set on the R9700 (trunk, KV, shared expert, MTP head); cold experts on the iGPU; only activations cross PCIe | yes | Small-message (4–64 KB) iGPU↔R9700 round-trip latency and per-layer sync cost, repeated many times per step; roofline with measured numbers. Bulk bandwidth only matters for load and re-placement time. | High: with a BF16 trunk ~40 → ~17 ms/token (~2x decode before MTP); smaller if H0 already uses a quantized trunk. Deciding number: 72 sublayers × ~2 handoffs per step at 20–50 µs each = 3–7 ms per step. | partly measured | Bulk link (ai-02, Dec 30, executor): **PCIe Gen4 x4, 7.2 GB/s H2D, 7.0 GB/s D2H**. The DPM table was right; sysfs Gen5 x16 was misleading. Handoff latency: not yet measured. | Confirms parking. Streaming the 9 GB trunk per token would take ~1.25 s (<1 tok/s); Radiance's one-card mode was skipped for this reason. A ~25 GB parked set loads in ~3.5 s. The remaining H1 question is per-layer handoff latency. |
| H2 | Workload-derived hot routed experts added to the parked set | yes | Routing skew from a replay of approved sessions: hit rate of the top experts that fit in ~14 GB, on a held-out split | Medium: depends on skew; ~1.2 GB of expert reads per token, so it matters most after H1. | open | — | — |
| H3 | Draft/MTP head tuned to the user's sessions | yes | Native MTP acceptance rate and accepted length on held-out sessions | Medium: large if native acceptance on agent/coding text is low. | open | — | — |
| H4 | Agent-loop prefix cache (turns and shared system prompt/tool schema) | yes | Offline: prompt-token reuse across consecutive calls in Copilot traces | High | **measured (offline)** | See H4 result below | **High: a prerequisite, not an option.** Without reuse, agent loops are unusable locally. The incremental upside over a per-slot cache is retention: idle gaps, sub-agents and multi-session slots, plus an SSD tier. |
| H5 | R9700 power-cap profiles | yes | tok/s and energy per task vs a `power1_cap` sweep on a fixed probe | Low–medium: energy and noise, little speed. | open | — | — |
| H6 | Router bias toward resident experts | no (lossy) | Hit-rate gain vs bias strength offline, then tune pass rate | Unknown: only interesting if H2's hit rate is low. | open | — | — |
| H7 | Trunk requant (e.g. Q8/INT4) | no (lossy) | Bytes per token and tok/s on a probe, then tune pass rate vs the BF16 trunk | Medium–high speed; quality is the question. May already be what H0 does. | open | — | — |
| H8 | Flash 2-bit, layer (pipeline) split across both boxes over USB4 | yes vs a single reference engine on the same weights | USB4 message latency/throughput microbench for hidden-state-sized messages; cost model for pipeline vs expert-parallel split | Unknown. Pipeline ≈ one message per boundary per step (~2 ms/step); expert-parallel ≈ ~95 per step (~75 ms). Opens a bigger model rather than a speedup. | open | — | — |
| H10 | Flash Q2_K fully resident on ai-02: iGPU + R9700 (~156 GiB), parked hot set on the R9700 (trunk, shared expert, hot experts, MTP head), cold experts on the iGPU, no SSD streaming; only activations cross the 7 GB/s link | yes vs H0-F on the same Q2_K weights | Memory-fit plan first: 147 GiB of weights leaves ~9 GiB across both devices for KV, compute buffers and runtime overhead. Find the largest context that fits; then decode/prefill vs H0-F. | High if it fits: H0-F is SSD-bound (~11 tok/s decode, ~100–145 prefill). Resident weights remove the SSD path. A roofline of ~8 GB read per token at iGPU bandwidth is ~30 tok/s before MTP, or ~3x H0-F, and more with the parked set on the R9700. Prefill should improve most. Main risk is fit: context may be limited, as the 262K/38.7 GB failure hints. | open | — | — |
| H9 | Placement stability: one fixed hot set covers most calls | n/a (measurement) | From routing stats over approved replays: hit rate of a single fixed hot set vs a per-window, per-session and per-work-type optimum; how often re-placement would pay for its reload time | Decides whether H1/H2's parked set can stay fixed. If coverage is stable, it is a simple startup placement; if not, scheduled re-placement by work type. | open (needs the profiler hook) | — | — |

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
| next | H1 handoff-latency microbench | Biggest decode upside; cheap once the hardware slot opens. | — |
