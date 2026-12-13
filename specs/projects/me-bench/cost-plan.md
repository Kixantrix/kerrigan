# Me-bench cost plan (draft)

- **Development:** agent time to extract and generalise Michael Bench; no hosted infrastructure.
- **CI:** recorded fake-model fixtures only, so no paid inference in CI.
- **User-side eval cost** (shown before each run, with caps):
  - Cloud: roughly $0.05–$0.50 per task-run on Michael Bench's measured rates, times tasks, setups and repeats. Example: 30 tasks × 7 cloud setups × 3 repeats ≈ $30–300.
  - Admission audits: a blind solve plus 2 auditors per task, roughly 3× one task-run, paid once per task version.
  - Local: electricity only, reported as energy per pass.
- **Controls:** `--max-cost-usd`, screening at 1 repeat, decisions at 3, cached admission receipts.
