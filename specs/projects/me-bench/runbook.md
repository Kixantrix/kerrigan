# Me-bench runbook (draft)

Me-bench is a local CLI, not a hosted service; this runbook covers running it on a user's machines.

- **Install:** Python package plus Docker (or Podman). Harbor and Inspect are dependencies.
- **First run:** `me-bench init` → edit `setups.yaml` (endpoints, harnesses, hardware prices) → `me-bench mine` → `me-bench admit` → `me-bench run` → `me-bench report`.
- **Local servers:** one model server per machine during a measured window; the preflight refuses to start if another is running.
- **Failures:** harness faults rerun automatically once; task faults are excluded and listed; anything unattributed is flagged in the report.
- **Data:** task stores, results and prompt caches contain private code; keep them on the user's machines.
