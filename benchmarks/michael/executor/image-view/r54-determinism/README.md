# r54 browser determinism (native kixantrix-mb-native-v31-r54 1b74f0af = r53 + curriculum f670427f, dcf0d799)

- `MBR5-browser-determinism-mac-arm64.json`: deterministic on all three tasks (switch-v2, connect-previs-v2, voxel-v3).
- `MBR5-browser-determinism-ai-01.json`: not deterministic, on airball-shared-switch-v2 only.
  - Reference: 6/10 pass; 3 graded fails; run 4 ungraded.
  - Base: row 6 digest differs.
  - Receipt stores per-row hashes only.
- `switch-v2-rows-ai-01.json` and `switch-v2-rows-ai-01-b.json`: diagnostic reruns on ai-01 via `det_rows.py` (same `api.grade` path), keeping observed values. Not determinism receipts.
  - Run a: reference 2/10 fail, keeping rows 0 and 6.
  - Run b: reference 4/10 graded fail plus 1 ungraded, keeping every failing row.
- **Finding:** each graded flip is a random row failing with `page.goto: Timeout 5000ms exceeded … waiting until "load"`, about 4.5 s slower overall. The v2 5 s action bound also bounds navigation.
- **Second finding:** ungraded runs are Chromium launch failures ("browserType.launch: Target page, context or browser has been closed"), recovered on retry or persisting. This is ai-01's single-process amd64 browser model.
