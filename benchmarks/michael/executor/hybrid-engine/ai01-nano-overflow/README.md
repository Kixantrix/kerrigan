# ai-01: Nano overflow / recovery brain (standing state, user decision 2027-01-02)

"I definitely like having overflow nano on the igpu there so we could use it to recover another box if needed."

- **Engine:** stock Crucible 0.63.0, NemoChonk Nano 95B-A7B preview, **ai-01 iGPU only** (`HIP_VISIBLE_DEVICES=1`). 4 × 262,144 positions, vision on, MTP (default), temperature 1.0 / top_p 1.0 / min_p 0.005.
  - The R9700 is left completely free (reserved for training): 57 MiB VRAM, 0 GTT used after load.
  - iGPU GTT about 57 GiB; host MemAvailable 59 GiB.
- **Service:** Podman Quadlet `~/.config/containers/systemd/crucible-nano.container` (boot via `default.target`, linger on). `ExecStartPre` runs the mb-guard admission check; `MemoryMax=96G`. Loopback `127.0.0.1:8790` only, because Crucible refuses non-loopback binds without an API key.
- **Replaces Halogen Qwen4:** its Quadlet is parked in `~/.config/containers/systemd-parked/halogen-qwen4.container`, so it stays stopped across reboots.
- **Endpoints** (same model id as ai-02; clients fail over by changing only the host):
  - `http://100.78.2.50:8790/v1`: `nano-tailnet.service`, effort_proxy_v2 with `reasoning_effort` high when absent. Clients can override, or send `chat_template_kwargs.enable_thinking=false`.
  - `http://100.78.2.50:8772/v1`: `nano-bench.service`, bench proxy (high, per-request log).
- **Access:** `nano-overflow-fw.service` loads `nft table inet nano_overflow`, which drops tailscale0 TCP 8790/8772 from any source other than the Mac (100.75.134.82) and ai-02 (100.102.141.104), plus all IPv6. ufw can't narrow tailnet access because Tailscale's `ts-input` accepts first. There is no LAN bind.
- **Weights:** copied from ai-02 over USB4 (tar over a socket bound to 10.40.0.2 only, closed afterwards); 61 GB in 54 s.

## Smoke (2027-01-02 ~05:00Z)

| Check | Result |
|---|---|
| Decode N=1 | 89.1 tok/s |
| Decode N=4 | 139.5 tok/s (min 36.7 per stream) |
| 640-token prefill | 0.37–0.46 s |
| Vision probe | "dark blue background, red circle left, green square right, white digit 7 between them" (correct) |
| Airball switch-permissions screenshot | heading, toggle on, label and helper text verbatim (correct) |
| Chinese, via the tailnet :8790 from the Mac | arithmetic 3−1+5−2=5 and zh→en translation correct, thinking on (3.6 s) and off (0.9 s) |
| Access | Mac and ai-02 get 200 on :8790/:8772 |

## clanker-voice warm standby (2027-01-02 ~05:00Z)

- **Service:** the existing `clanker-voice.service` on ai-01, enabled at boot. Code and config are byte-identical to ai-02's copy (md5 of the Python sources and scripts, and `light.env`).
  - Light engine: Silero VAD, Smart Turn, Kokoro on CPU (3 workers × 4 threads).
  - ASR: ai-01's local `flm-r2t2` (NPU, 127.0.0.1:52626).
  - Binding: `100.78.2.50:8766` (`/ws/voice`, `/healthz`).
  - The decider stays stopped.
- **Access:** `nft table inet nano_overflow` now also drops tailscale0 :8766 from anyone but the Mac, and all IPv6. Verified: Mac `/healthz` 200; ai-02 times out on :8766 (drop counter increments) but gets 200 on :8790.
- **Synthetic English round trip** (`ws_roundtrip.py`, from the Mac; Kokoro-made 2.15 s clip at 16 kHz):
  - Partials at 1.15 s.
  - R2T2 transcript exact ("Hey, what time is it in Tokyo right now?", en, 540 ms).
  - Brain callback `POST http://100.75.134.82:8787/v1/text` reached the Mac bridge and returned **401** for the placeholder token, as expected. The real token is added by Clanker's relay.
  - Fallback reply spoken via Kokoro: first audio after 1.02 s, 105,624 bytes of 24 kHz PCM16.
- **CPU contention:** the Kokoro workers share ai-01's 32 threads with the harness and Docker grading. That's fine while idle on standby. During a real failover call, grading on ai-01 would slow TTS; prefer pausing bench grading there.
