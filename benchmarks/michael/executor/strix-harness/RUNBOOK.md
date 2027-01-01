# Strix eval harness (epoch v31: harness host = Strix) — ai-02 runbook

Coordinator-approved (2026-12-30) move of the Michael Bench task driver, Copilot CLI BYOK agent sandboxes and deterministic
podman grading from the Mac onto ai-02. AI judges (rubric/attribution) stay on the Mac, deferred and paced (no GitHub
credentials on the boxes). Constraints from the home-lab conflict check are binding (see the coordinator thread).

## What is installed (sha256 at install time)

| Item | Path | sha256 |
|---|---|---|
| Slice (MemoryHigh 8G / MemoryMax 10G after sizing — was 16G; no swap, 800% CPU, CPUWeight 30, IOWeight 20, closed devices + tun/fuse/pts) | `/etc/systemd/system/mb-harness.slice` | `b3dce43d...ab56a` |
| mbench user manager in the slice, OOMScoreAdjust 1000 | `/etc/systemd/system/user@1001.service.d/mb-harness.conf` | `de674156...8258a` |
| Per-uid egress (nft `inet mbench_egress`) | `/etc/mbench/egress.nft` | `f23ba7b3...cf7d7e` |
| Egress helper (`apply`, `setup-open`, `setup-close`, `status`) | `/usr/local/sbin/mbench-egress` | `a30ffe82...e72cc` |
| Egress at boot | `/etc/systemd/system/mbench-egress.service` | `beae4cfd...6519` |
| Disk watchdog (stop user@1001 if / < 25 GB or loop > 90%) | `/usr/local/sbin/mbench-diskwatch` + `.service` + `.timer` (1 min) | `89e6168f...6e46` |
| AppArmor: userns for one binary only | `/etc/apparmor.d/mbench-unshare` | `bf6bb8af...8c50` |
| util-linux unshare copy (2.41.3-3ubuntu2.4), 0750 root:mbench | `/srv/mbench/opt/bin/unshare` | `b175973f...530d` (identical to `/usr/bin/unshare`) |
| Loop image (sparse, 70 GB cap) | `/srv/mbench.img` -> `/srv/mbench` (fstab `loop,nodev,nosuid,noatime`) | — |
| User | `mbench` uid/gid 1001, home `/srv/mbench/home`, subuid/subgid 165536:65536, linger on | — |
| Package | `bubblewrap` 0.11.1-1ubuntu0.3 (apt) | — |
| Runtime (root-owned, read-only to mbench) | `/srv/mbench/opt/copilot/copilot` (CLI 1.0.115 linux-x64; release tarball sha `e01975bf...6808816`, same release as the Mac pin `f0858bbf...a12cf`) | `9a6f5864...5317` |
| | `/srv/mbench/opt/node-v24.11.1-linux-x64/bin/node` (SHASUMS256 verified) | `5796fd97...2563` |
| | MXC SDK 1.1.0 via `npm ci` (Mac lockfile `b5f573dd...bf40`, built in `node:24.11.1-bookworm` for node-pty) ; `lxc-exec` | `1c0ef66e...095a` |

All harness processes start through mbench's own user manager so they land in the slice:
`sudo systemd-run --machine=mbench@ --user --wait --pipe -E PATH=/srv/mbench/opt/bin:/usr/local/bin:/usr/bin:/bin ...`
(`sudo -u mbench` would put them in ops' session, outside the slice — don't).

## Containment proof (probes in this folder, run as mbench in the slice)

MXC 1.1.0 on Linux = Bubblewrap (user/mount/net/IPC namespaces, seccomp, slirp4netns, in-namespace egress rules).
`mxc_probe.mjs` + `mxc_probe2.mjs`, 2026-12-30:
- Platform: `isSupported`, method `bubblewrap`, proxy enforcement supported.
- Filesystem: write to the granted dir allowed; write to denied home blocked; writes elsewhere land on an ephemeral layer and
  never reach the host; `/etc/shadow`, ops' home, `/srv/models`, `/srv/cache` unreadable (denied paths are masked empty).
