# Executor controllers (provenance copies)

Byte-identical copies of the native executor's window and cohort controllers, committed so the parent branch
carries their provenance. Every run root also stores the exact controller it ran in `source-snapshot/controllers/`.
These files are not native sources (`curriculum.sources()` does not cover this folder) and nothing imports them
from here; the executor runs them from its session directory with `PYTHONPATH` set to a checkout.

- `local_window_controller.py`: Mac MTPLX windows (Local AI setup lease, post-commit completion, v18).
- `remote_window_controller.py` + `make_condition_home.py`: home-strix remote endpoints (dedicated boxes over
  Tailscale; no lease; stop-on-ambiguous; ssh amdgpu power; Mac-identical thinking settings).
- `run_mbr3m.py`: cloud cohorts (round 3/4 phases, reruns, deferred grading).
