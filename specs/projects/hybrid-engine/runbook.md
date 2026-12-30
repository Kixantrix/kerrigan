# Runbook: Hybrid engine

Applies once implementation starts. Every step on a box runs in a local executor session (`R-local.device-io`) after the user's go for that window.

## Deploy

1. **Preflight (Mac):** on AC, lid open, battery ≥50%; driver runs under `caffeinate -i`. Record the box's standing state: `curl -s http://<box>:8731/health` and `/v1/models`.
2. **Announce** if the window touches ai-01 (Clanker depends on ai-01 :8731): post the start time and expected length before stopping anything.
3. **Free the GPUs:** stop the standing model server on that box (Halogen on ai-02, or ai-01's server only with the announcement). Confirm no model process holds `/dev/kfd` on either GPU. On ai-01 the R9700 also runs the Clanker decider; it must be stopped too, or the window must use ai-02. The guard refuses to start otherwise.
4. **Snapshot power state:** `power1_cap` for the R9700 and the current power profile, saved in the window receipt.
5. **Run the engine** in its pinned container: `/dev/kfd` and `/dev/dri` only, weights mounted read-only, `placement.yaml` and draft head mounted, listening on the test port (proposed :8741) on the LAN/tailnet interface.
6. **Smoke:** `hybrid-engine/smoke/smoke.sh http://<box>:8741`. Stop on failure.
7. **Measure** with Michael Bench in tune mode from the Mac. Grade on the Mac only.

## Operate

- One window at a time, one box at a time in phase 1. One model per GPU throughout.
- Draft/MTP is on unless a disclosed reason turns it off.
- Keep window receipts with Michael Bench evidence; tune rows are marked exploratory.

## Debug

- Stalls or timeouts: check `pmset -g log` on the Mac for sleep before blaming the engine.
- OOM on the R9700: rerun the planner with lower `budgets.yaml` headroom figures from the measured free memory.
- Slow decode vs prediction: compare measured PCIe throughput and per-layer sync time with `budgets.yaml`; check the R9700 link state in sysfs.
- Output divergence at T=0: run the comparator to find the first differing token, then switch features off one at a time.

## Rollback

The window guard always runs restore, including on failure:

1. Stop the engine container.
2. Restore the snapshotted `power1_cap` and power profile; read them back.
3. Restart the box's standing service (and the Clanker decider on ai-01 if it was stopped).
4. Confirm `/health` and the model id match the pre-window snapshot; on ai-01, post that Clanker is back.

Never swap a host's standing model. No kernel, GTT, GRUB or BIOS changes, so there is nothing below the container to roll back.

## Secrets & access

- SSH to ai-01/ai-02 from the Mac over the tailnet with the user's existing keys; nothing new is created.
- Hugging Face weights are public; no token is stored in this repo.
- Session traces and draft-head weights are private: Mac and boxes only, never committed or pushed.