- Devices: `/dev/kfd`, `/dev/dri/renderD128` blocked (also by file mode and the slice's closed device policy).
- Egress, two independent layers: MXC allows only the endpoint (`100.102.141.104:8762` reachable; Halogen :8731, ai-01, the
  Mac, the internet and host loopback blocked). MXC alone blocks :8731 while nft temporarily allowed it; nft alone blocks ai-01
  while MXC allowed it (slirp traffic from the bwrap namespace matches `meta skuid 1001`; drop counter +5, kernel log lines).
- External termination: `kill()` ends the workload in ~1 s; no leftover process.
- Rootless podman (grading): `--network=none` gives loopback only; pasta traffic also matches skuid (canary).

## Harness port (branch `kixantrix-mb-native-v31`, epoch v31: harness host = Strix)

Native tree `native-v31` = v30 + a platform switch; macOS behaviour is unchanged. Synced to `/srv/mbench/repo` (root-owned,
read-only) from a git bundle (`~/nc/v31_sync.sh`; mbench has `safe.directory`). Commits: `8039597` platform switch,
`a42a0c0` owner TMPDIR/PATH, `cc9c2c3` grader capability check, `990efc8` Landlock (mbwrap), `a69cd42` expected
no-DNS warning. Safety proof `mbr7-v31-safety` sealed at `a69cd42`. Parity: see `PARITY-v31.md`.

- `runner.py`: `LINUX`, task Python 3.9.6 (python-build-standalone via uv 0.11.7, same patch as macOS CLT 3.9.6), host node
  24.11.1 linux-x64, MXC `bin/x64/lxc-exec`, `runtime-linux.json` pins (CLI 1.0.115 linux-x64 `9a6f5864...`, lxc-exec
  `1c0ef66e...`, same CA `427c0642...`). The owner gets a private TMPDIR and `/srv/mbench/opt/bin` first on its own PATH
  (MXC writes its seccomp filter under TMPDIR and resolves `unshare` from PATH); workload environments are unchanged.
- `linux_policy.mjs`: the harness's Seatbelt profiles stay the single source of truth; on Linux each is translated to an MXC
  Bubblewrap request (subpath/literal grants -> read-only/read-write paths, directory literals skipped, credential denies ->
  deniedPaths, `network-outbound "*:N"` -> endpoint IP/32 tcp N, `(deny process-fork)` -> `nofork` wrapper). Each spawn's
  translated policy is persisted in the receipt (`owned-linux-policy-N.json`).
- `mbwrap` (`mbwrap.c`, static, `/srv/mbench/opt/bin/mbwrap` `d494c990...`, supersedes `nofork`): every Linux spawn runs
  under it. Landlock (ABI >= 3) denies all filesystem writes outside the read-write grants with EACCES, as Seatbelt's
  deny-default does (MXC Bubblewrap alone leaves unlisted paths on a writable ephemeral layer); `--nofork` adds the seccomp
  filter (fork/vfork/non-thread clone EPERM, clone3 ENOSYS). Verified in Python and Node (`mbwrap_probe.mjs`).
- Expected warning: MXC reports that DNS cannot resolve because egress admits only the model endpoint (an IP); that exact
  text is recorded as `expectedWarnings` and does not fail quiescence; any other warning still does.
- Disk: `mbench-prune-cache` (mbench user timer, 5 min) deletes each finished trial's `byok-state/cache` (~380 MB extracted
  CLI package, not evidence) and leaves `cache-pruned.json`.
