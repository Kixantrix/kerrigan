# Co-residence: Clanker voice/decision stack next to the Nano split on ai-02 (Jan 2, 2027)

Full-capability single-box test setup. The user asked to fit the decision and speech models onto the iGPU. It is loopback-only and not enabled at boot. The Mac's Clanker config is unchanged.

| Component | Where | Source |
|---|---|---|
| Nano E+vision | R9700 + iGPU (MB_FRACSPLIT=120, layers 2-27, MB_VISION_AWAY=1, hybrid KV 12+24 GiB, depth policy), :8790 | plugin inv-Evis-0101.so |
| Decider (strands-decider-E2B-gemma4-v2-2611) | iGPU via ROCm (HIP_VISIBLE_DEVICES=1), 127.0.0.1:8792 | /srv/decider copied from ai-01 |
| STT: FastFlowLM 1.0.16 R2T2 (Qwen3-ASR-1.7B fine-tune) | NPU (XDNA2), 127.0.0.1:52626 | GitHub release deb; dpkg md5sums identical to ai-01; XRT 2.25 from the lemonade PPA |
| Voice server (Silero VAD, Smart Turn, Kokoro-82M; 3 TTS workers × 4 threads) | CPU, 127.0.0.1:8766 | /srv/voice copied from ai-01 |

- The copy ran over USB4 (a tar stream on a socket bound to 10.40.0.1 only, closed afterwards), 37 GB in 44 s. The restricted USB4 peer key was left as is.
- Footprint: iGPU GTT 76 → 86.6 GB with the decider loaded (+~10 GB). MemAvailable 45 → 26 GiB with all three services (guard floor 6 GiB, no swap).

## Nano with the stack idle vs under simulated call load (TTS + STT + decider loop)

| | N=1 | N=4 | N=8 (min/stream) | 640-token TTFT | warm 12K+1.3K |
|---|---|---|---|---|---|
| Stack loaded, idle | 165.4 | 286.8 | 356.6 (44.5) | 0.23 s | 0.43 s |
| Call load active | 159.4 (−4%) | 270.7 (−6%) | 335.5 (−6%; 41.9) | 0.25 s | 0.45 s |

## Components: Nano idle vs Nano N=8 decoding

| | Nano idle | Under Nano N=8 |
|---|---|---|
| Kokoro TTS RTF (en / zh zf_xiaobei) | 0.12–0.14 | 0.15–0.18 |
| R2T2 STT, 3.4–4.8 s clips | 0.49–0.87 s (RTF 0.13–0.19) | 0.66–1.03 s |
| Decider, single request | ~100 ms | ~157 ms |
| Decider eval (107 labelled turns) | 78/107 (73%), 86/107 with rules; median 164 ms | same accuracy; median 252 ms |

## Chinese check (qualitative)

- Nano (E+vision) answered 5 Mandarin prompts (chat, arithmetic reasoning, zh→en, en→zh, explain-to-a-child), thinking on and off: 10 answers in total. All were coherent and correct Mandarin. The reasoning answer (5 apples) is correct and both translations are accurate. One character slip: 长凹上 for 长凳上 (bench).
- Voice round trip (Kokoro zf_xiaobei → R2T2 → Nano, thinking off → Kokoro → R2T2 re-check) works: STT 0.5–0.76 s, Nano 0.16–0.45 s, TTS RTF 0.12–0.17.
- STT quirks, both in R2T2 rather than Nano:
  - The last syllable of one clip was clipped (带伞 heard as 带). Nano still inferred the umbrella.
  - A short Mandarin reply was re-transcribed in English ("7:00 in the restaurant"), which looks like language auto-detect on short clips.

## Clanker end-to-end exposure (Jan 2; coordinator go, Mac-only)

- **Nano:** `http://100.102.141.104:8790/v1`, model `nemochonk-nano-95b-a7b-preview`. Served through `nano-tailnet-proxy.service` (effort_proxy_v2 with effort `none`: a pure passthrough that rewrites Host for Crucible's allowed-host check, streams SSE, and logs timings to `~/nc/proxylog-clanker-e2e.jsonl`). Crucible itself stays on 127.0.0.1:8790.
- **Voice:** clanker-voice rebound to `100.102.141.104:8766` (`/ws/voice`, `/healthz`). The decider (:8792) and STT (:52626) stay on loopback.
- **Access control:** `clanker-e2e-fw.service` loads `nft table inet clanker_e2e` (priority −10), which drops tailscale0 TCP 8790/8766 from any source other than the Mac (100.75.134.82), and all IPv6.
  - ufw alone can't do this: Tailscale's `ts-input` chain ACCEPTs all tailscale0 traffic before ufw's chains. Matching ufw allow/deny rules were added too, but they are informational only.
- **Verified:** the Mac gets 200 on /v1/models and /healthz; ai-01 times out on both (drop counter increments); other bench ports are unaffected. ai-02 → Mac bridge `http://100.75.134.82:8787/` and `/health` both return HTTP 200.
- **Tear-down:** `sudo systemctl stop clanker-e2e-fw nano-tailnet-proxy`; rebind clanker-voice to 127.0.0.1; delete ufw rules 1–4.
