# R9700 campaign summary (Dec 29–30, 2026)

These are tune-mode results on the Copilot CLI bring-your-own-model harness (v30, parallel tool calls on), with a full-26 confirm for Glimmer. Every run was driven from the Mac with grading on the Mac. Evidence: `benchmarks/michael/executor/r9700-campaign/` (README, byok-results.json).

## Hardware as tested

- **One Radeon AI PRO R9700 per Strix box:** 31.9 GiB, gfx1201.
  - Its host link is **PCIe Gen4 x4, measured at about 7 GB/s** each way; the sysfs "Gen5 x16" reading was misleading.
  - So whatever runs on the R9700 has to stay resident on the card. Streaming weights to it every token doesn't work.
- **Strix iGPU:** 124 GiB GTT at about 256 GB/s.
- **USB4 between the boxes:** 2 cables, about 9 Gb/s each and about 19 Gb/s together. The BIOS host-to-host setting that would speed this up hasn't shipped yet (both boxes are on BIOS 3.06).

## Results

| Setup | Engine | Decode | Your tasks (Copilot CLI) |
|---|---|---|---|
| **Muse Glimmer 1.5, one R9700, 240 W** | Paiton (vLLM + HIP kernels, 3-bit + DFlash2) | ~264–274 tok/s code, ~118 prose; 3,500 tok/s 8K prefill | **Full 26: 23/26 (88%), median 26 s.** 8-task: 8/8 at 24 s (low effort), 8/8 at 38 s (medium). 4 agents at once: 8/8 in 111 s |
| Qwen3.8 Flash-Next, iGPU (current ai-02) | Halogen | ~90 tok/s | Full 26: 24/26, median 214 s. 8-task: 8/8 at 189 s |
| Mistral 5 Nano, iGPU | Crucible | 85–95 tok/s; ~2,840 tok/s prefill | 8-task: 8/8 at 165 s (low), 8/8 at 197 s (high) |
| Flash-Next, iGPU | Crucible | 105 code / 61 prose | 8-task: 4/8. **Not a replacement** |
| Flash-Next across iGPU + R9700 | llama.cpp multi-device | ~25 tok/s | Not competitive |
| **Muse Glimmer 1.5, Mac (M5 Max)** | Splash | 175 code / 66 prose | 8-task: **8/8 at 49 s (medium)**, 6/8 at 30 s (low) |
| Qwen4-35B-A3B, Mac (current) | MTPLX | 181 tok/s (warm) | 8-task: 6/8 at 93 s (old bench client, not Copilot CLI) |
| DeepSeek V4.1 Flash 1214, both boxes (earlier) | StrixFold | ~49 tok/s real | Full 26: 25/26, median 522 s |
| Claude Sonnet 5.5, cloud (reference) | — | — | Full 26: 25/26, median 26 s |

### Glimmer on one R9700 with several agents and long context (Paiton, 240 W)

A follow-up turn adds about 1.3K new tokens to an already cached prompt.

| Setup | First token from scratch | First token on a follow-up | Decode |
|---|---|---|---|
| 1 agent, 128K | 57 s | 1.1 s | 239 tok/s |
| 1 agent, 256K | 151 s | 1.8 s | 204 tok/s |
| 4 agents, 192K each | 251 s typical | 3.9 s | 374 tok/s total |
| 8 agents, 128K each | 262 s typical | 5.0 s | 461 tok/s total |

### R9700 power limit (Glimmer)

| Limit | Code tok/s | Energy per token | Prefill tok/s | Max junction temp |
|---|---|---|---|---|
| 300 W (stock) | 271 | 1.10 J | 3,521 | 82 °C |
| 240 W | 264 | 0.90 J | 3,270 | 72 °C |
| 210 W (driver minimum) | 256 | 0.80 J | 3,038 | 68 °C |

- **Agreed default: 240 W.** With several agents at once, 210 W loses about 20% of total throughput.

## Other findings

- **Two models on one box don't slow each other:** Glimmer on the R9700 with Flash-Next or Nano on the iGPU of the same box.
- **Prompt reuse across your 45 Copilot sessions:** a typical call sends a 188K-token prompt but adds only about 1.3K new tokens, and 91% of prompt tokens come from cache.
  - Prompt caching matters more than raw prompt-reading speed.
- **Rejected or parked:**
  - **llama.cpp for Glimmer:** 2.5× slower, and it failed the long-context retrieval check.
  - **Lucebox cluster over USB4:** it needs RDMA.
  - **The engine-lab USB4 kernel driver:** failed the safety review.
  - **Radiance:** its one-card mode would stream weights over the 7 GB/s link.
  - **Hy4.1 and Flint:** low or no independent scores.

## Possible stable layouts (your pick)

1. **ai-02 with two models:** Glimmer on the R9700 (fast default) plus Flash-Next on the iGPU (harder tasks).
2. **ai-02 with Glimmer on the R9700 only:** about 4 agents at 190K each, leaving the iGPU's 128 GB free for Nano or other work.
3. **Mac:** keep Qwen4 on MTPLX, or switch to Glimmer on Splash at medium effort.
4. **ai-01:** keep Qwen4 on Halogen for Clanker plus the decider on its R9700. Or add Glimmer on its R9700 (the decider would move), or leave it free.

## Decisions waiting on you

- The layouts above, for ai-01, ai-02 and the Mac.
- **ai-02 disk cleanup:** 162 GB free (92% used). Nothing below is used by the standing setup. Delete only what you approve.

  | Item | Size | Origin | Risk |
  |---|---|---|---|
  | Image `vllm-therock-gfx1151` | 30.5 GB | Early Qwen4 vLLM test (too slow) | Low |
  | Image `vllm-qwen4-gfx1151:test` | 31.7 GB | Same | Low |
  | `/srv/models/qwen4-fp8` | 57 GB | Old Qwen4 weights (standing Qwen4 is on ai-01) | Low |
  | `/srv/models/lucebox-flashnext` | 107 GB | Lucebox Flash-Next bench row | Low if done with it |
  | `/srv/models/lucebox-abl` | 108 GB | Abliterated Flash-Next bench row | Low if done with it |
  | `/srv/models/glm53` | 90 GB | GLM-5.3 bench row | Low if done with it |
  | `/srv/models/v4flash-lucebox` | 102 GB | DeepSeek V4 (Lucebox) bench row | Check StrixFold doesn't use it |
  | `/srv/models/v4flash-ds4` | 87 GB | DeepSeek V4 (ds4) bench row | Check StrixFold doesn't use it |

- **Pending platform upgrades (after the campaign):** kernel 7.3 from Ubuntu 26.04's HWE packages, with a one-shot rollback boot; then the USB4 host-to-host BIOS when Framework ships it.

## Current state

- **ai-01:** Qwen4 on Halogen for Clanker, plus the decider on its R9700. Untouched.
- **ai-02:** Flash-Next on Halogen on the iGPU; R9700 idle at stock 300 W. The Paiton, Crucible and Glimmer files are kept on disk.
- **Mac:** Qwen4 on MTPLX.
- **Hybrid engine project:** an exploratory experiment log. Next is H1, per-layer handoff latency between the iGPU and the R9700.