- Grading: docker CLI 29.10.0 static (`5f04c9b9...`, the Mac's client version) against mbench's rootless podman API socket
  (Docker-format inspect). Grader images rebuilt amd64 from the same digest-pinned Dockerfiles: `michael-replay-grader:mb006j`
  `3aa732dd...`, `michael-replay-grader-node:mb008` `8fb01952...` (the Mac's are arm64 builds). Podman's compat inspect lists
  dropped capabilities instead of `["ALL"]` and omits CapAdd, so on Linux the grader verifies the container's actual
  Effective and Bounding capability sets (empty, or exactly the 8 anchor caps).
- Controller venv: Python 3.12.12 with the Mac venv's exact package set (`/srv/mbench/opt/validation-venv`).
- CLI state: `owned/access-only/{home,tmp,cli,cache}` exist and are empty — there is no sign-in on Linux (BYOK runs offline
  with fresh per-trial state; AI judges stay on the Mac).
- Run wrapper `mb_run.sh`: starts the command through mbench's user manager (slice) and the 1 Hz recorder (`/srv/mbench/rec`).
- Smoke and calibration: Linux offline grading matches the Mac calibration exactly so far (validator base 15/15 + 7/10,
  reference 15/15 + 10/10; grouping and plan-pa-wave2-ownership identical).

## Harness sizing (2026-12-30, Glimmer low on the R9700, 8-task, shared CLI package, inline podman grading)

From the 1 Hz recorder (`/srv/mbench/rec/memrec-size-n{1,4,8}.jsonl`); slice memory is the run's own maximum.

| Concurrency | Slice max | Slice p95 | Anon max | CPU cores mean / p95 / max | pids max | Memory PSI |
|---|---|---|---|---|---|---|
| N=1 | 3.40 GiB | 3.19 GiB | 0.56 GiB | 0.75 / 1.12 / 1.48 | 118 | 0 |
| N=4 | 4.38 GiB | 3.94 GiB | 1.97 GiB | 1.85 / 2.76 / 4.76 | 370 | 0 |
| N=8 | 7.12 GiB | 5.38 GiB | 4.32 GiB | 3.02 / 5.15 / 8.13 | 689 | 0 |

Per-agent marginal memory is ~0.5 GiB anon (CLI + broker + sandboxes); the rest is reclaimable page cache. Grader
containers peak at ~35-50 MiB each; grading-only work (the 32-task safety proof) peaks at ~1.7 GiB and ~1.2 cores. Reserve
on a box whose model fills most memory: ~4 GiB for N<=4 agents, ~7.5 GiB for N=8. The slice was tightened to
`MemoryHigh=8G`, `MemoryMax=10G` (N=8 max + ~40%); CPUQuota stays 800% (N=8 touches it at peaks).

## Scheduling (2026-12-30)

Concurrent runs use a shared work queue (`lanes.sh` with `queue-<ALIAS>.json`; `byok_cohort.py --queue`): N workers each
claim the next unclaimed task under a file lock, ordered longest-expected-first from the model's own prior per-task times;
the root records `schedule-queue.json` (mode, order, basis, workers). Earlier runs used pre-split LPT lanes (recorded).

## Peer driving (user-confirmed, scoped; 2026-12-30)

Harness on one Strix box, model on the other, no Mac in the loop. Two separate layers:

- Data path: mbench's nft egress on ai-02 also admits the ai-01 tailnet IP with exactly the bench-proxy ports
  (`100.78.2.50 . {8761,8762,8771,8772,8781}`; `egress.nft` `686e9146...`). Model servers stay bound to tailnet IPs (no
  USB4 listeners); bench proxies bind the box's tailnet IP, Paiton binds 127.0.0.1:8751, Crucible binds the tailnet IP.
  Canary (ai-02 mbench, host sockets and rootless pasta): ai-01 proxy :8761 reachable; ai-01 :8731 (halogen-qwen4), Clanker
  :8766/:8792/:8888, ai-01 USB4 address, the Mac, the internet and loopback dropped.
- Control path: one ops->ops key per direction (`~ops/.ssh/mbpeer_ai01` on ai-02, `SHA256:v7PdwFCo...`;
  `~ops/.ssh/mbpeer_ai02` on ai-01, `SHA256:PZC8KnnH...`), authorized on the peer as
  `restrict,from="<client USB4 IPs>",command="/usr/local/sbin/mb-peer-ctl"`; client Host stanzas `mbpeer-ai01` /
  `mbpeer-ai02` pin the USB4 source with `BindAddress`. mbench cannot read ops' keys.
  `mb-peer-ctl` (`512aa345...`, root-owned, logs every call to `~ops/.local/state/mb-peer-ctl.log`): `status|stop|start
  UNIT` (exact names in `/etc/mb-peer-ctl/units`; `standing` units — ai-02 `halogen`, ai-01 `halogen-qwen4` — only inside an
  announced window `/etc/mb-peer-ctl/window`, and on ai-01 only after `precheck-halogen-qwen4` sees clanker-voice
  `calls:0`), `serve NAME` (root-owned launchers in `/usr/local/lib/mb-peer-ctl/serve.d`: ai-02 `pa-glimmer-240`,
  `pa-glimmer-240-vision`, `cr-nano-4x262k`; ai-01 `proxy-qwen4`), `drop-caches`, `health|metrics NAME`
  (`/etc/mb-peer-ctl/endpoints`). Never clanker-*, flm-*, searxng or `/srv/cache/amphion-exp/restore-halogen.sh`.
  Proven: status/health ok; standing stop outside a window, non-listed units, arbitrary commands, `;` injection, empty
  sessions, `serve` of unknown names, port forwarding ("administratively prohibited") and use from the tailnet address
  (`from=`) are all refused; both USB4 links work.
- Removal: delete the `mbpeer` lines from both `~ops/.ssh/authorized_keys`, `~ops/.ssh/mbpeer_ai0*` and `~ops/.ssh/config`
  stanzas; `rm -r /etc/mb-peer-ctl /usr/local/lib/mb-peer-ctl /usr/local/sbin/mb-peer-ctl`; drop the `100.78.2.50` elements
  from `/etc/mbench/egress.nft` and `mbench-egress apply`.

## ai-01 harness install (user, 2026-12-30: "let's have it on both in case")

Mirror of ai-02 with ai-01 cautions (home-lab constraints binding):
- Slice `mb-harness.slice`: MemoryHigh 8G, MemoryMax 10G, no swap, **CPUQuota 400%**, **CPUWeight 20**, IOWeight 20, closed
  devices; `user@1001.service` in the slice with OOMScoreAdjust 1000. mbench uid/gid 1001, subuid 165536:65536, linger.
- Loop image `/srv/mbench.img` 60 GB sparse (keeps / > 150 GB free); disk watchdog stops mbench if / < **150 GB** or the image
  > 90%.
- nft egress (`inet mbench_egress`, skuid 1001 only): **only** `100.102.141.104 . {8761,8762,8771,8772,8781}` (ai-02
  bench proxies and the queue server); nothing on ai-01 (no :8731/:8766/:8792/:8888, no loopback incl. 52625/52626), no v6.
  Canary from a separate timed SSH session: ai-02 proxy 200; ai-02 :8731, every ai-01 port above, loopback, the Mac and the
  internet dropped; rootless pasta likewise (skuid match).
- Runtime: `/srv/mbench/{opt,repo,controllers}` and the owned runtime copied from ai-02; combined sha256 over every file is
  identical on both hosts (`2882544b...`), owners/modes too. bubblewrap 0.11.1 and the scoped `mbench-unshare` AppArmor
  profile installed the same way. Grader images moved with `podman save | load` (IDs preserved: mb006j `3aa732dd`, mb008
  `8fb01952`, browser r5-amd64 `0e593888`); browser attestation `2b51a000...` = lock, 256m smoke exit 0. The v31 safety
  seal (same source tree) is shared. Containment probe (`mbwrap_probe.mjs`) identical to ai-02 (EACCES outside grants,
  fork EPERM, Node spawn blocked).
- Live-use gate for ai-01 (home-lab): clanker-voice `calls:0` **and** Halogen `/health in_flight 0` **and** no growth of
  `halogen:gpu_queues_evicted_seconds_total` (exposed after a 1-token warm-up; baseline 0). Baseline first-token time on
  halogen-qwen4: 13-93 ms (`ai01-ttft-baseline.jsonl`); measure it during every ai-01 harness run (page cache shared with
  Qwen4's n-gram table; loop-image I/O may not be charged to the slice).

## Harness placement and cross-host queue (2026-12-30)

- `mb_dispatch.py ALIAS MODEL PORT ORDER N --model-host H [--harness-host ai-01|ai-02|auto] [--split]` (operator side):
  auto = the box not hosting the model, falling back to the other only if it passes its gate (MemAvailable >= 12 GiB,
  load1 <= 16; ai-01 also the live-use gate above). `--split` divides N workers across both hosts.
- All placements claim from `queue_server.py` on `100.102.141.104:8805` (ops; queues in `~ops/nc/queues`, claims with host and
  worker in `<alias>.claims.jsonl`). Each host writes `cohort-<host>.log`; the dispatcher pulls both hosts' roots into one
  alias on the Mac and records placement, gates, split and claims in `<alias>/dispatch.json` (the condition record).
  Verified: ai-02 and ai-01 mbench workers claimed disjoint tasks from one queue, then 204 when drained.
- Both hosts carry identical v31 runtime/image locks, so pass rates are interchangeable; timings are compared within a host.

## Security fix: StrixFold key removed (2026-12-30)

ai-02's `~ops/.ssh/authorized_keys` carried an options-free `strixfold` ed25519 key (`SHA256:Xt+smXmS...`), i.e. a full
shell (and, with ops' NOPASSWD sudo, root) for ai-01 on ai-02. Removed (matched by exact public key); ai-01's
`~ops/.ssh/strixfold` (+.pub, shredded) and its `Host node0` stanza (10.40.0.1:2222; nothing listened on 2222) deleted. The
admin Mac key is untouched. Verified: ai-01 gets "Permission denied (publickey)" on every ai-02 address. StrixFold can be
re-keyed with a restricted key if it is ever revived.

## Removal (reverse order)

```sh
sudo systemctl stop user@1001.service; sudo loginctl disable-linger mbench
sudo apparmor_parser -R /etc/apparmor.d/mbench-unshare && sudo rm /etc/apparmor.d/mbench-unshare
sudo rm /srv/mbench/opt/bin/unshare
sudo rm -rf /srv/mbench/opt /srv/mbench/owned /srv/mbench/repo /srv/mbench/controllers   # (inside the loop image anyway)
sudo systemctl disable --now mbench-diskwatch.timer mbench-egress.service
sudo nft delete table inet mbench_egress
sudo rm -r /etc/mbench /usr/local/sbin/mbench-egress /usr/local/sbin/mbench-diskwatch /etc/systemd/system/mbench-* \
  /etc/systemd/system/mb-harness.slice /etc/systemd/system/user@1001.service.d/mb-harness.conf; sudo systemctl daemon-reload
sudo userdel mbench; sudo umount /srv/mbench; sudo sed -i '\|^/srv/mbench.img |d' /etc/fstab; sudo rm /srv/mbench.img
sudo apt-get remove bubblewrap   # optional
```

## Measurement (user requirement)

`mb_memrec.py` (runs as ops, reads cgroup files only) records at 1 Hz: slice memory.current/peak, anon/file/kernel/shmem,
memory PSI, cpu.stat usage, pids; peaks of every leaf cgroup under the slice (trials, grader containers); loop-image used
and root free; host MemAvailable; iGPU/R9700 GTT and VRAM in use; inference-container memory (current, anon).

## Incident log

- 2026-12-30: an unrestricted StrixFold peer key was found and removed (see above); no misuse observed.

- 2026-12-30 19:09:40–19:14:00Z (self-caused). The first egress rule (`meta skuid != 1001 accept` then drop) also dropped
  socketless kernel packets for every user (RST, some ACK/SYN-ACK, ICMPv6 MLD). Fixed to `meta skuid 1001 jump mbench`
  (only uid-1001-owned packets are filtered). Infra checked Halogen/Clanker logs: no client traffic in the window, no errors.

### 2026-12-30: queue moved off the proxy range

The claim server had been on `100.102.141.104:8782`, inside the bench-proxy range (8761-8782; an earlier Nano co-run proxy used
:8782). It now runs on a dedicated port, **:8805** (unit `mb-queue`, ops on ai-02), which nothing listens on either box.
- Both `egress.nft` files: 8782 was removed from `model_ep`, and a separate `queue_ep` set (`100.102.141.104 . 8805`) has its own
  accept rule. sha256: ai-01 `a362dd40...`, ai-02 `d954e2e5...`. Prior files are kept as `egress.nft.pre-queue8805`.
- `mb_dispatch.py` `QUEUE_URL` and `queue_server.py` were updated and synced to `/srv/mbench/controllers` on both hosts.
- Canary, as mbench, from both hosts: :8805 connects, :8782 times out (dropped), and the Nano proxy :8771 still connects.
- No run was using the server at the time; the Nano medium run uses the local file-lock queue.
- Removal: `systemctl --user stop mb-queue` on ai-02; drop `queue_ep` and its rule from both `egress.nft`.

### 2026-12-31: ai-01 harness smoke (`ai01-smoke/`)

- **Command:** `mb_dispatch.py mbr7-v31r5-aismoke-fn-ai02 halogen-qwen3.8-flash-next 8781 sweep8.json 2 --model-host ai-02 --harness-host ai-01`
- **Placement:** harness on ai-01 (N=2), claiming from the queue server on ai-02 :8805. Model: ai-02's standing Halogen Flash-Next,
  reached through a pass-through proxy (`effort_proxy_v2 ... none`, logging only) on 100.102.141.104:8781.
- **Source:** native-v31 158692a0. Safety proof `mbr7-v31r5j-safety`, copied byte-identical to ai-01 (sha256 `8664da66...`).
  `mb_dispatch.py` now takes the safety root from `MB_DISPATCH_SAFETY`; the default is `mbr7-v31r5j-safety`.
- **Result:** 8/8 pass, 04:16:05-04:41:21Z (25 min). All 8 claims came from the cross-host queue (`dispatch.json`).
- **ai-01 slice (memrec):** peak 3.13 GiB (p95 2.39), anon max 1.04 GiB, CPU mean 0.95 cores (max 2.12, under the 400% quota),
  PSI 0, loop image 5.3 GiB used, / free >= 251 GiB, host MemAvailable >= 83 GiB.
- **ai-01 live use** (`smoke_monitor.py`, 30 s): during the run (49 samples), the halogen-qwen4 1-token first-token time had a
  median of 12 ms (max 14 ms) against a 14 ms baseline. The eviction counter stayed at 0, `in_flight` stayed at 0, clanker-voice
  calls stayed at 0, and load1 peaked at 1.43. No measurable effect on Clanker.
- **Disclosed:** the first monitor version wrote malformed JSON lines. It is kept as `smoke-monitor-a1-malformed.jsonl` and was
  replaced within 2 minutes, before the run started.

### 2026-12-31: Clanker stopped on ai-01 (user direction, plan.md bff3b5f3)

- `clanker-voice` (:8766) and `clanker-decider` (:8792) were stopped and disabled with `systemctl disable --now` at
  07:32Z, while voice calls were 0. flm-asr, flm-r2t2, searxng and halogen-qwen4 were left running. Receipt:
  `ai01-clanker-stop-receipt.txt`.
- Freed: 9.86 GB of R9700 VRAM (the decider; 9,919 to 57 MiB) and about 7 GiB of host RAM. Listeners left: :8731 (Qwen4),
  :8888 (searxng), 127.0.0.1:52625/52626 (flm).
- Live-use gate lifted:
  - `mb_dispatch.py` gates ai-01 only on MemAvailable and load. The Clanker checks still run with `MB_AI01_LIVE_GATE=1`.
  - The peer-control precheck (`/etc/mb-peer-ctl/precheck-halogen-qwen4`, sha256 `28e3c368...`; the previous version is
    kept as `.pre-clanker-stop`) passes when clanker-voice is inactive and disabled, and otherwise still requires `calls:0`.
- To undo: `sudo systemctl enable --now clanker-voice clanker-decider`, restore the `.pre-clanker-stop` precheck, and set
  `MB_AI01_LIVE_GATE=1`.

### 2026-12-31: model-load guard (after ai-02 hung on a Vulkan load)

- **Incident.** ai-02 has been unreachable on all interfaces since about 10:12Z. Cause: a llama.cpp **Vulkan** (RADV) load of
  Mistral 5 Flash IQ2_XS (128.7 GiB) across iGPU + R9700. Vulkan reports the iGPU as 127.5 GiB on a 125 GiB host, so it likely
  exhausted host RAM. The same placement on HIP ran at 103–115 GiB of GTT. A power cycle is needed.
- **Rule.** No Vulkan iGPU load above ~100 GiB on these boxes. The Vulkan Flash config must not be repeated.
- **Guard** (`controllers/mb_guard.py`, deployed to `~/nc` on ai-01). amdgpu GTT is generally not charged to cgroup memory, so
  a `MemoryMax` alone would not have helped. The guard has three layers:
  1. `check` refuses a plan before launch: Vulkan iGPU > 100 GiB, HIP/Crucible iGPU > 116 GiB, iGPU plan + 12 GiB host
     reserve > MemTotal, or R9700 > 31 GiB.
  2. `run` adds `podman --memory/--memory-swap` caps for host-side allocations, plus a per-container 1 Hz MemAvailable
     watchdog.
  3. `watch-all` is a standing user service (`mb-guard` on ai-01, floor 6 GiB). It kills only allowlisted bench containers
     (crucible-nano, paiton-glimmer, m5l, m5v, h8, h8-rpc, ta-srv, ta-vk, hy-llama, crucible-fn), never standing services.
  Tested on ai-01: the refusals work, and the watchdog killed a test container within 1 s of its floor being breached.
- **TTM page pool.** Freed GPU pages (up to ~62.5 GiB) stay in the TTM pool and are invisible to MemAvailable and
  `drop_caches`. `~/nc/ttm_drain.sh` empties it via the debugfs shrinker; it runs in `cr_serve.sh` and before each overnight
  load.
- After ai-02's power cycle: install `mb_guard.py` and the `mb-guard` service there, and wire `check` into `cr_serve.sh`,
  `pa_serve.sh` and the llama.cpp launch scripts.

### 2027-01-01: grader r5.3 on the harness hosts; safety reseal `mbr7-v31r53-safety`

- **Source:** branch `kixantrix-mb-native-v31-r53` at 08211299. That is native-v31 1955776d plus curriculum's grader r5.3 (5b72c6f8, cherry-picked cleanly; browser fault policy, `--cpus 2`, lock `81f1595b…`).
  - tests/projects/michael_bench/test_replay_grader.py: 41 passed, 2 skipped.
  - Synced to `/srv/mbench/repo` on ai-01 and ai-02 from a bundle (the `v31_sync.sh` method).
- **Browser determinism** (receipts in `r53-determinism/`):
  - Mac arm64 (Colima `mbench`, local r5-arm64 8c80068b accepted by content manifest): deterministic.
  - ai-01 amd64, attempt 1: all verdicts, counts and failed rows identical, and reference digests identical. One switch **base** run had a different observation digest (77.3 s against 47.5 s).
    - Coordinator ruling: a disclosed timing artefact on a failing base.
    - Curriculum's analysis: a 30 s Playwright default click timeout in the Viewers probe on the base page's old checkbox. Candidate-side; verdict unaffected.
  - ai-01 attempt 2: deterministic, no grader-errors, 3 retried browser events (r5.3 policy).
- **Seal:** `v31r53_seal.sh` on ai-01 (the same 16 extra tasks as r5k; all browser tasks calibrated) gives `mbr7-v31r53-safety`: passed, 38 tasks, 87 source files.
  - Copied byte-identical to ai-02 (safety.json `ef50365d…`, 7,397 files, owner mbench).
  - `mb_dispatch.py` now defaults to `mbr7-v31r53-safety`. v31 runs on either host need no source restores.
