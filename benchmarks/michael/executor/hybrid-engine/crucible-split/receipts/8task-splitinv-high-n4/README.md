# Quality checkpoint: 8-task at N=4, high effort, inverted Nano split (Jan 1, 07:10–07:27Z)

**Condition (own row, never pooled):** Crucible v0.63.0 + mb-split-INVERTED plugin `inv-rec-0107.so`
(sha256 03cfa53bb61a3ab4…; patch at 8db69dbf/45b83973 plus a no-op `MB_FRONT_WMMA_MIN`, unset).
- Placement: trunk, KV tier and 8 expert layers on the R9700 (`MB_SPLIT_LAYERS=8-27`); the other 20 expert layers on the iGPU.
- Hybrid KV pool with a 24 GiB GTT tier. `MB_DRAFT_DEPTHS=3,3,3,1,0,0,0,0`.
- Serve args: `--ctx 262144 --streams 4 --no-vision --conversation-cache-mib 4096 --memory-reserve-gib 1`. None of the 8 tasks uses images.
- Numerics are numerically equivalent to stock, not byte-identical (gfx12 WMMA in the trunk).
- Model on ai-02 at 127.0.0.1:8790, reached through `effort_proxy_v2` (high) on 100.102.141.104:8772.
- Harness on ai-01 (N=4) via `mb_dispatch.py` and the cross-host queue on ai-02 :8805. Safety proof `mbr7-v31r5j-safety`.

**Attempt 1** (`mbr7-v31-nano-splitinv-high-n4`, 07:10:18Z): harness refusal, no model calls. All 8 slots raised `current-source native safety required`.
- ai-01's `/srv/mbench/repo` is at 1955776dc. The proof was sealed at 158692a0, and its source differs only in `benchmarks/michael/curriculum/vision_controls.py`.
- No passing proof exists for 1955776dc: the r5k reseal attempts failed on the grader, which is parked for r5.3.

**Attempt 2** (`…-a2`, 07:11:42–07:26:40Z): run on the exact sealed source.
- Fix: that one file was temporarily restored to its 158692a0 content on ai-01 (sha256 08b6ef90…), with a backup in /root.
- The 1955776dc content (98086062…) was put back right after the run.

| Task | Stock N=1 (8-task, high) | Stock N=4 (full-26 run, high) | **Split-inverted N=4** |
|---|---|---|---|
| sr-temporal-assay | 92 | 142 | **128** |
| research-cs-speech-stack-v4 | 162 | 238 | **193** |
| research-admin-auth-choice | 126 | 159 | **114** |
| cs-mismatch-stage-authority-v2 | 158 | 225 | **166** |
| plan-pa-wave2-ownership | 358 | 364 | **377** |
| validator | 230 | 772 | **402** |
| kirkland-compose-adoption | 525 | 893 | **393** |
| vhs-room-registry-sync-v2 | 899 | 2,331 | **537** |
| **Pass / median / sum (s)** | 8/8 / 196 / 2,550 | 8/8 / 301 / 5,124 | **8/8 / 285 / 2,310** |

All times are active seconds. The stock N=4 times come from a larger concurrent run (full-26), so that column is indicative only.
- Wall time for the split-inverted run: **15 min for all 8**, running 4 at a time.
- Engine health:
  - 109/109 chat completions returned HTTP 200.
  - 279 tool executions with 0 failures; 0 error events in the CLI session logs.
  - The longest reasoning traces (39–55K chars) are coherent, with a 60-gram uniqueness of 1.0: no loops, no garbled text.
  - Largest single completion: 15,125 tokens.
- Receipts: `attempt{1,2}-dispatch.json`, `attempt{1,2}-cohort-ai-01.log`, `proxylog-…jsonl.gz`. The full owned roots are on the Mac.
