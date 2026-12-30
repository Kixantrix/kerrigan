# v31 parity control (harness host = Strix, ai-02) — 2026-12-30

Same model, server and tasks as a Mac-driven row; only the harness host differs.
Glimmer 1.5 on the ai-02 R9700 (Paiton 3-bit, 240 W), effort low via the effort proxy, Copilot CLI 1.0.115 BYOK, epoch v30
broker semantics, the 8-task tune set (`controllers/local_tasks_sweep8.json`), N=1, inline grading.

| Harness host | Root | Pass | Median pass s | Median active s | Sum active s | Tool call median |
|---|---|---|---|---|---|---|
| Mac (MXC Seatbelt, Colima Docker grading) | `mbr6-tune-byok-v30-glimmer-r9700-low` | 8/8 | 24.1 | 22.8 | 201 | 0.15 s |
| ai-02 (MXC Bubblewrap + Landlock/seccomp `mbwrap`, rootless podman grading) | `mbr7-v31-parity-glimmer-r9700-low` | 7/8 | 33.7 | 31.4 | 304 | ~0.48 s |

- The one failure (plan-pa-wave2-ownership, scope 0/2) is attributed **model** by the judge panel, run on the Mac from the
  pulled artifacts (AI judges stay on the Mac). The same task fails the same way for other models/hosts.
- Calibration parity: all 62 base/reference gradings of the 31-task safety list are identical to the retained calibrations
  (`mbr7-v31-safety`, sealed at `a69cd42`; condition `MB-R3/v31-strix-harness`).
- Timing is not comparable across harness hosts. Bare MXC sandbox startup is the same (12 ms Linux vs 14 ms macOS,
  `spawn_bench.mjs`; Landlock/seccomp add nothing measurable); 60 extra read-only mounts add ~27 ms; the pinned Python
  3.9.6 starts in ~53 ms on Linux vs ~15 ms on macOS (`spawn_bench2.mjs`). The rest of the ~3x tool-call time is the
  tools' own single-threaded CPU work (Zen 5 vs M5). Model time was also measured during a Nano co-run on the iGPU.
  Rule: compare v31 per-task timings only with other v31 rows; pass rates are comparable.
- Attempt 1 (`-harness-a1`) is preserved: every trial was ungraded because the owner treated MXC's expected no-DNS
  warning as a cleanup failure (fixed in `a69cd42`; the exact warning is now recorded as `expectedWarnings`).
- Harness memory at N=1 (`memrec-parity-v31b.summary.json`): slice peak 11.4 GiB, but anon only 0.8 GiB — the rest is
  reclaimable page cache of the per-trial CLI package extraction (~380 MB per trial); CPU ~1.2 cores mean, 2.2 max; no
  memory pressure. The per-trial package cache is now pruned after each outcome (`mbench-prune-cache`, user timer).
- Disclosed: Nano high N=4 was running on the iGPU throughout (lane A layout); the harness was co-located on ai-02.
