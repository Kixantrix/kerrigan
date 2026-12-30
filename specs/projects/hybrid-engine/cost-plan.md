# Cost plan: Hybrid engine

## Cost drivers

- **Electricity:** box under load ≈ Strix SoC (~140 W) + R9700 (up to 300 W board power) + rest of the system: ~0.45 kW per box at full load.
- **User attention:** test-window approvals and ai-01 Clanker outages (announced).
- **Agent time:** local executor sessions for box work; Copilot cloud sessions for the offline tasks (HE-003 – HE-007).
- **Storage:** Nano MXFP4 weights ~57 GB on the phase-1 box; Flash 2-bit 144–158 GB (phase 2); container images ~20–30 GB; window evidence is small.

No new hardware, no paid APIs, no cloud GPU.

## Baseline estimate

| Item | Estimate |
|---|---|
| Phase 1 box windows (M0, M2–M4): ~10 windows × ~4 h × 0.45 kW | ~18 kWh |
| Draft/MTP head tuning on the R9700: 10–20 GPU-hours × ~0.4 kW | 4–8 kWh |
| Phase 2 link bench + Flash split (only if go): ~5 windows × 4 h × 0.9 kW (two boxes) | ~18 kWh |
| Cloud agent sessions for offline tasks | 5 sessions in the normal Copilot allowance |

Total energy for both phases is about 40–45 kWh (multiply by the user's tariff).

## Guardrails (budgets/alerts/tags)

- Stop at M2 if the planner, fed measured budgets, predicts under +15%: no executor build.
- Stop at M4 if the tune gate misses the margin: no confirm run and no fork maintenance.
- Phase 2 needs a separate go after the link feasibility check.
- Every window has a planned length and ends with restore; the guard stops a window that runs past 2× its plan.
- Energy per passed task is recorded for each power profile.

## Scale assumptions

- Single user and their agents; up to 4 concurrent sessions at 256K context (the standing concurrency on the boxes).
- Phase 1 on one box; phase 2 uses both boxes and the USB4 link.
