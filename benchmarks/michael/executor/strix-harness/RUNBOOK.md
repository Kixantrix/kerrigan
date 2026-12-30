# Strix eval harness (epoch v31: harness host = Strix) — ai-02 runbook

Coordinator-approved (2026-12-30) move of the Michael Bench task driver, Copilot CLI BYOK agent sandboxes and deterministic
podman grading from the Mac onto ai-02. AI judges (rubric/attribution) stay on the Mac, deferred and paced (no GitHub
credentials on the boxes). Constraints from the home-lab conflict check are binding (see the coordinator thread).

## What is installed (sha256 at install time)

| Item | Path | sha256 |
|---|---|---|
| Slice (16G hard, no swap, 800% CPU, CPUWeight 30, IOWeight 20, closed devices + tun/fuse/pts) | `/etc/systemd/system/mb-harness.slice` | `e6085944...05aed` |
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

- 2026-12-30 19:09:40–19:14:00Z (self-caused). The first egress rule (`meta skuid != 1001 accept` then drop) also dropped
  socketless kernel packets for every user (RST, some ACK/SYN-ACK, ICMPv6 MLD). Fixed to `meta skuid 1001 jump mbench`
  (only uid-1001-owned packets are filtered). Infra checked Halogen/Clanker logs: no client traffic in the window, no errors.
