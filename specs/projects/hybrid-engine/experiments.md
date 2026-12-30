# Hybrid engine experiment log

A living log. Each hypothesis gets a quick measurement first, then a result and an opportunity estimate. The next experiment is the open one with the highest expected upside per hour of effort. Findings are opportunities, not pass/fail. Receipts live in `Kixantrix/vhs-models` `hybrid-engine/receipts/` (AC-HE-001).

Upside estimates below are rooflines from the spec's numbers, not measurements; replace them as results arrive.

## Reference

| ID | Config | Box | Result | Receipt |
|---|---|---|---|---|
| H0 | Bake-off winner, best published config, draft/MTP on | ai-02 | pending bake-off | — |

## Hypotheses

| ID | Hypothesis | Lossless? | Quick measurement (cheapest first) | Upside estimate (before measuring) | Status | Result | Opportunity |
|---|---|---|---|---|---|---|---|
| H1 | Trunk + KV on the R9700, experts on the iGPU | yes | PCIe R9700↔host throughput/latency microbench; per-layer handoff cost; roofline with measured numbers | High: with a BF16 trunk, ~40 → ~17 ms/token (~2x decode before MTP). Smaller if H0 already uses a quantized trunk (~11 → ~5 ms). Sync over 72 sublayers on a possibly Gen4 x4 link is the main unknown. | open | — | — |
| H2 | Workload-derived hot experts on the R9700 | yes | Routing skew from a replay of approved sessions: hit rate of the top experts that fit in ~14 GB, on a held-out split | Medium: depends on skew; ~1.2 GB of expert reads per token, so it matters most after H1. | open | — | — |
| H3 | Draft/MTP head tuned to the user's sessions | yes | Native MTP acceptance rate and accepted length on held-out sessions | Medium: large if native acceptance on agent/coding text is low; small if it is already high. | open | — | — |
| H4 | Agent-loop prefix cache (turns and shared system prompt/tool schema) | yes | Offline: fraction of prompt tokens shared with the previous turn in Copilot traces; whether H0 already caches | High for TTFT in agent loops when reuse is high and H0 doesn't cache. | open | — | — |
| H5 | R9700 power-cap profiles | yes | tok/s and energy per task vs `power1_cap` sweep on a fixed probe | Low–medium: energy and noise, little speed. | open | — | — |
| H6 | Router bias toward resident experts | no (lossy) | Hit-rate gain vs bias strength offline, then tune pass rate | Unknown: only interesting if H2's hit rate is low. | open | — | — |
| H7 | Trunk requant (e.g. Q8/INT4) | no (lossy) | Bytes per token and tok/s on a probe, then tune pass rate vs the BF16 trunk | Medium–high speed; quality is the question. May already be what H0 does. | open | — | — |
| H8 | Flash 2-bit, layer (pipeline) split across both boxes over USB4 | yes vs a single reference engine on the same weights | USB4 message latency/throughput microbench for hidden-state-sized messages; cost model for pipeline vs expert-parallel split | Unknown. Pipeline ≈ one message per boundary per step (~2 ms/step); expert-parallel ≈ ~95 per step (~75 ms). Opens a bigger model rather than a speedup. | open | — | — |

## Picks

| Date | Experiment | Why it was picked (expected upside per hour) | Outcome |
|---|---|---|---|
| — | H1 microbench + H4 trace analysis (proposed first) | Both are cheap (a microbench and an offline script) and have the largest roofline upside. | — |
