# Fitbench test plan

- **Unit:** ROI math, delegation tiers, Wilson intervals, attribution resolution, config schema.
- **Integration (cloud-linux):** fixture repo → mine → admit → run on fake cloud and fake OpenAI-compatible local endpoints through a Harbor agent → grade → attribute → report. Uses recorded fake-model fixtures so no paid inference runs in CI.
- **Egress:** run inside a network namespace with logging; assert only configured endpoints are contacted.
- **Scenario (local-attested):** energy and speed on a real GPU box (Strix Halo now; DGX-class in a pilot).
- **Regression:** Michael Bench's existing decisions reproduced from the same data (FB-012).
- **Smoke:** `fitbench init && fitbench run --demo` on a clean container in under 5 minutes, no secrets, no inference.
