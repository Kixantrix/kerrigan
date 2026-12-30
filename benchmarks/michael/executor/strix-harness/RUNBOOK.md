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

## Removal (reverse order)

```sh
sudo systemctl stop user@1001.service; sudo loginctl disable-linger mbench
sudo rm /etc/apparmor.d/mbench-unshare.tmp 2>/dev/null; sudo apparmor_parser -R /etc/apparmor.d/mbench-unshare && sudo rm /etc/apparmor.d/mbench-unshare
sudo rm /srv/mbench/opt/bin/unshare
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
