# Hybrid-engine overnight receipts (2026-12-30/31)

Results and their reading are in `specs/projects/hybrid-engine/experiments.md` ("Overnight Dec 30–31").

| Kind | Files |
|---|---|
| Tool sources | `h1_handoff.cpp` (H1 HIP microbench), `h2_route.cpp` (libllama routing capture), `h2_analyze.py`, `conc_bench.py`, `tc_retention.py`, `ttm_drain.sh` |
| H1 | `h1-ai01*.jsonl` |
| H2 | `h2-train.json.gz`, `h2-test.json.gz` (per-layer × expert counts, gen/ctx), `h2-analysis.json`, `h2_run.sh` |
| Track A | `ta-bench.jsonl` (llama-bench), `ta-server.jsonl` (llama-server N=1/4), `ta-vk.jsonl` (Vulkan), `cr-conc.jsonl` (Crucible baseline, same client) |
| Track B | `m5f-llama-sweep.jsonl` (original sweep: OOM), `m5f-sweep2.jsonl` (D0/D2/D3) |
| Track C | `tc-frontier.jsonl`, `tc-depth.log.gz`, `tc-depth-1m-code-edit-a2.json`, `tc-retention.jsonl` |
| Logs | `mb-guard.log` (guard tests), `ai01-overlap.log` |

H8 E1c (`h8.jsonl`) and the Vulkan Flash attempt live on ai-02, which has been down since ~10:12Z. They will be added after its
power cycle.
