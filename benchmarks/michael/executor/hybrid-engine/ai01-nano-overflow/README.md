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
