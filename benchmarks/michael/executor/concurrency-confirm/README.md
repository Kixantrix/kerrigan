# Concurrency confirm runs and Nano effort profiles (2026-12-30)

All files are metadata only: no prompts or outputs.

| File | What |
|---|---|
| `proxylog-*.jsonl.gz` | `effort_proxy_v2` per-request timing and usage. No content. |
| `metrics-*.log.gz` | Engine `/metrics` scrapes (Paiton vLLM, Crucible). |
| `mac-headroom.log.gz` | Mac CPU/RAM while Glimmer N=4 and Nano high N=4 co-ran. |
| `nano-*-profile.jsonl` | Per-task `task_profile.py` output (tokens, turns, tool calls, time split). |
| `memrec-parity-v31b.summary.json` | Strix harness slice memory for the v31 parity control. |
| `m5f-smoke.txt` | Mistral 5 Flash ds4 smoke. See `../mistral5-flash/NOTE.md`. |

The `mbr3-byok-v30` runs used the Mac harness (v30); `mbr7-v31` runs used the Strix harness (v31).
Timings compare only within one harness host. Pass rates compare across hosts.
