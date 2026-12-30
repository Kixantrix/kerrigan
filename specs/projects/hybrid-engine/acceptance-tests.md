# Hybrid engine acceptance tests

Levels and environments follow `docs/test-strategy.md`. `local-attested-strix-r9700` = ai-02 with its R9700, driven from the Mac (on AC, lid open, under `caffeinate -i`), grading on the Mac. Test IDs are proposed paths under `hybrid-engine/tests/` in `Kixantrix/vhs-models` (not yet created).

| AC | Test | Level | Environment | Scenario |
|---|---|---|---|---|
| AC-HE-001 | `tests/test_receipt.py` | unit | cloud-linux | A complete fixture receipt validates. Removing any required field (hypothesis, box, engine commit, image digest, weights hash, config hashes, reference config, numbers, correctness result) fails with the field name. |
| AC-HE-002 | `tests/test_exactness.py` + `scenarios/exactness_on_box.md` | unit + scenario | cloud-linux + local-attested-strix-r9700 | The comparator passes identical streams and reports the first differing token otherwise. A receipt labelled lossless without a passing identity result is rejected. On the box, the fixed prompt set (≥32 prompts, ≥512 tokens, including tool-call and 128K-context prompts) runs at T=0 for each lossless change. |
| AC-HE-003 | `tests/test_receipt.py::test_lossy_needs_quality` | unit | cloud-linux | A receipt labelled lossy without a tune pass-rate comparison against the unchanged config is rejected. |
| AC-HE-004 | `tests/test_experiment_log.py` | unit | cloud-linux | Parses kerrigan `specs/projects/hybrid-engine/experiments.md`. Every hypothesis has status and opportunity estimate, every "done" row links an existing receipt, and every started experiment has a pick reason. |
| AC-HE-005 | `tests/test_window_guard.py` + `scenarios/standing_state.md` | unit + scenario | cloud-linux + local-attested-strix-r9700 | Against a fake host and sysfs tree: the guard refuses to start if another model server is resident, or the Mac is on battery or lid-closed. It always restores, including after a simulated crash. On the box, the post-window `/health`, model id and `power1_cap` equal the pre-window snapshot. |
| AC-HE-006 | `tests/test_data_hygiene.py` | unit | cloud-linux | Profiler/trainer input loaders refuse unapproved or unredacted sessions and Michael Bench scored task ids. A repo check fails if weights, session data or draft-head files are tracked. |
| AC-HE-007 | `smoke/smoke.sh` + `tests/test_smoke_script.py` | smoke + unit | local-attested-strix-r9700 + cloud-linux | Against a fake OpenAI server, the script passes, and it fails on a missing tool call. On the box, it runs before any bench run of a new build. |
