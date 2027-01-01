# Quality checkpoint: 8-task at N=8, high effort, fractional split config D (Jan 1, 21:17–21:33Z)

**Condition (own row, never pooled):** Crucible v0.63.0 + mb-split-INVERTED plugin `inv-D-0101.so` (sha256 cac9a11079c49494…, patch at 4a0ab136).
- Placement: `MB_SPLIT_LAYERS=2-27`, `MB_FRACSPLIT=148` — 2 whole expert layers plus 148/512 experts of each of the other 26 on the R9700, with every expert in iGPU GTT.
- `MB_PREFILL_WEIGHTS_DEVICE=1`; hybrid KV pool with a 24 GiB GTT tier (14 R9700 segments); `MB_DRAFT_DEPTHS=3,3,3,1,0,0,0,0`.
- Serve args: 8×262144, `--no-vision` (no image tasks).
- Numerics are numerically equivalent to stock, not byte-identical.
- Model on ai-02 behind `effort_proxy_v2` (high) on :8772. Harness on ai-01 with 8 workers via the cross-host queue. Safety proof `mbr7-v31r53-safety`; no source restore needed.

| Task | Active s |
|---|---|
| research-admin-auth-choice | 321 |
| sr-temporal-assay | 322 |
| cs-mismatch-stage-authority-v2 | 406 |
| research-cs-speech-stack-v4 | 481 |
| plan-pa-wave2-ownership | 571 |
| validator | 640 |
| kirkland-compose-adoption | 746 |
| vhs-room-registry-sync-v2 | 926 |
| **8/8 pass; median 526; sum 4,413; wall 15.5 min (all 8 at once)** | |

- For comparison: the recommended config at N=4 finished 8/8 in 15 min wall (two waves of 4), median 285 s and sum 2,310 s. Stock N=1: median 196 s, sum 2,550 s (sequential, ~42 min wall).
- At N=8 each agent runs slower (~45 tok/s against ~70 at N=4), so per-task time roughly doubles, but all 8 run together.
- Engine health: 119/119 chat completions HTTP 200; 271 tool executions with 0 failures; 0 error events; long reasoning traces coherent (60-gram uniqueness ≥ 0.998); largest completion 20,224 tokens.
