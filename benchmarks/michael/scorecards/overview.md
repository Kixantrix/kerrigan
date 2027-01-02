# Model overview

Generated from verified ledgers; do not hand-edit. Cloud and local are never pooled in one cell. Cost = native copilotUsage.total_nano_aiu × 10⁻⁹ AI credits × $0.01 per credit (GitHub's published rate, checked 2026-11-28). Local inference is $0 spend; energy unknown. Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, ga2-palette-conformance-v3, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, orchestrate-voice-integration-v5, research-cs-speech-stack, research-serverless-cost-v2, research-serverless-cost-v3, review-conflict-predictor-v3, sl-possession-model-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

## Best run per model

One row per base model: its best usable configuration. Selection: highest **full-set pass rate** over all 26 current tasks (unrun, unfit and budget-noncompleted tasks count as not passed, so a small denominator cannot win), then median task time, then cost. Superseded, control and deprioritized rows are not eligible. Every run is in **All runs** below.

| Model | Best configuration | Full-set pass | Matched score (95% Wilson) | Coverage | Median task time | In / out tok/s (median) | Cached % | Cost or energy per pass | Top failure pattern |
|---|---|---:|---|---|---:|---|---:|---|---|
| Claude Sonnet 5.5 | [Claude Sonnet 5.5](claude-sonnet-5.5.md) | 92% | 92%; raw 72/78 (84%–96%) | 26/26 | 28s | n/a / n/a | 90% | $0.146 | `stale-derived-document` ×2 |
| MAI Code 2 | [MAI Code 2](mai-code-2.md) | 87% | 87%; raw 68/78 (78%–93%) | 26/26 | 113s | n/a / n/a | 87% | $0.058 | `unsupported-defect-claim` ×4 |
| Claude Opus 5.5 | [Claude Opus 5.5](claude-opus-5.5.md) | 97% | 97%; raw 76/78 (91%–99%) | 26/26 | 64s | n/a / n/a | 92% | $0.405 | `wrong-domain-rule` ×2 |
| GPT 6.2 Sol | [GPT 6.2 Sol](gpt-6.2-sol.md) | 99% | 99%; raw 77/78 (93%–100%) | 26/26 | 89s | n/a / n/a | 96% | $0.201 | `model-failure-unclassified` ×1 |
| GPT 6.2 Astra | [GPT 6.2 Astra](gpt-6.2-astra.md) | 100% | 100%; raw 78/78 (95%–100%) | 26/26 | 69s | n/a / n/a | 93% | $0.441 | none |
| Gemini 4 Neon | [Gemini 4 Neon](gemini-4-neon.md) | 100% | 100%; raw 78/78 (95%–100%) | 26/26 | 155s | n/a / n/a | 75% | $0.423 | none |
| GPT 5.6 Sol | [GPT 5.6 Sol](gpt-5.6-sol.md) | 97% | 97%; raw 76/78 (91%–99%) | 26/26 | 95s | n/a / n/a | 92% | $0.462 | `unsupported-defect-claim` ×2 |
| Inkling-2-mini | [Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools)](inkling-2-mini-home-strix.md) | 77% | 77%; raw 20/26 (58%–89%) | 26/26 | 297s | n/a / n/a | 95% | 53 kJ/pass | `stale-derived-document` ×1 |
| GLM-5.3-Flash | [GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools)](glm-5.3-flash-home-strix.md) | 19% | 100%; raw 5/5 (57%–100%) | 5/26 | 2441s | n/a / n/a | 98% | 207 kJ/pass | none |
| Qwen3.8-Flash-Next | [Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools)](halogen-qwen3.8-flash-next-home-strix.md) | 100% | 100%; raw 26/26 (87%–100%) | 26/26 | 186s | 902 / 89 | n/a | 28 kJ/pass | none |
| DeepSeek V4 Flash | [DeepSeek V4 Flash (home Strix, TWO boxes, ds4 pipeline Q4 over USB4, 8-task subset, split tools)](deepseek-v4-flash-ds4-twobox-home-strix.md) | 8% | 50%; raw 2/4 (15%–85%) | 4/26 | 2317s | n/a / n/a | 34% | 249 kJ/pass | `budget-noncompletion` ×1 |
| Qwen4-35B-A3B | [Qwen4-35B-A3B (user's Mac, MTPLX 3.0.0 Bare-Speed pack, native MTP depth 3, ctx 262K, SSD session cache, Qwen-recommended sampling, full 26)](qwen4-35b-a3b-mac-mtplx300-bare-speed-home-strix.md) | 81% | 81%; raw 21/26 (62%–91%) | 26/26 | 102s | 2008 / 163 | 96% | n/a (energy not measured) | `model-failure-unclassified` ×3 |
| Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, low effort, N=1; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | [Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, low effort, N=1; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](paiton-glimmer-r9700-low-cli-byok-v30.md) | 88% | 88%; raw 23/26 (71%–96%) | 26/26 | 26s | n/a / n/a | 90% | n/a (energy not measured) | `wrong-domain-rule` ×1 |
| Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=8; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | [Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=8; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](paiton-glimmer-r9700-medium-n8-cli-byok-v30.md) | 85% | 85%; raw 22/26 (66%–94%) | 26/26 | 84s | n/a / n/a | 90% | n/a (energy not measured) | `model-failure-unclassified` ×2 |
| Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=4 co-run with Nano on the iGPU; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | [Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=4 co-run with Nano on the iGPU; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](paiton-glimmer-r9700-medium-n4-colo-cli-byok-v30.md) | 77% | 77%; raw 20/26 (58%–89%) | 26/26 | 57s | n/a / n/a | 91% | n/a (energy not measured) | `model-failure-unclassified` ×3 |
| NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort, N=4 co-run with Glimmer; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | [NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort, N=4 co-run with Glimmer; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](crucible-nano-high-n4-colo-cli-byok-v30.md) | 96% | 96%; raw 25/26 (81%–99%) | 26/26 | 627s | n/a / n/a | 96% | n/a (energy not measured) | `ignored-existing-state` ×1 |
| NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort (medium requested, rendered as high), N=4 shared queue; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled) | [NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort (medium requested, rendered as high), N=4 shared queue; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled)](crucible-nano-high-n4-cli-byok-v31-strix.md) | 92% | 92%; raw 24/26 (76%–98%) | 26/26 | 597s | n/a / n/a | 96% | n/a (energy not measured) | `ignored-existing-state` ×1 |
| NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E: R9700 trunk/KV + 2 whole and 120/512 split expert layers, rest on the iGPU; vision on; hybrid KV; high effort, N=8; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-01; numerically equivalent, never pooled) | [NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E: R9700 trunk/KV + 2 whole and 120/512 split expert layers, rest on the iGPU; vision on; hybrid KV; high effort, N=8; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-01; numerically equivalent, never pooled)](crucible-nano-splitE-vis-high-n8-cli-byok-v31-strix.md) | 92% | 92%; raw 24/26 (76%–98%) | 26/26 | 638s | n/a / n/a | 96% | n/a (energy not measured) | `wrong-domain-rule` ×1 |
| NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, low effort, N=4; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled) | [NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, low effort, N=4; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled)](crucible-nano-low-n4-cli-byok-v31-strix.md) | 81% | 81%; raw 21/26 (62%–91%) | 26/26 | 379s | n/a / n/a | 96% | n/a (energy not measured) | `unsupported-defect-claim` ×2 |
| Muse-Glimmer-1.5-30B (Mac M5 Max, Splash 1.9.3 INT4 + DFlash-2, medium effort; 8-task subset; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled) | [Muse-Glimmer-1.5-30B (Mac M5 Max, Splash 1.9.3 INT4 + DFlash-2, medium effort; 8-task subset; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled)](splash-glimmer-mac-medium-cli-byok-v30.md) | 31% | 100%; raw 8/8 (68%–100%) | 8/26 | 49s | n/a / n/a | 94% | n/a (energy not measured) | none |
| DeepSeek-V4.1-Flash-1214 | [DeepSeek-V4.1-Flash-1214 (home Strix, StrixFold TP2, 1M pool x 4 streams; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](strixfold-dsv41-1214-cli-byok-v30.md) | 96% | 96%; raw 25/26 (81%–99%) | 26/26 | 522s | n/a / n/a | 87% | n/a (energy not measured) | `claimed-fix-not-implemented` ×1 |

## How to choose

1. **Spend to get a task done:** read *Cost per verified pass*. It is the full-suite cost (every task once, failed attempts included) divided by the expected number of passes, so a cheap model that fails often is charged for its retries.
2. **Tied on correctness:** models whose 95% Wilson interval on scored attempts over the matched tasks overlaps the best model's (GPT 6.2 Astra, matched 100%). Differences inside this set are not statistically distinguishable at this sample size.
3. **Then trade time against cost inside the tie set.** ★ marks the Pareto frontier: no other tied model is both faster and cheaper per verified pass.

| Tied model | Matched score (95% Wilson, attempts) | Matched median verified | Cost per verified pass | Top failure pattern | Frontier |
|---|---:|---:|---:|---|---|
| GPT 6.2 Astra | 100% (95%–100%) | 69s | $0.441 | none |  |
| Gemini 4 Neon | 100% (95%–100%) | 155s | $0.423 | none |  |
| GPT 6.2 Sol | 99% (93%–100%) | 89s | $0.201 | `model-failure-unclassified` ×1 |  |
| Claude Opus 5.5 | 97% (91%–99%) | 64s | $0.405 | `wrong-domain-rule` ×2 |  |
| GPT 5.6 Sol | 97% (91%–99%) | 95s | $0.462 | `unsupported-defect-claim` ×2 |  |
| Claude Sonnet 5.5 (Copilot CLI native, parallel tools ON v30; single repeat, control, not pooled) | 96% (81%–99%) | 26s | $0.134 | `model-failure-unclassified` ×1 | ★ |
| Claude Sonnet 5.5 (split tools control, single repeat, not pooled) | 94% (73%–99%) | 33s | $0.159 (incomplete) | `wrong-domain-rule` ×1 |  |
| Claude Sonnet 5.5 | 92% (84%–96%) | 28s | $0.146 | `stale-derived-document` ×2 |  |

Not tied (clearly lower correctness): MAI Code 2, MAI Code 2 (split tools control, single repeat, not pooled). Figures marked incomplete lack measured cost on some tasks, so the frontier for them is provisional.

4. **Per-work-type overrides** (cloud; ≥4 attempts, ≥25 points below the best, and the 95% upper bound below the best rate):

- **Claude Sonnet 5.5 on Design:** 4/6 vs best 100%; mostly `stale-derived-document`. Prefer another model for this work type.
- **MAI Code 2 on Design:** 3/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Orchestrate:** 4/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **MAI Code 2 on Orchestrate:** 4/6 vs best 100%; mostly `unsupported-defect-claim`. Prefer another model for this work type.
- **MAI Code 2 on Research:** 6/9 vs best 100%; mostly `model-failure-unclassified`. Prefer another model for this work type.

## All runs

Every row and condition, grouped by base model. ★ marks the row chosen above; superseded, control and deprioritized rows are marked. Throughput is per request, median [p10–p90]; n/a where the runtime does not report it (cloud APIs report no timings).

**Matched score** = for each of the same 26 tasks, the share of that model's scored repeats that passed, averaged across tasks, so every model is scored on the same task list.

Cost, tokens and time are matched the same way: per task first (mean over that model's measured runs), then across the same tasks. Full-suite cost = running every task once; cost per verified pass = full-suite cost ÷ expected passes (Σ per-task pass rates).

| Model | Deployment | Matched score | Coverage | Not scored | Matched median verified | Matched tokens in / out per task | Input tok/s | Output tok/s | Cached % | TTFT | Matched cost per task (coverage) | Full-suite cost | Cost per verified pass | Raw attempts (95% Wilson) | Raw cost per run | Top failure pattern | Anchors raw / adjusted |
|---|---|---:|---|---|---:|---:|---|---|---:|---:|---|---:|---:|---|---|---|---|
| ★ [Claude Sonnet 5.5](claude-sonnet-5.5.md) | cloud | 92% | tasks: 26/26, repeats: 3 | — | 28s | 216,215 / 6,122 | n/a | n/a | 90% | n/a | $0.134 (26/26 tasks) | $3.49 | $0.146 | 72/78 (84%–96%) | $0.141/run | `stale-derived-document` ×2 | 18/21 / 18/21 |
| [Claude Sonnet 5.5 (Copilot CLI native, parallel tools ON v30; single repeat, control, not pooled)](claude-sonnet-5.5-parallel-v30.md) *(control)* | cloud | 96% | tasks: 26/26, repeats: 1 | — | 26s | 138,698 / 6,218 | n/a | n/a | 84% | n/a | $0.129 (26/26 tasks) | $3.35 | $0.134 | 25/26 (81%–99%) | $0.129/run | `model-failure-unclassified` ×1 | — |
| [Claude Sonnet 5.5 (split tools control, single repeat, not pooled)](claude-sonnet-5.5-split.md) *(control)* | cloud | 94% | tasks: 17/26, repeats: 1 | — | 33s | 235,474 / 7,064 (17/26 tasks) | n/a | n/a | 90% | n/a | $0.149 (17/26 tasks, incomplete) | $2.54 (incomplete) | $0.159 (incomplete) | 16/17 (73%–99%) | $0.149/run | `wrong-domain-rule` ×1 | — |
| ★ [MAI Code 2](mai-code-2.md) | cloud | 87% | tasks: 26/26, repeats: 3 | 1 excluded: task fault | 113s | 356,324 / 7,373 | n/a | n/a | 87% | n/a | $0.051 (26/26 tasks) | $1.31 | $0.058 | 68/78 (78%–93%) | $0.052/run | `unsupported-defect-claim` ×4 | 17/21 / 17/20 |
| [MAI Code 2 (split tools control, single repeat, not pooled)](mai-code-2-split.md) *(control)* | cloud | 82% | tasks: 17/26, repeats: 1 | — | 119s | 311,084 / 8,192 (17/26 tasks) | n/a | n/a | 88% | n/a | $0.046 (17/26 tasks, incomplete) | $0.79 (incomplete) | $0.056 (incomplete) | 14/17 (59%–94%) | $0.046/run | `stale-derived-document` ×1 | — |
| ★ [Claude Opus 5.5](claude-opus-5.5.md) | cloud | 97% | tasks: 26/26, repeats: 3 | 1 excluded: task fault | 64s | 336,803 / 9,853 | n/a | n/a | 92% | n/a | $0.394 (26/26 tasks) | $10.25 | $0.405 | 76/78 (91%–99%) | $0.394/run | `wrong-domain-rule` ×2 | 19/21 / 19/19 |
| ★ [GPT 6.2 Sol](gpt-6.2-sol.md) | cloud | 99% | tasks: 26/26, repeats: 3 | 2 excluded: task fault | 89s | 646,959 / 7,046 | n/a | n/a | 96% | n/a | $0.199 (26/26 tasks) | $5.17 | $0.201 | 77/78 (93%–100%) | $0.199/run | `model-failure-unclassified` ×1 | 19/21 / 19/19 |
| ★ [GPT 6.2 Astra](gpt-6.2-astra.md) | cloud | 100% | tasks: 26/26, repeats: 3 | — | 69s | 259,342 / 4,162 | n/a | n/a | 93% | n/a | $0.441 (26/26 tasks) | $11.47 | $0.441 | 78/78 (95%–100%) | $0.441/run | none | 20/21 / 20/20 |
| ★ [Gemini 4 Neon](gemini-4-neon.md) | cloud | 100% | tasks: 26/26, repeats: 3 | 2 excluded: task fault | 155s | 166,574 / 18,597 | n/a | n/a | 75% | n/a | $0.423 (26/26 tasks) | $11.01 | $0.423 | 78/78 (95%–100%) | $0.423/run | none | 20/21 / 20/20 |
| ★ [GPT 5.6 Sol](gpt-5.6-sol.md) | cloud | 97% | tasks: 26/26, repeats: 3 | 2 excluded: task fault | 95s | 426,272 / 7,521 | n/a | n/a | 92% | n/a | $0.450 (26/26 tasks) | $11.69 | $0.462 | 76/78 (91%–99%) | $0.450/run | `unsupported-defect-claim` ×2 | 18/21 / 18/21 |
| [Inkling-2-mini (local, native config, split tools)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split.md) | local laptop | 85% | tasks fitted: 20/26, repeats: 1 | 1 excluded: task fault, 2 harness-blocked: Mac attribution guard | 243s | 464,573 / 19,701 (20/26 tasks) | 999 [282–1695] | 73 [56–108] | 96% | 0.36s | $0.000 (20/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 17/20 (64%–95%) | $0.000/run | `wrong-domain-rule` ×1 | — |
| [Inkling-2-mini (local, native/tokenizer config)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer.md) | local laptop | 50% | tasks fitted: 14/26, repeats: 1 | 3 pending rerun, 1 excluded: task fault | 270s | 349,900 / 14,845 (14/26 tasks) | 1017 [244–1759] | 82 [54–114] | 97% | 0.41s | $0.000 (14/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 7/14 (27%–73%) | $0.000/run | `model-failure-unclassified` ×3 | — |
| [Inkling-2-mini (local, earlier hybrid config)](mtplx-inkling-2-mini-optimized-quality.md) | local laptop | 65% | tasks fitted: 10/26, repeats: 1–2 | 7 pending rerun, 1 excluded: task fault | 135s | 108,782 / 7,791 (10/26 tasks) | 1186 [424–1926] | 93 [61–126] | 93% | 0.36s | $0.000 (10/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 11/17 (41%–83%) | $0.000/run | `premature-stop-without-edit` ×4 | — |
| [Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools)](luce-home-strix.md) | self-hosted infrastructure | 91% | tasks fitted: 22/26, repeats: 1 | 1 excluded: task fault | 470s | 1,055,603 / 32,967 (22/26 tasks) | 416 [174–696] | 56 [32–89] | 98% | n/a | $0.000 (22/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 20/22 (72%–97%) | $0.000/run | `budget-noncompletion` ×1 | — |
| [Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools)](inkling-2-mini-sq-20-home-strix.md) | self-hosted infrastructure | 76% | tasks fitted: 17/26, repeats: 1 | — | 383s | 716,442 / 25,466 (17/26 tasks) | 487 [88–1214] | 39 [25–54] | 98% | n/a | $0.000 (17/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 13/17 (53%–90%) | $0.000/run | `unsupported-defect-claim` ×2 | — |
| ★ [Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools)](inkling-2-mini-home-strix.md) | self-hosted infrastructure | 77% | tasks fitted: 26/26, repeats: 1 | 1 excluded: task fault | 297s | 707,409 / 24,157 | n/a | n/a | 95% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 20/26 (58%–89%) | $0.000/run | `stale-derived-document` ×1 | — |
| [luce-home-strix-superseded-v1](luce-home-strix-superseded-v1.md) *(superseded)* | self-hosted infrastructure | 88% | tasks fitted: 16/26, repeats: 1 | 1 pending rerun, 1 excluded: task fault | 457s | 1,034,528 / 34,257 (16/26 tasks) | 401 [170–705] | 57 [34–89] | 98% | n/a | $0.000 (16/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 14/16 (64%–97%) | $0.000/run | `ignored-existing-state` ×1 | — |
| [Qwen 3.8 27B (local, native config, split tools)](mtplx-qwen38-27b-optimized-speed-split.md) *(partial (deprioritized by user))* | local laptop | 100% | tasks fitted: 5/26, repeats: 1–2 | 3 pending rerun | 367s | 132,070 / 15,266 (5/26 tasks) | 484 [231–660] | 44 [37–71] | 95% | 0.99s | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 6/6 (61%–100%) | $0.000/run | none | — |
| [Bonsai 2 27B (local, native config, split tools)](mtplx-bonsai-2-27b-optimized-speed-split.md) *(partial (deprioritized by user))* | local laptop | 80% | tasks fitted: 5/26, repeats: 1 | 5 pending rerun, 1 excluded: task fault | 742s | 477,898 / 35,783 (5/26 tasks) | 386 [199–644] | 48 [35–70] | 98% | 0.62s | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 4/5 (38%–96%) | $0.000/run | `model-failure-unclassified` ×1 | — |
| ★ [GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools)](glm-5.3-flash-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 5/26, repeats: 1 | 8 unscored (stopped early by user) | 2441s | 299,771 / 21,368 (5/26 tasks) | n/a | n/a | 98% | n/a | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 5/5 (57%–100%) | $0.000/run | none | — |
| ★ [Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools)](halogen-qwen3.8-flash-next-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 26/26, repeats: 1 | — | 186s | 481,931 / 22,574 | 902 [275–1549] | 89 [73–112] | n/a | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 26/26 (87%–100%) | $0.000/run | none | — |
| [Qwen3.8-Flash-Next (home Strix, Lucebox UD-Q4_K_XL + MTP, T=0, split tools)](qwen3.8-flash-next-luce-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 24/26, repeats: 1 | 2 pending rerun | 336s | 339,150 / 19,830 (24/26 tasks) | 574 [105–982] | 50 [42–65] | 97% | n/a | $0.000 (24/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 24/24 (86%–100%) | $0.000/run | none | — |
| [Qwen3.8-Flash-Next ABLITERATED (home Strix, Lucebox UD-Q4_K_XL mrfakename build + stock MTP, T=0, 8-task subset, split tools)](qwen3.8-flash-next-luce-abliterated-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 8/26, repeats: 1 | — | 332s | 446,379 / 17,716 (8/26 tasks) | 575 [108–956] | 48 [41–67] | 97% | n/a | $0.000 (8/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 8/8 (68%–100%) | $0.000/run | none | — |
| [Qwen3.8-Flash-Next (home Strix ai-01, Halogen 0.21.0 standing, 4 x 256K; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](halogen-qwen3.8-flash-next-cli-byok-v30.md) | self-hosted infrastructure | 92% | tasks fitted: 26/26, repeats: 1 | — | 214s | 372,501 / 22,323 | n/a | n/a | 96% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 24/26 (76%–98%) | $0.000/run | `unsupported-defect-claim` ×1 | — |
| [DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, prior reasoning resent in history; disclosed variant)](deepseek-v4-flash-luce-resent-home-strix.md) | self-hosted infrastructure | 25% | tasks fitted: 4/26, repeats: 1 | 14 pending rerun | 1118s | 396,879 / 78,606 (4/26 tasks) | 198 [30–357] | 35 [30–42] | 97% | n/a | $0.000 (4/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 1/4 (5%–70%) | $0.000/run | `budget-noncompletion` ×3 | — |
| [DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, split tools)](deepseek-v4-flash-luce-home-strix.md) | self-hosted infrastructure | 0% | tasks fitted: 3/26, repeats: 1 | 2 pending rerun | — | 450,526 / 65,897 (3/26 tasks) | 244 [27–385] | 34 [30–41] | 97% | n/a | $0.000 (3/26 tasks, incomplete) | $0.00 (incomplete) | — | 0/3 (0%–56%) | $0.000/run | `budget-noncompletion` ×3 | — |
| ★ [DeepSeek V4 Flash (home Strix, TWO boxes, ds4 pipeline Q4 over USB4, 8-task subset, split tools)](deepseek-v4-flash-ds4-twobox-home-strix.md) | self-hosted infrastructure | 50% | tasks fitted: 4/26, repeats: 1 | 1 pending rerun | 2317s | 168,754 / 11,067 (4/26 tasks) | n/a | n/a | 34% | n/a | $0.000 (4/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 2/4 (15%–85%) | $0.000/run | `budget-noncompletion` ×1 | — |
| [Qwen4-35B-A3B (home Strix ai-01, Halogen 0.23.2 ht4 + drafter-v2, 16 slots / 1M pool, Qwen sampling + server think penalty, full 26)](halogen-qwen4-35b-a3b-0232-home-strix.md) | self-hosted infrastructure | 80% | tasks fitted: 25/26, repeats: 1 | 1 excluded: task fault | 102s | 398,712 / 22,259 (25/26 tasks) | 1996 [471–3184] | 186 [119–236] | 92% | n/a | $0.000 (25/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 20/25 (61%–91%) | $0.000/run | `model-failure-unclassified` ×4 | — |
| [Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q4_K_XL, ctx 131K, full 26)](qwen4-35b-a3b-mac-q4kxl-131k-qrec-home-strix.md) | self-hosted infrastructure | 76% | tasks fitted: 25/26, repeats: 1 | 1 pending rerun | 135s | 301,200 / 19,078 (25/26 tasks) | 1096 [228–1362] | 81 [71–93] | 96% | n/a | $0.000 (25/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 19/25 (57%–89%) | $0.000/run | `runaway-generation` ×2 | — |
| ★ [Qwen4-35B-A3B (user's Mac, MTPLX 3.0.0 Bare-Speed pack, native MTP depth 3, ctx 262K, SSD session cache, Qwen-recommended sampling, full 26)](qwen4-35b-a3b-mac-mtplx300-bare-speed-home-strix.md) | self-hosted infrastructure | 81% | tasks fitted: 26/26, repeats: 1 | — | 102s | 393,915 / 18,434 | 2008 [318–3540] | 163 [121–197] | 96% | 0.33s | $0.000 (26/26 tasks) | $0.00 | $0.000 | 21/26 (62%–91%) | $0.000/run | `model-failure-unclassified` ×3 | — |
| [Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q3_K_XL, ctx 262K, full 26)](qwen4-35b-a3b-mac-q3kxl-262k-qrec-home-strix.md) | self-hosted infrastructure | 84% | tasks fitted: 25/26, repeats: 1 | 1 excluded: task fault | 250s | 309,984 / 20,886 (25/26 tasks) | 1122 [239–1401] | 83 [73–94] | 96% | n/a | $0.000 (25/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 21/25 (65%–94%) | $0.000/run | `model-failure-unclassified` ×2 | — |
| [Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q4_K_M, ctx 131K, full 26)](qwen4-35b-a3b-mac-q4km-131k-qrec-home-strix.md) | self-hosted infrastructure | 81% | tasks fitted: 26/26, repeats: 1 | — | 238s | 291,657 / 20,558 | 1115 [224–1339] | 80 [70–91] | 96% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 21/26 (62%–91%) | $0.000/run | `stale-derived-document` ×1 | — |
| [Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q4_K_XL, ctx 131K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26)](qwen4-35b-a3b-mac-q4kxl-131k-clean-home-strix.md) | self-hosted infrastructure | 79% | tasks fitted: 24/26, repeats: 1 | 2 pending rerun | 213s | 232,178 / 20,848 (24/26 tasks) | 1071 [225–1354] | 85 [77–99] | 96% | n/a | $0.000 (24/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 19/24 (60%–91%) | $0.000/run | `runaway-generation` ×4 | — |
| [Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q3_K_XL, ctx 262K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26)](qwen4-35b-a3b-mac-q3kxl-262k-clean-home-strix.md) | self-hosted infrastructure | 62% | tasks fitted: 26/26, repeats: 1 | — | 242s | 206,550 / 23,754 | 1122 [238–1439] | 87 [79–99] | 95% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 16/26 (43%–78%) | $0.000/run | `runaway-generation` ×8 | — |
| [Qwen4-35B-A3B (user's Mac, CLEAN: UD-IQ4_XS, ctx 131K; partial, stopped by scope change)](qwen4-35b-a3b-mac-iq4xs-131k-partial-home-strix.md) | self-hosted infrastructure | 80% | tasks fitted: 5/26, repeats: 1 | 1 pending rerun | 121s | 122,161 / 11,028 (5/26 tasks) | 982 [241–1409] | 91 [82–108] | 94% | n/a | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 4/5 (38%–96%) | $0.000/run | `ignored-existing-state` ×1 | — |
| [Qwen4-35B-A3B (user's Mac, UD-Q2_K_XL, ctx 131K/262K gates + 8-task subset; co-resident Inkling)](qwen4-35b-a3b-mac-q2kxl-coresident-home-strix.md) | self-hosted infrastructure | 83% | tasks fitted: 6/26, repeats: 1 | 1 pending rerun | 95s | 143,243 / 8,051 (6/26 tasks) | 1224 [275–1473] | 95 [85–107] | 93% | n/a | $0.000 (6/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 5/6 (44%–97%) | $0.000/run | `model-failure-unclassified` ×1 | — |
| [Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-Q4_K_XL, ctx 262K, MTP, T=0, 8-task subset)](qwen4-35b-a3b-mac-q4kxl-262k-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 1/26, repeats: 1 | 1 pending rerun | 122s | 139,540 / 10,692 (1/26 tasks) | 1194 [256–1457] | 100 [93–105] | 94% | n/a | $0.000 (1/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 1/1 (21%–100%) | $0.000/run | none | — |
| [Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-IQ4_XS, ctx 262K, MTP, T=0, 8-task subset)](qwen4-35b-a3b-mac-iq4xs-262k-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 3/26, repeats: 1 | 1 pending rerun | 140s | 84,786 / 10,958 (3/26 tasks) | 1142 [253–1385] | 99 [82–106] | 93% | n/a | $0.000 (3/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 3/3 (44%–100%) | $0.000/run | none | — |
| [Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-Q4_K_XL, ctx 131K, MTP, T=0, 8-task subset)](qwen4-35b-a3b-mac-q4kxl-131k-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 3/26, repeats: 1 | 1 pending rerun | 107s | 104,220 / 8,501 (3/26 tasks) | 1208 [256–1469] | 96 [86–105] | 93% | n/a | $0.000 (3/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 3/3 (44%–100%) | $0.000/run | none | — |
| [Qwen4-35B-A3B (home Strix, llama.cpp Vulkan UD-Q4_K_XL, ctx 65K, T=0, 8-task subset, split tools)](qwen4-35b-a3b-lcpp-home-strix.md) | self-hosted infrastructure | 83% | tasks fitted: 6/26, repeats: 1 | 2 pending rerun | 259s | 168,529 / 11,742 (6/26 tasks) | 822 [203–1016] | 46 [44–48] | 94% | n/a | $0.000 (6/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 5/6 (44%–97%) | $0.000/run | `model-failure-unclassified` ×1 | — |
| ★ [Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, low effort, N=1; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](paiton-glimmer-r9700-low-cli-byok-v30.md) | self-hosted infrastructure | 88% | tasks fitted: 26/26, repeats: 1 | — | 26s | 159,915 / 4,400 | n/a | n/a | 90% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 23/26 (71%–96%) | $0.000/run | `wrong-domain-rule` ×1 | — |
| ★ [Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=8; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](paiton-glimmer-r9700-medium-n8-cli-byok-v30.md) | self-hosted infrastructure | 85% | tasks fitted: 26/26, repeats: 1 | — | 84s | 194,944 / 7,017 | n/a | n/a | 90% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 22/26 (66%–94%) | $0.000/run | `model-failure-unclassified` ×2 | — |
| ★ [Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=4 co-run with Nano on the iGPU; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](paiton-glimmer-r9700-medium-n4-colo-cli-byok-v30.md) | self-hosted infrastructure | 77% | tasks fitted: 26/26, repeats: 1 | — | 57s | 227,950 / 7,202 | n/a | n/a | 91% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 20/26 (58%–89%) | $0.000/run | `model-failure-unclassified` ×3 | — |
| ★ [NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort, N=4 co-run with Glimmer; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](crucible-nano-high-n4-colo-cli-byok-v30.md) | self-hosted infrastructure | 96% | tasks fitted: 26/26, repeats: 1 | — | 627s | 522,561 / 32,699 | n/a | n/a | 96% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 25/26 (81%–99%) | $0.000/run | `ignored-existing-state` ×1 | — |
| ★ [NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort (medium requested, rendered as high), N=4 shared queue; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled)](crucible-nano-high-n4-cli-byok-v31-strix.md) | self-hosted infrastructure | 92% | tasks fitted: 26/26, repeats: 1 | — | 597s | 536,739 / 30,444 | n/a | n/a | 96% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 24/26 (76%–98%) | $0.000/run | `ignored-existing-state` ×1 | — |
| ★ [NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E: R9700 trunk/KV + 2 whole and 120/512 split expert layers, rest on the iGPU; vision on; hybrid KV; high effort, N=8; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-01; numerically equivalent, never pooled)](crucible-nano-splitE-vis-high-n8-cli-byok-v31-strix.md) | self-hosted infrastructure | 92% | tasks fitted: 26/26, repeats: 1 | — | 638s | 557,145 / 31,297 | n/a | n/a | 96% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 24/26 (76%–98%) | $0.000/run | `wrong-domain-rule` ×1 | — |
| ★ [NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, low effort, N=4; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled)](crucible-nano-low-n4-cli-byok-v31-strix.md) | self-hosted infrastructure | 81% | tasks fitted: 26/26, repeats: 1 | — | 379s | 509,195 / 25,488 | n/a | n/a | 96% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 21/26 (62%–91%) | $0.000/run | `unsupported-defect-claim` ×2 | — |
| ★ [Muse-Glimmer-1.5-30B (Mac M5 Max, Splash 1.9.3 INT4 + DFlash-2, medium effort; 8-task subset; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled)](splash-glimmer-mac-medium-cli-byok-v30.md) | local laptop | 100% | tasks fitted: 8/26, repeats: 1 | — | 49s | 228,686 / 5,890 (8/26 tasks) | n/a | n/a | 94% | n/a | $0.000 (8/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 8/8 (68%–100%) | $0.000/run | none | — |
| ★ [DeepSeek-V4.1-Flash-1214 (home Strix, StrixFold TP2, 1M pool x 4 streams; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)](strixfold-dsv41-1214-cli-byok-v30.md) | self-hosted infrastructure | 96% | tasks fitted: 26/26, repeats: 1 | — | 522s | 453,766 / 32,064 | n/a | n/a | 87% | n/a | $0.000 (26/26 tasks) | $0.00 | $0.000 | 25/26 (81%–99%) | $0.000/run | `claimed-fix-not-implemented` ×1 | — |
| [DeepSeek-V4.1-Flash-1214 (home Strix, TWO boxes, StrixFold TP2 over ONE USB4 cable, nixlab EXL3 2.91bpw @31507125 local lock, CONTEXT 256K / 4 streams, DSpark drafts, full 26)](strixfold-dsv41-1214-home-strix.md) | self-hosted infrastructure | 96% | tasks fitted: 25/26, repeats: 1 | 1 pending rerun | 580s | 427,791 / 29,923 (25/26 tasks) | n/a | n/a | 86% | n/a | $0.000 (25/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 24/25 (80%–99%) | $0.000/run | `runaway-generation` ×1 | — |

## Cost reconciliation

Native cost includes uncached input, cache reads and writes, output and reasoning; it is a list-price equivalent before plan allowances. The estimate uses the dated rate snapshot (2026-11-28).

| Model | Native $/run | List-price estimate $/run | Difference | Reasoning accounting | Flag (>15%) |
|---|---:|---:|---:|---|---|
| Claude Sonnet 5.5 | 0.141 | 0.141 | +0% | inside output | no |
| MAI Code 2 | 0.052 | 0.052 | -0% | inside output | no |
| Claude Opus 5.5 | 0.394 | 0.394 | +0% | inside output | no |
| GPT 6.2 Sol | 0.199 | 0.199 | +0% | inside output | no |
| GPT 6.2 Astra | 0.441 | 0.441 | +0% | inside output | no |
| Gemini 4 Neon | 0.423 | 0.423 | +0% | inside output | no |
| GPT 5.6 Sol | 0.450 | 0.450 | +0% | inside output | no |

Raw attempt counts differ because Sonnet and MAI also ran earlier rounds with three repeats, the newer models started with one screen attempt per task, and harness-fault, task-fault and local input-admission runs are not scored (shown under Not scored).

## Pass rate by work type

| Work type | Claude Sonnet 5.5 | Claude Sonnet 5.5 (Copilot CLI native, parallel tools ON v30; single repeat, control, not pooled) | Claude Sonnet 5.5 (split tools control, single repeat, not pooled) | MAI Code 2 | MAI Code 2 (split tools control, single repeat, not pooled) | Claude Opus 5.5 | GPT 6.2 Sol | GPT 6.2 Astra | Gemini 4 Neon | GPT 5.6 Sol | Inkling-2-mini (local, native config, split tools) | Inkling-2-mini (local, native/tokenizer config) | Inkling-2-mini (local, earlier hybrid config) | Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools) | Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools) | Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools) | luce-home-strix-superseded-v1 | Qwen 3.8 27B (local, native config, split tools) | Bonsai 2 27B (local, native config, split tools) | GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools) | Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools) | Qwen3.8-Flash-Next (home Strix, Lucebox UD-Q4_K_XL + MTP, T=0, split tools) | Qwen3.8-Flash-Next ABLITERATED (home Strix, Lucebox UD-Q4_K_XL mrfakename build + stock MTP, T=0, 8-task subset, split tools) | Qwen3.8-Flash-Next (home Strix ai-01, Halogen 0.21.0 standing, 4 x 256K; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, prior reasoning resent in history; disclosed variant) | DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, split tools) | DeepSeek V4 Flash (home Strix, TWO boxes, ds4 pipeline Q4 over USB4, 8-task subset, split tools) | Qwen4-35B-A3B (home Strix ai-01, Halogen 0.23.2 ht4 + drafter-v2, 16 slots / 1M pool, Qwen sampling + server think penalty, full 26) | Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q4_K_XL, ctx 131K, full 26) | Qwen4-35B-A3B (user's Mac, MTPLX 3.0.0 Bare-Speed pack, native MTP depth 3, ctx 262K, SSD session cache, Qwen-recommended sampling, full 26) | Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q3_K_XL, ctx 262K, full 26) | Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q4_K_M, ctx 131K, full 26) | Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q4_K_XL, ctx 131K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26) | Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q3_K_XL, ctx 262K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26) | Qwen4-35B-A3B (user's Mac, CLEAN: UD-IQ4_XS, ctx 131K; partial, stopped by scope change) | Qwen4-35B-A3B (user's Mac, UD-Q2_K_XL, ctx 131K/262K gates + 8-task subset; co-resident Inkling) | Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-Q4_K_XL, ctx 262K, MTP, T=0, 8-task subset) | Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-IQ4_XS, ctx 262K, MTP, T=0, 8-task subset) | Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-Q4_K_XL, ctx 131K, MTP, T=0, 8-task subset) | Qwen4-35B-A3B (home Strix, llama.cpp Vulkan UD-Q4_K_XL, ctx 65K, T=0, 8-task subset, split tools) | Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, low effort, N=1; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=8; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=4 co-run with Nano on the iGPU; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort, N=4 co-run with Glimmer; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort (medium requested, rendered as high), N=4 shared queue; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled) | NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E: R9700 trunk/KV + 2 whole and 120/512 split expert layers, rest on the iGPU; vision on; hybrid KV; high effort, N=8; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-01; numerically equivalent, never pooled) | NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, low effort, N=4; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled) | Muse-Glimmer-1.5-30B (Mac M5 Max, Splash 1.9.3 INT4 + DFlash-2, medium effort; 8-task subset; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled) | DeepSeek-V4.1-Flash-1214 (home Strix, StrixFold TP2, 1M pool x 4 streams; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows) | DeepSeek-V4.1-Flash-1214 (home Strix, TWO boxes, StrixFold TP2 over ONE USB4 cable, nixlab EXL3 2.91bpw @31507125 local lock, CONTEXT 256K / 4 streams, DSpark drafts, full 26) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Design × medium | 4/6 | 2/2 | 2/2 | 3/6 | 0/2 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/1 | 1/1 | 1/1 | 1/2 | 1/2 | 0/2 | 1/2 | — | — | — | 2/2 | 1/1 | — | 2/2 | — | — | — | 2/2 | 1/2 | 0/2 | 1/2 | 0/2 | 1/2 | 0/2 | — | — | — | — | — | — | 1/2 | 1/2 | 0/2 | 2/2 | 2/2 | 1/2 | 1/2 | — | 2/2 | 1/2 |
| Experiment × large | 3/3 | 1/1 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | — | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 1/1 | 1/1 | — | 1/1 | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 1/1 | 1/1 |
| Experiment × medium | 3/3 | 1/1 | — | 3/3 | — | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | — | — | 1/1 | — | 1/1 | — | — | — | — | 1/1 | 1/1 | — | 1/1 | — | — | — | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 | 1/1 | 1/1 | — | — | — | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 1/1 | 1/1 |
| Experiment × small | 3/3 | 1/1 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 1/1 | 1/1 | 1/1 | 1/1 | 2/2 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Implement × medium | 18/18 | 6/6 | 3/3 | 18/18 | 3/3 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 4/4 | 2/3 | 0/1 | 4/4 | 3/3 | 6/6 | 3/3 | — | — | 1/1 | 6/6 | 6/6 | 1/1 | 6/6 | — | — | — | 4/5 | 6/6 | 6/6 | 5/5 | 6/6 | 6/6 | 5/6 | — | — | — | — | — | — | 6/6 | 6/6 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/1 | 6/6 | 6/6 |
| Implement × small | 9/9 | 3/3 | 3/3 | 9/9 | 3/3 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 3/3 | 2/3 | 5/6 | 3/3 | 3/3 | 3/3 | 3/3 | 2/2 | 1/2 | 1/1 | 3/3 | 3/3 | 1/1 | 3/3 | 0/1 | 0/2 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/2 | 1/1 | — | 1/1 | 1/1 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 3/3 | 3/3 |
| Operate × large | 3/3 | 1/1 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 0/1 | — | 1/1 | 0/1 | 1/1 | 0/1 | 0/1 | — | — | — | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Operate × small | 3/3 | 1/1 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 1/1 | 1/1 | — | 1/1 | 0/1 | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 1/1 | 1/1 |
| Orchestrate × large | 1/3 | 1/1 | 0/1 | 3/3 | 1/1 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 | — | 1/1 | 0/1 | 0/1 | 1/1 | — | — | — | 1/1 | 1/1 | — | 0/1 | — | — | — | 0/1 | 0/1 | 1/1 | 1/1 | 1/1 | — | 0/1 | — | — | — | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 | — | 1/1 | 1/1 |
| Orchestrate × medium | 3/3 | 1/1 | — | 1/3 | — | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | — | — | — | — | — | 1/1 | — | — | — | — | 1/1 | 1/1 | — | 1/1 | — | — | — | 0/1 | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | — | — | — | 1/1 | 0/1 | 0/1 | 1/1 | 1/1 | 1/1 | 0/1 | — | 0/1 | 1/1 |
| Research × medium | 3/3 | 1/1 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 1/1 | — | — | — | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Research × small | 4/6 | 1/2 | — | 3/6 | — | 6/6 | 5/6 | 6/6 | 6/6 | 6/6 | 1/1 | — | — | 1/1 | — | 1/2 | — | — | — | 1/1 | 2/2 | 2/2 | 1/1 | 1/2 | 1/2 | — | 0/1 | 2/2 | 2/2 | 1/2 | 2/2 | 2/2 | 1/2 | 1/2 | — | 1/1 | — | 1/1 | 1/1 | 1/1 | 1/2 | 1/2 | 1/2 | 2/2 | 2/2 | 2/2 | 2/2 | 1/1 | 2/2 | 1/1 |
| Review and repair × medium | 9/9 | 3/3 | 2/2 | 7/9 | 1/2 | 9/9 | 9/9 | 9/9 | 9/9 | 7/9 | 2/3 | 1/1 | 1/2 | 3/3 | 1/2 | 2/3 | 1/1 | — | 1/1 | 1/1 | 3/3 | 2/2 | 1/1 | 3/3 | — | — | — | 3/3 | 2/3 | 3/3 | 3/3 | 2/3 | 1/2 | 1/3 | — | 1/1 | — | — | — | 1/1 | 2/3 | 2/3 | 2/3 | 3/3 | 2/3 | 3/3 | 2/3 | 1/1 | 3/3 | 3/3 |
| Understand and plan × small | 6/6 | 2/2 | 1/1 | 6/6 | 1/1 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/2 | 0/1 | 1/2 | 1/2 | 0/1 | 1/2 | 0/1 | 1/1 | — | — | 2/2 | 2/2 | 1/1 | 2/2 | — | — | 0/1 | 1/2 | 0/2 | 0/2 | 1/2 | 0/2 | 1/2 | 0/2 | 0/1 | 0/1 | — | — | — | 0/1 | 2/2 | 2/2 | 2/2 | 1/2 | 1/2 | 1/2 | 1/2 | 1/1 | 2/2 | 2/2 |

## Routing picks (cloud, pooled across conditions)

| Work type | Established | Provisional | Most reliable |
|---|---|---|---|
| Design × medium | insufficient evidence | GPT 6.2 Astra | Gemini 4 Neon |
| Experiment × large | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Experiment × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × small | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Implement × medium | Claude Sonnet 5.5 | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Implement × small | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Operate × large | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Operate × small | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Orchestrate × large | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Orchestrate × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Research × medium | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Research × small | insufficient evidence | Claude Opus 5.5 | Claude Opus 5.5 |
| Review and repair × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Review and repair × medium | Claude Sonnet 5.5 | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Understand and plan × small | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |

Established: n≥5, 95% lower bound ≥80%, fastest. Provisional (weaker): n≥6 across ≥2 tasks, point success ≥90%, lower bound ≥50%, fastest. Every run is a fresh session; selection roles in admission are disclosed per scorecard.

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).

## Image tasks (vision input)

A separate track: these packages give the agent screenshots or rendered frames that the text rows never had a path to see, so they are not in the text suite above. Every repeat is a fresh session; cells are passes / scored repeats.

| Model | Deployment | airball-connect-previs-v2 | airball-shared-switch-v4 | voxel-ring-occlusion-v3 | Total (95% Wilson) | Failure labels |
|---|---|---:|---:|---:|---:|---|
| [Claude Sonnet 5.5 (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)](claude-sonnet-5.5-image-view-v31.md) | cloud | 2/2 | 2/2 | 2/2 | 6/6 (61%–100%) | none |
| [Claude Opus 5.5 (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)](claude-opus-5.5-image-view-v31.md) | cloud | 2/2 | 2/2 | 0/2 | 4/6 (30%–90%) | `model-failure-unclassified` ×2 |
| [GPT 6.2 Sol (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)](gpt-6.2-sol-image-view-v31.md) | cloud | 0/2 | 1/2 | 0/2 | 1/6 (3%–56%) | `budget-noncompletion` ×1, `did-not-view-images` ×5 |
| [Gemini 4 Neon (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)](gemini-4-neon-image-view-v31.md) | cloud | 2/2 | 2/2 | 2/2 | 6/6 (61%–100%) | none |
| [NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E, vision on, high effort; IMAGE tasks only; HARNESS: Copilot CLI BYOK v31, harness host Mac; 2 repeats, never pooled)](crucible-nano-splitE-vis-img-cli-byok-v31-mac.md) | self-hosted infrastructure | 2/2 | 2/2 | 2/2 | 6/6 (61%–100%) | none |

## Concurrency

How the same server behaves when several agents share it. Frozen 8-task subset; N streams each run one agent session at a time from a shared queue on one server, at concurrency levels 1, 2, 4 and 8; outcomes graded independently on the Mac after release. Per-agent context ceiling = shared pool / N (each live request reserves prompt + max_tokens). Memory headroom = minimum MemAvailable over the level (1 Hz ssh sampler). Prefill/decode tok/s and TTFT are per-request medians from server timings where reported (n/a otherwise, never zero). Aggregate output tok/s = total completion tokens / level wall time. Energy = GPU package power over the level wall. Source: [MBR5-concurrency-sweep.json](../curriculum/MBR5-concurrency-sweep.json).

**Qwen3.8-Flash-Next, Halogen 0.21.0, user's DEFAULT config on ai-01 (262,144 per request, one 1,048,576-position pool over 4 slots, no YaRN; drafting on; greedy default; lookup-table page cache ~19 GiB)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 8/8 | — | 262,144 | 2390s | 76.6 | 90.1 | 0.92 | 4% / 92% / 1% / 3% | 1121 | n/a | 78.4 GiB |
| 2 | 8/8 | — | 262,144 | 1442s | 90.7 | 56.0 | 1.67 | 3% / 84% / 1% / 13% | 873 | n/a | 78.4 GiB |
| 4 | 8/8 | — | 262,144 | 1756s | 94.8 | 35.9 | 2.28 | 2% / 57% / 1% / 41% | 883 | n/a | 78.3 GiB |

**Inkling-2-mini, Halogen 0.20.7-inkling PREVIEW (1,048,576-position pool shared by 8 slots; drafting OFF whenever >1 request generates; sampled T=1.0 default)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 7/8 | — | 1,048,576 | 2912s | 50.4 | n/a | n/a | in request 97% (split n/a) / tool-idle 3% | n/a | n/a | 63.1 GiB |
| 2 | 7/7 | vhs-room-registry-sync-v2: per-request deadline (600 s) under contention | 524,288 | 3156s | 42.8 | n/a | n/a | in request 74% (split n/a) / tool-idle 26% | n/a | 96.2% | 63.4 GiB |
| 4 | 8/8 | — | 262,144 | 3472s | 52.3 | n/a | n/a | in request 72% (split n/a) / tool-idle 28% | n/a | 96.8% | 63.6 GiB |
| 8 | 5/5 | kirkland-compose-adoption: task fault (untyped-adoption-result-project; MBR3-kirkland-halogen-ink-sweep-n8-task-adjudication.json); cs-mismatch-stage-authority-v2: per-request deadline (600 s) under contention; vhs-room-registry-sync-v2: per-request deadline (600 s) under contention | 131,072 | 2119s | 52.5 | n/a | n/a | in request 48% (split n/a) / tool-idle 52% | n/a | 95.8% | 64.1 GiB |

**Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K with the SSD prompt cache ON (HALOGEN_CACHE_DIR on nvme0n1, 200 GiB budget; otherwise identical to the default-config rows)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 8/8 | — | 262,144 | 2495s | 77.3 | 91.1 | 0.92 | 4% / 92% / 1% / 3% | 995 | n/a | 78.0 GiB |
| 4 | 8/8 | — | 262,144 | 1700s | 100.5 | 34.8 | 2.49 | 1% / 62% / 1% / 36% | 843 | 97.4% | 77.9 GiB |

**Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL GGUF + MTP, 4-slot variant on ai-01 (--max-concurrency 4; 4 x 131,072 KV, 131,072 per request; T=0 sent explicitly; MTP draft depth k=7 with 1 live request, k=3 in the batched path; runtime comparison vs Halogen)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 7/7 | vhs-room-registry-sync-v2: broker denied an agent-requested action outside the task bounds (runtime stop; MB-010r precedent) | 131,072 | 3284s | 43.1 | 52.1 | n/a | in request 98% (split n/a) / tool-idle 2% | 837 | 91.6% | 14.7 GiB |
| 2 | 8/8 | — | 131,072 | 2774s | 46.4 | 29.5 | n/a | in request 94% (split n/a) / tool-idle 6% | 760 | 90.5% | 15.6 GiB |
| 4 | 8/8 | — | 131,072 | 3101s | 50.4 | 15.6 | n/a | in request 69% (split n/a) / tool-idle 31% | 756 | 91.7% | 13.8 GiB |

**Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots over one 1,048,576-position pool, 262,144 per request; drafter-v2 drafting up to 64 requests; Qwen sampling T 0.6 + server think presence penalty 1.5)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 6/7 | kirkland-compose-adoption: task fault (untyped-adoption-result-project; MBR3-kirkland-qwen4-halogen-0232-sweep-n1-task-adjudication.json) | 262,144 | 1040s | 131.3 | 176.7 | 0.89 | 4% / 89% / 1% / 6% | 1877 | 95.6% | 81.7 GiB |
| 2 | 7/8 | — | 262,144 | 876s | 164.1 | 107.9 | 1.57 | 2% / 78% / 1% / 19% | 2058 | 96.9% | 81.6 GiB |
| 4 | 7/8 | — | 262,144 | 717s | 182.1 | 64.9 | 2.39 | 2% / 60% / 1% / 38% | 1339 | 96.1% | 81.6 GiB |
| 8 | 6/7 | kirkland-compose-adoption: task fault (untyped-adoption-result-project; MBR3-kirkland-qwen4-halogen-0232-sweep-n8-task-adjudication.json) | 131,072 | 888s | 192.3 | 49.7 | 3.44 | 1% / 43% / 1% / 56% | 1497 | 97.2% | 81.5 GiB |
| 16 | 7/8 | — | 65,536 | 722s | 209.3 | 48.9 | 3.57 | 0% / 22% / 0% / 77% | 912 | 97.2% | 81.6 GiB |

**Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K on ai-02 (SSD prompt cache on; baseline before the 0.23.2 upgrade)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 8/8 | — | 262,144 | 2260s | 77.5 | 88.3 | 0.93 | 4% / 93% / 0% / 3% | 1072 | n/a | 77.5 GiB |
| 2 | 8/8 | — | 262,144 | 1610s | 91.0 | 53.5 | 1.58 | 3% / 79% / 1% / 17% | 1069 | 95.7% | 77.4 GiB |
| 4 | 7/7 | vhs-room-registry-sync-v2: broker denied an agent-requested action outside the task bounds (runtime stop; MB-010r precedent) | 262,144 | 1427s | 102.5 | 33.5 | 2.64 | 2% / 66% / 1% / 32% | 875 | 96.2% | 77.2 GiB |

**Qwen3.8-Flash-Next, Halogen 0.23.2 default config 4 x 256K on ai-02 (same env, only the image changed; SSD prompt cache engine-keyed, so cold at start)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 8/8 | — | 262,144 | 1826s | 81.9 | 94.7 | 0.91 | 5% / 91% / 1% / 4% | 1028 | n/a | 77.5 GiB |
| 2 | 8/8 | — | 262,144 | 2002s | 93.2 | 56.7 | 1.66 | 2% / 83% / 1% / 14% | 932 | 97.5% | 77.5 GiB |
| 4 | 7/7 | vhs-room-registry-sync-v2: broker:worker_failed | 262,144 | 1591s | 103.1 | 34.7 | 2.59 | 2% / 65% / 0% / 33% | 957 | 95.3% | 77.6 GiB |

**Qwen3.8-Flash-Next, Halogen 0.21.0, 1M configuration (YaRN x4; 1,048,576-position pool shared by 8 slots; drafting on up to 8 requests; greedy default)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 7/7 | cs-mismatch-stage-authority-v2: agent action budget | 1,048,576 | 3703s | 81.5 | 86.7 | 0.93 | 4% / 93% / 1% / 3% | 747 | n/a | 80.3 GiB |
| 2 | 8/8 | — | 524,288 | 2389s | 88.8 | 56.5 | 1.47 | 2% / 73% / 1% / 24% | 1005 | n/a | 80.3 GiB |
| 4 | 7/8 | — | 262,144 | 1780s | 102.1 | 33.6 | 2.51 | 1% / 63% / 0% / 36% | 1036 | n/a | 79.6 GiB |
| 8 | 7/7 | vhs-room-registry-sync-v2: per-request deadline (600 s) under contention | 131,072 | 1087s | 100.6 | 15.7 | 5.01 | 1% / 63% / 1% / 36% | 992 | n/a | 79.9 GiB |

**DeepSeek-V4.1-Flash-1214, StrixFold TP2 over ai-01 + ai-02 (ONE USB4 cable; CONTEXT 262,144 shared by STREAMS=4; DSpark drafts; nixlab EXL3 2.91bpw @31507125, local lock)**

| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | Median prefill tok/s | Cached % | Min free memory |
|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 8/8 | — | 262,144 | 5039s | 45.9 | n/a | n/a | in request 98% (split n/a) / tool-idle 2% | n/a | 92.7% | 13.8 GiB |
| 2 | 8/8 | — | 131,072 | 4105s | 54.0 | n/a | n/a | in request 86% (split n/a) / tool-idle 14% | n/a | 93.3% | 12.9 GiB |
| 4 | 8/8 | — | 65,536 | 3923s | 58.4 | n/a | n/a | in request 67% (split n/a) / tool-idle 33% | n/a | 94.9% | 12.0 GiB |

¹ Aggregate = total completion tokens of all agents ÷ level wall time (includes prefill, tool runs and idle streams). ² Per-agent decode = median per-request decode rate while that request is decoding. ³ Mean decoding streams = Σ request decode-seconds ÷ level wall: how many requests were decoding at once on average; aggregate ≈ decoding streams × per-agent decode, which is why 4 × per-agent decode ≠ aggregate. ⁴ Share of N × wall: prefill and decode from server timings, other = rest of the request, tool-idle = between requests (tool runs, plus streams idle once the 8-task queue drains, which grows with N). n/a where the runtime reports no per-request timings.

**Decode-only microbench** (synthetic, hardware ceiling): N identical streamed requests started together (~2K-token seeded prompt, max_tokens 1,024, thinking off), per N in 1, 2, 4, 8 (1-4 on the 4-slot default config); aggregate decode tok/s = all completion tokens / (last finish - first first-token); per-request decode = completion / (finish - its first token). Synthetic hardware ceiling, not agent workload. Source: [MBR5-decode-microbench.json](../curriculum/MBR5-decode-microbench.json).

| Server | N | Aggregate decode tok/s | Per-request decode tok/s | Median TTFT |
|---|---:|---:|---:|---:|
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (T=0; drafting on) | 1 | 63.2 | 63.2 | 1.18s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (T=0; drafting on) | 2 | 92.4 | 46.4 | 0.12s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (T=0; drafting on) | 3 | 106.5 | 35.7 | 0.12s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (T=0; drafting on) | 4 | 121.7 | 30.9 | 0.17s |
| Inkling-2-mini, Halogen 0.20.7 preview (T=1.0, server default; drafting off at N>=2) | 1 | 48.6 | 48.6 | 1.29s |
| Inkling-2-mini, Halogen 0.20.7 preview (T=1.0, server default; drafting off at N>=2) | 2 | 59.6 | 29.9 | 0.18s |
| Inkling-2-mini, Halogen 0.20.7 preview (T=1.0, server default; drafting off at N>=2) | 4 | 80.6 | 20.4 | 0.19s |
| Inkling-2-mini, Halogen 0.20.7 preview (T=1.0, server default; drafting off at N>=2) | 8 | 114.1 | 14.3 | 0.27s |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant (T=0; MTP k=7 at 1 live request, k=3 batched) | 1 | 35.8 | 35.8 | 2.10s |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant (T=0; MTP k=7 at 1 live request, k=3 batched) | 2 | 46.6 | 23.3 | 2.16s |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant (T=0; MTP k=7 at 1 live request, k=3 batched) | 3 | 55.9 | 18.6 | 0.55s |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant (T=0; MTP k=7 at 1 live request, k=3 batched) | 4 | 67.9 | 17.0 | 0.61s |
| Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots; T 0.6 sampled; drafter-v2) | 1 | 79.2 | 79.2 | 0.72s |
| Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots; T 0.6 sampled; drafter-v2) | 2 | 135.1 | 68.1 | 0.07s |
| Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots; T 0.6 sampled; drafter-v2) | 4 | 181.8 | 46.0 | 0.10s |
| Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots; T 0.6 sampled; drafter-v2) | 8 | 244.7 | 31.1 | 0.19s |
| Qwen4-35B-A3B, Halogen 0.23.2 on ai-01 (16 slots; T 0.6 sampled; drafter-v2) | 16 | 306.9 | 19.4 | 0.49s |
| DeepSeek V4 Flash, ds4-server Q2 + DSpark support, one box (thinking disabled so T=0 is honoured; 1 session, so N=1 only; 2 repeats) | 1 | 14.3 | 14.3 | 10.67s |
| DeepSeek V4 Flash, ds4-server Q2 + DSpark support, one box (thinking disabled so T=0 is honoured; 1 session, so N=1 only; 2 repeats) | 1 | 14.3 | 14.3 | 8.03s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0) | 1 | 64.3 | 64.3 | 1.27s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0) | 2 | 93.5 | 46.9 | 0.12s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0) | 3 | 107.4 | 36.0 | 0.12s |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0) | 4 | 124.4 | 31.5 | 1.87s |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same env) | 1 | 64.0 | 64.0 | 1.19s |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same env) | 2 | 93.6 | 47.0 | 0.11s |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same env) | 3 | 107.8 | 36.1 | 0.11s |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same env) | 4 | 123.1 | 31.2 | 0.17s |
| Qwen4-35B-A3B FP8, vLLM main @98c7ff9 on ai-02 (gfx1151, fp8 KV, max-num-seqs 4, no MTP; thinking disabled via chat_template_kwargs) | 1 | 11.4 | 11.4 | 10.36s |
| Qwen4-35B-A3B FP8, vLLM main @98c7ff9 on ai-02 (gfx1151, fp8 KV, max-num-seqs 4, no MTP; thinking disabled via chat_template_kwargs) | 2 | 14.3 | 7.2 | 4.73s |
| Qwen4-35B-A3B FP8, vLLM main @98c7ff9 on ai-02 (gfx1151, fp8 KV, max-num-seqs 4, no MTP; thinking disabled via chat_template_kwargs) | 4 | 18.2 | 4.6 | 1.36s |
| DeepSeek V4 Flash, ds4 pipeline Q4 over two boxes (USB4; thinking disabled so T=0 is honoured; 1 session, N=1 only; 2 repeats) | 1 | 11.9 | 11.9 | 32.99s |
| DeepSeek V4 Flash, ds4 pipeline Q4 over two boxes (USB4; thinking disabled so T=0 is honoured; 1 session, N=1 only; 2 repeats) | 1 | 12.0 | 12.0 | 32.68s |

## Prefill and decode at fixed depths

Same deterministic seeded retrieval prompts (seed mb-pfdec-1; 8 vault codes in filler, exact JSON match) at 8K/32K/64K target tokens, concurrency 1, cold, streamed, temperature 0, thinking on (medium), max_tokens 8,192, on an idle server. Prefill tok/s = server prompt tokens / TTFT; decode tok/s = completion tokens (incl. reasoning) / (wall - TTFT). Synthetic speed reference for the runtime comparison, not the task matrix. Energy unknown (not measured). Source: [MBR5-prefill-decode-probe.json](../curriculum/MBR5-prefill-decode-probe.json).

| Server | Prompt tokens (server) | Retrieval | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---|---:|---:|---:|
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (ai-01; v2 checkpoint + MTP drafter r2-ht4 + n-gram table; T=0) | 7,507 | 8/8 | 3.9s | 1905 | 108 |
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (ai-01; v2 checkpoint + MTP drafter r2-ht4 + n-gram table; T=0) | 29,997 | 8/8 | 14.9s | 2009 | 110 |
| Qwen3.8-Flash-Next, Halogen 0.21.0 default config 4 x 256K (ai-01; v2 checkpoint + MTP drafter r2-ht4 + n-gram table; T=0) | 59,821 | 8/8 | 30.7s | 1946 | 108 |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant at N=1 (ai-01; MTP k=7 with 1 live request, as at c=1; T=0) | 7,507 | 8/8 | 6.7s | 1125 | 55 |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant at N=1 (ai-01; MTP k=7 with 1 live request, as at c=1; T=0) | 29,997 | 8/8 | 24.2s | 1237 | 54 |
| Qwen3.8-Flash-Next, Lucebox UD-Q4_K_XL + MTP, 4-slot variant at N=1 (ai-01; MTP k=7 with 1 live request, as at c=1; T=0) | 59,821 | 8/8 | 50.8s | 1178 | 56 |
| DeepSeek V4 Flash, ds4-server Q2 (IQ2XXS-w2Q2K) + DSpark support model, ONE box (ai-02; speed-only baseline for the two-box split; ctx 131,072, 1 session; DSpark loaded but no measurable speedup; thinking on, where ds4 ignores client sampling so T=0 is not honoured; DeepSeek tokenizer, so prompt tokens differ) | 7,122 | 8/8 | 24.5s | 291 | 14 |
| DeepSeek V4 Flash, ds4-server Q2 (IQ2XXS-w2Q2K) + DSpark support model, ONE box (ai-02; speed-only baseline for the two-box split; ctx 131,072, 1 session; DSpark loaded but no measurable speedup; thinking on, where ds4 ignores client sampling so T=0 is not honoured; DeepSeek tokenizer, so prompt tokens differ) | 28,533 | 8/8 | 79.8s | 357 | 13 |
| DeepSeek V4 Flash, ds4-server Q2 (IQ2XXS-w2Q2K) + DSpark support model, ONE box (ai-02; speed-only baseline for the two-box split; ctx 131,072, 1 session; DSpark loaded but no measurable speedup; thinking on, where ds4 ignores client sampling so T=0 is not honoured; DeepSeek tokenizer, so prompt tokens differ) | 57,205 | 8/8 | 165.7s | 345 | 13 |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0; seed mb-v023-v021, depths 32K/128K/256K) | 29,917 | 8/8 | 15.6s | 1919 | 118 |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0; seed mb-v023-v021, depths 32K/128K/256K) | 119,556 | 8/8 | 66.2s | 1806 | 115 |
| Qwen3.8-Flash-Next, Halogen 0.21.0 4 x 256K on ai-02 (T=0; seed mb-v023-v021, depths 32K/128K/256K) | 239,350 | 8/8 | 143.9s | 1664 | 108 |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same prompts as 0.21.0; disk prompt cache engine-keyed, cold; 3 greedy identity prompts byte-identical to 0.21.0, identity.json sha256 6c07bd46… on both) | 29,917 | 8/8 | 15.2s | 1974 | 122 |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same prompts as 0.21.0; disk prompt cache engine-keyed, cold; 3 greedy identity prompts byte-identical to 0.21.0, identity.json sha256 6c07bd46… on both) | 119,556 | 8/8 | 65.2s | 1833 | 113 |
| Qwen3.8-Flash-Next, Halogen 0.23.2 4 x 256K on ai-02 (T=0; same prompts as 0.21.0; disk prompt cache engine-keyed, cold; 3 greedy identity prompts byte-identical to 0.21.0, identity.json sha256 6c07bd46… on both) | 239,350 | 8/8 | 143.0s | 1674 | 109 |
| Qwen4-35B-A3B FP8, vLLM main @98c7ff9 (gfx1151 build, AITER off, fp8 KV, prefix caching, ctx 262,144, max-num-seqs 4, no MTP) on ai-02; reasoning_effort omitted (template rejects medium); first probe run got HTTP 400 at every depth for that reason (preserved), this is the disclosed rerun | 7,519 | 8/8 | 32.6s | 231 | 21 |
| Qwen4-35B-A3B FP8, vLLM main @98c7ff9 (gfx1151 build, AITER off, fp8 KV, prefix caching, ctx 262,144, max-num-seqs 4, no MTP) on ai-02; reasoning_effort omitted (template rejects medium); first probe run got HTTP 400 at every depth for that reason (preserved), this is the disclosed rerun | 30,009 | 8/8 | 100.4s | 299 | 23 |
| Qwen4-35B-A3B FP8, vLLM main @98c7ff9 (gfx1151 build, AITER off, fp8 KV, prefix caching, ctx 262,144, max-num-seqs 4, no MTP) on ai-02; reasoning_effort omitted (template rejects medium); first probe run got HTTP 400 at every depth for that reason (preserved), this is the disclosed rerun | 59,833 | 8/8 | 187.0s | 320 | 22 |
| DeepSeek V4 Flash, ds4 pipeline Q4 over TWO boxes (coordinator ai-02 layers 0:21 + worker ai-01 layers 22:output over USB4; ctx 131,072, 1 session, no DSpark; thinking on, T not honoured) | 7,122 | 8/8 | 82.9s | 86 | 12 |
| DeepSeek V4 Flash, ds4 pipeline Q4 over TWO boxes (coordinator ai-02 layers 0:21 + worker ai-01 layers 22:output over USB4; ctx 131,072, 1 session, no DSpark; thinking on, T not honoured) | 28,533 | 8/8 | 249.8s | 114 | 11 |
| DeepSeek V4 Flash, ds4 pipeline Q4 over TWO boxes (coordinator ai-02 layers 0:21 + worker ai-01 layers 22:output over USB4; ctx 131,072, 1 session, no DSpark; thinking on, T not honoured) | 57,205 | 8/8 | 479.3s | 119 | 10 |

## Prompt cache

Server: Halogen flash-server 0.21.0 on ai-01, Flash-Next default config 4 x 256K (CTX 262144, KV pool 1048576, 4 slots, MAX_TOK 32768), SSD prompt cache ON: HALOGEN_CACHE_DIR=/cache -> /srv/cache/halogen-prompt-cache on nvme0n1 (1.8 TB SN7100, ext4), HALOGEN_CACHE_DISK_GIB=200, writes behind the request; in-RAM prompt cache unchanged (28 entries). Enabled 20:52:50Z after a clean restart; nothing else changed. (1) Same deterministic retrieval prompts (seed mb-cache-1; no shared prefix across depths) at 32K/128K/~240K, T=0, thinking medium, max_tokens 8,192, concurrency 1, run in four phases: cold, warm repeat, after a plain restart, after a cold restart; /cache counters snapshotted around every request; writes allowed to settle before each restart. (2) The frozen 8-task sweep at N=1 and N=4 with the cache on, same client epoch (v24) and settings as the cache-off default rows. (3) Cache-dir size (du) and nvme0n1 sectors written sampled every 5 s over ssh (read-only); device writes include anything else on the root disk. Energy for the probe phases unknown (not measured). Source: [MBR5-prompt-cache.json](../curriculum/MBR5-prompt-cache.json).

**Cold, warm and restored prompts** (TTFT; prefill tok/s = prompt tokens / TTFT)

| Phase | Prompt tokens | Retrieval | TTFT | Prefill tok/s | Decode tok/s | Served from |
|---|---:|---|---:|---:|---:|---|
| 1-cold | 29,954 | 8/8 | 14.69s | 2,039 | 112 | full prefill |
| 1-cold | 119,880 | 8/8 | 65.26s | 1,837 | 105 | full prefill |
| 1-cold | 239,467 | 8/8 | 142.13s | 1,685 | 107 | full prefill |
| 2-warm | 29,954 | 8/8 | 0.15s | 200,448 | 113 | RAM prompt cache |
| 2-warm | 119,880 | 8/8 | 0.52s | 231,693 | 106 | RAM prompt cache |
| 2-warm | 239,467 | 8/8 | 1.01s | 237,225 | 109 | RAM prompt cache |
| 3-restore-plain | 29,954 | 8/8 | 0.56s | 53,360 | 112 | disk restore (0.9 GB) |
| 3-restore-plain | 119,880 | 8/8 | 1.24s | 96,797 | 106 | disk restore (3.4 GB) |
| 3-restore-plain | 239,467 | 8/8 | 2.45s | 97,901 | 108 | disk restore (6.6 GB) |
| 4-restore-cold | 29,954 | 8/8 | 0.56s | 53,234 | 112 | disk restore (0.9 GB) |
| 4-restore-cold | 119,880 | 8/8 | 1.24s | 96,445 | 107 | disk restore (3.4 GB) |
| 4-restore-cold | 239,467 | 8/8 | 2.45s | 97,894 | 108 | disk restore (6.6 GB) |

Phases: 1-cold = cold: first request after a clean restart (sync + drop_caches + compact), empty disk cache; 2-warm = warm: identical repeat, same server process (served from the in-RAM prompt cache); 3-restore-plain = restore after a plain restart (no drop_caches; cache files may sit in page cache); 4-restore-cold = restore after a cold restart (sync + drop_caches + compact; cache files and the 47.7 GiB lookup table evicted from page cache).

**Throughput with the cache on vs the cache-off default rows** (frozen 8-task subset)

| N | Pass on / off | Level wall on / off | Aggregate out tok/s on / off (Δ) | Per-agent decode on / off (Δ) | Median prefill on / off (Δ) | Cache growth | Device writes (mean / peak 5 s) |
|---:|---|---|---|---|---|---:|---|
| 1 | 8/8 / 8/8 | 2495s / 2390s (+4.4%) | 77.3 / 76.6 (+0.9%) | 91.1 / 90.1 (+1.1%) | 995 / 1121 (-11.2%) | 16.4 GB | 6.81 / 207.7 MB/s |
| 4 | 8/8 / 8/8 | 1700s / 1756s (-3.1%) | 100.5 / 94.8 (+6.0%) | 34.8 / 35.9 (-3.1%) | 843 / 883 (-4.5%) | 14.0 GB | 8.53 / 162.0 MB/s |

Cache disk usage at the end: 41.2 GB of the 200 GiB budget after 2.2 h (device writes 43.1 GB, mean 5.51 MB/s, peak 5 s 1326.1 MB/s; 0 failed samples).

**Flag (>10% throughput change):** N=1: medianPrefillTokPerSec -11.2%. UNCONFIRMED (coordinator: throughput within noise; SSD cache kept ON in the ai-01 standing config). Only the per-request median prefill rate at N=1 moved past 10%; aggregate output, per-agent decode and pass counts are within about 6% at both levels, and N=4 prefill is -4.5%. Single run per level, so run-to-run variance is unknown. Plausible cause, not proven: the cache's write-behind (peak ~208 MB/s at N=1) shares the NVMe with lookup-table reads during prefill (the 47.7 GiB table has ~19 GiB of page cache in this config). Both sweeps started after a clean restart with drop_caches.

## Mac Qwen4 quant fit gates

Quick precheck (user: the bench measures real memory). Clean Mac (preflight: no other model server, bench VM stopped), llama.cpp 0570c97 Metal, q8_0 KV, engram table on CPU/mmap, MTP n-max 3, one slot. One synthetic retrieval prompt of ~0.91 x context tokens forces the up-front KV plus the peak prefill buffer; 2 s sampler of llama-server phys_footprint, RSS, system wired, free %, pressure and swap. Gate footprint = max(peak RSS, wired above a 3.6 GB baseline + phys_footprint); pass = <=32 GB, no swap growth, pressure not critical (the user later relaxed the limit to ~34 GB for the two bench rows). Largest core first, 262K first; after the first 262K pass smaller builds are implied passes. Source: [MBR5-mac-qwen4-fit-gates.json](../curriculum/MBR5-mac-qwen4-fit-gates.json).

| Build | Resident core (shard 1) | Context | Gate footprint | phys_footprint peak | Min free | Swap Δ | Gate | Probe prefill / decode tok/s |
|---|---:|---:|---:|---:|---:|---:|---|---|
| unsloth UD-Q4_K_XL | 24.7 GB | 262,144 | 39.1 GB | 5.6 GB | 31% | +0.00 GB | over 32 GB | 1102 / 75 |
| unsloth UD-Q4_K_XL | 24.7 GB | 131,072 | 33.8 GB | 3.3 GB | 37% | +0.00 GB | over 32 GB | 1200 / 82 |
| unsloth UD-Q4_K_M | 23.7 GB | 262,144 | 37.0 GB | 5.7 GB | 33% | +0.00 GB | over 32 GB | 1119 / 73 |
| unsloth UD-Q4_K_M | 23.7 GB | 131,072 | 32.5 GB | 3.3 GB | 38% | +0.00 GB | over 32 GB | 1203 / 84 |
| unsloth UD-IQ4_XS | 20.5 GB | 262,144 | 34.1 GB | 5.7 GB | 37% | +0.00 GB | over 32 GB | 1105 / 73 |
| unsloth UD-IQ4_XS | 20.5 GB | 131,072 | 29.4 GB | 3.3 GB | 43% | +0.00 GB | pass | 1208 / 82 |
| unsloth UD-Q3_K_XL | 19.4 GB | 262,144 | 33.9 GB | 5.7 GB | 37% | +0.00 GB | over 32 GB | 1086 / 77 |
| unsloth UD-Q3_K_XL | 19.4 GB | 131,072 | 28.2 GB | 3.3 GB | 43% | +0.00 GB | pass | 1198 / 89 |
| unsloth UD-IQ3_XXS | 17.2 GB | 262,144 | 31.0 GB | 5.6 GB | 43% | +0.00 GB | pass | 1138 / 80 |
| SolsticeAI IQ3_M | 16.6 GB | 262,144 | startup only | | | | implied pass (smaller core than a 262K pass) | |
| SolsticeAI Q3_K_S | 16.3 GB | 262,144 | startup only | | | | implied pass (smaller core than a 262K pass) | |
| unsloth UD-Q2_K_XL | 16.2 GB | 262,144 | startup only | | | | implied pass (smaller core than a 262K pass) | |
| SolsticeAI IQ2_M | 12.8 GB | 262,144 | startup only | | | | implied pass (smaller core than a 262K pass) | |

Real multi-turn use exceeds the gate: the Q4_K_XL @131K and Q3_K_XL @262K full-26 rows peaked at ~44 GB combined (phys_footprint 14-17 GB), so add ~10 GB headroom to a gate figure. The Q4_K_M download (19:31:40-19:36:37Z) overlapped the Q3_K_XL gates; swap was unaffected. Earlier single-task kirkland-compose agent gates (mbr3-home-mac-q2kxl-131k-fit and -262k-fit with Inkling co-resident; mbr3-home-mac-iq3xxs-128k-fit clean) are preserved on disk but not published as rows: each kirkland fail came back 'unresolved' (one or both judges said task-caused, 0.62-0.85), which the matrix cannot score without an adjudication, and they are superseded partial gates (coordinator ruling).

## Two-box split

ds4 pipeline: coordinator ai-02 (layers 0:21, HTTP) + worker ai-01 (layers 22:output), 32-bit activations over USB4 thunderbolt0 (ai-01 10.44.0.1 <-> ai-02 10.44.0.2, MTU 65520, 40 Gb/s negotiated). Out-of-band, read-only: one streaming ssh per box, 1 Hz: thunderbolt0 rx/tx bytes, rx_errors, rx_dropped; amdgpu power1_average and temp1_input; MemAvailable; one ping to the peer over the link (measures the idle path, not stalls inside sync-heavy decode). Energy = sum of power x sample interval per box (GPU package only; host CPU/DRAM/NIC not included). Phase bounds from the run's own start/end records. Speed rows for the split and the one-box ds4 Q2 baseline are in the microbench and fixed-depth tables above; task outcomes are in the DeepSeek two-box row. Source: [MBR5-twobox-telemetry.json](../curriculum/MBR5-twobox-telemetry.json).

| Phase | Box | Wall | Mean / max GPU W | GPU energy | Link rx mean / peak | Link tx peak | RTT p50 / p95 / max | rx errors Δ | Min free memory |
|---|---|---:|---|---:|---|---:|---|---:|---:|
| decode-microbench | ai01 | 257s | 37 / 96 | 9 kJ | 1.6 / 136 MB/s | 7 MB/s | 0.182 / 0.645 / 0.92 ms | 0 | 34 GiB |
| decode-microbench | ai02 | 257s | 37 / 102 | 10 kJ | 4.1 / 7 MB/s | 135 MB/s | 0.247 / 0.787 / 1.38 ms | 0 | 34 GiB |
| decode-microbench | both | | | 19 kJ | | | | | |
| prefill-decode-probe | ai01 | 1288s | 56 / 100 | 72 kJ | 4.8 / 264 MB/s | 7 MB/s | 0.557 / 0.899 / 1.63 ms | 0 | 33 GiB |
| prefill-decode-probe | ai02 | 1288s | 62 / 104 | 80 kJ | 0.8 / 6 MB/s | 261 MB/s | 0.542 / 0.888 / 1.6 ms | 0 | 33 GiB |
| prefill-decode-probe | both | | | 152 kJ | | | | | |
| task-window | ai01 | 10785s | 54 / 102 | 583 kJ | 3.8 / 263 MB/s | 7 MB/s | 0.501 / 0.862 / 2.26 ms | 0 | 33 GiB |
| task-window | ai02 | 10784s | 59 / 108 | 632 kJ | 2.7 / 7 MB/s | 261 MB/s | 0.508 / 0.882 / 1.96 ms | 0 | 33 GiB |
| task-window | both | | | 1215 kJ | | | | | |

## Context depth

Synthetic long-context probe, separate from the task matrix (bench tasks peak near 140K input). Server: Halogen flash-server 0.21.0, Qwen3.8 Flash-Next v2 + MTP drafter r2-ht4 + n-gram table, 1M configuration (HALOGEN_ROPE_YARN=4, CTX=KV_POOL_POSITIONS=1048576, 8 slots, MAX_TOK 32768 requested / 16384 prefill arena, HOST_RESERVE_GIB=18), clean restart 2026-12-02T04:55:44Z with 0 compaction stalls; operator download SIGSTOPped. Deterministic seeded synthetic prompts, concurrency 1, cold (fresh prompt per request), streamed; retrieval = 8 vault codes spread through filler, exact JSON match; code-edit = one function buried mid-module, AST-equal check (never executed). Prompt tokens are server-reported; target labels were planning estimates (code tokenizes at ~2.73 chars/token, so the 1M code-edit at a 4.0 estimate exceeded the context: HTTP 400, rerun at 989,020 tokens). Prefill tok/s = prompt tokens / TTFT; decode tok/s = completion tokens / (wall - TTFT). Energy unknown. Source: [MBR5-context-depth-halogen-fn-1m.json](../curriculum/MBR5-context-depth-halogen-fn-1m.json).

| Probe | Prompt tokens (server) | Result | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---|---:|---:|---:|
| code-edit | 47,568 | exact edit | 25s | 1906 | 109 |
| code-edit | 191,285 | exact edit | 116s | 1650 | 107 |
| code-edit | 383,499 | exact edit | 255s | 1505 | 102 |
| code-edit | 767,283 | exact edit | 564s | 1362 | 93 |
| code-edit | 989,020 | exact edit | 755s | 1309 | 94 |
| retrieval | 29,967 | 8/8 | 15s | 1967 | 107 |
| retrieval | 119,907 | 8/8 | 67s | 1789 | 114 |
| retrieval | 239,712 | 8/8 | 146s | 1638 | 107 |
| retrieval | 478,941 | 8/8 | 323s | 1482 | 104 |
| retrieval | 913,222 | 8/8 | 680s | 1343 | 97 |

Not scored: code-edit target 1,000,000: HTTPError: HTTP Error 400: Bad Request (prompt over the 1,048,576 context; rerun at 989,020 tokens above).

## Qwen4 context capacity

Synthetic long-context probe, separate from the task matrix (bench tasks peak near 140K input). Server: Halogen flash-server 0.23.2 (sha256:fb9fdb7d4e5a…) on ai-01, Qwen4-35B-A3B ht4 + drafter-v2, HALOGEN_CTX=1,048,576 per request (native, no YaRN), 16 slots over one shared KV pool, MAX_TOK 32,768, HOST_RESERVE 18 GiB, think presence penalty 1.5, SSD prompt cache on (separate dir; fresh seeded prompts, so cold); relaunched 12:06Z by the operator for this test. Deterministic seeded synthetic prompts (seed mb-q4ctx-1), concurrency 1, cold, streamed, T=0, thinking medium, max_tokens 8,192; retrieval = 8 vault codes spread through filler (exact JSON match); code-edit = one function buried mid-module, AST-equal check (never executed). Prompt tokens are server-reported. Code tokenizes at ~2.73 chars/token, so the first ~1M code-edit (planned at 4.0 chars/token, ~1.39M tokens) exceeded the 1,048,576 context (HTTP 400) and was rerun at 2.73 chars/token. Energy unknown. Source: [MBR5-context-depth-qwen4-h0232-1m.json](../curriculum/MBR5-context-depth-qwen4-h0232-1m.json).

| Probe | Prompt tokens (server) | Result | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---|---:|---:|---:|
| code-edit | 47,631 | exact edit | 14s | 3301 | 174 |
| code-edit | 191,579 | exact edit | 71s | 2695 | 166 |
| code-edit | 383,569 | exact edit | 158s | 2426 | 153 |
| code-edit | 767,433 | exact edit | 351s | 2189 | 157 |
| code-edit | 958,706 | exact edit | 454s | 2110 | 159 |
| retrieval | 29,863 | 8/8 | 9s | 3268 | 201 |
| retrieval | 119,742 | 8/8 | 42s | 2872 | 200 |
| retrieval | 239,792 | 8/8 | 93s | 2584 | 189 |
| retrieval | 479,089 | 8/8 | 207s | 2313 | 178 |
| retrieval | 868,230 | 8/8 | 413s | 2103 | 164 |

Not scored: code-edit target 950,000: HTTPError: HTTP Error 400: Bad Request (prompt over the 1,048,576 context at the planning estimate; rerun at the measured 2.73 chars/token, scored above).

**KV pool capacity** (1,048,576 per request; ~24.7 GiB per 1M positions; largest pool that starts: 2,097,152 positions). Source: operator startup lines (Home server OS setup), 2026-12-12.

| Pool requested | Result |
|---:|---|
| 8,388,608 | refused at pre-flight: 112.0 GiB GTT free, needs ~202.9 GiB (198.5 GiB KV ~24 KiB/position + 7.0 GiB prompt cache); also 'HALOGEN_MAX_TOK is capped at 16384 here' |
| 4,194,304 | accepted at pre-flight (~104.2 GiB of 112), then 'LOWERING THE POOL TO 2097152 (~58.7 GiB)': host RAM 125 GiB less 17.1 weights and 18.0 reserved = 90.0 GiB for the device |
| 2,097,152 | running: 17.1 GiB weights locked + 49.4 GiB KV pool + 7.4 GiB working = 73.9 GiB; host memory left 48.3 GiB; /health max_tokens_cap 65,536 |

**4 concurrent sessions at ~256K** (started together, sharing the pool; prefill is serialised, so TTFT grows with queue position):

| Session | Prompt tokens | Retrieval | TTFT | Prefill tok/s | Decode tok/s |
|---:|---:|---|---:|---:|---:|
| 3 | 239,648 | 8/8 | 94s | 2563 | 12 |
| 0 | 239,599 | 8/8 | 189s | 1270 | 12 |
| 2 | 239,511 | 8/8 | 284s | 844 | 12 |
| 1 | 239,561 | 8/8 | 378s | 633 | 191 |

Decode tok/s is per session from first token to the end. Each earlier session decoded while the next session's prefill held the GPU, so its rate is low; only the last session decoded alone. Prefill tok/s is prompt tokens over TTFT, including the time spent queued.

## StrixFold DeepSeek-V4.1-Flash-1214 context depth (1M)

Synthetic long-context probe, separate from the task matrix (bench tasks peak near 140K input). Server: StrixFold TP2 (Shoestring-dev/StrixFold 12e6aaa + local lock commit 976e601; rootless Podman, ROCm 10.1.0) serving DeepSeek-V4.1-Flash-1214 (nixlab EXL3 2.91bpw @31507125, LOCAL lock, not StrixFold-verified; Engram deepseek-ai @1589ebaa) across ai-01 (rank 1) + ai-02 (rank 0) over ONE USB4 cable (MTU 1500), STREAMS=4, DRAFTS=1, THINKING=1, inputs R=1,048,576, CONTEXT 1,048,527. Deterministic seeded synthetic prompts, concurrency 1, cold, T=0, reasoning_effort medium, max_tokens 8,192; retrieval = 8 vault codes spread through filler (exact JSON match); code-edit = one function buried mid-module, AST-equal check (never executed); --code-chars-per-token 2.73. Prompt tokens are server-reported. Energy unknown. Source: [MBR5-context-depth-sf1214-1m.json](../curriculum/MBR5-context-depth-sf1214-1m.json).

| Probe | Prompt tokens (server) | Result | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---|---:|---:|---:|
| code-edit | 25,368 | exact edit | 20s | 1286 | 65 |
| code-edit | 102,178 | exact edit | 80s | 1276 | 68 |
| code-edit | 204,978 | exact edit | 166s | 1236 | 63 |
| code-edit | 410,419 | exact edit | 355s | 1157 | 61 |
| code-edit | 742,667 | exact edit | 696s | 1066 | 56 |
| retrieval | 28,729 | 8/8 | 22s | 1308 | 70 |
| retrieval | 113,964 | 8/8 | 88s | 1289 | 66 |
| retrieval | 228,261 | 8/8 | 183s | 1246 | 57 |
| retrieval | 456,212 | 8/8 | 389s | 1172 | 57 |
| retrieval | 827,363 | 8/8 | 776s | 1066 | 52 |

## StrixFold DeepSeek-V4.1-Flash-1214 context depth (256K)

Synthetic long-context probe, separate from the task matrix (bench tasks peak near 140K input). Server: StrixFold TP2 (Shoestring-dev/StrixFold 12e6aaa + local lock commit 976e601; rootless Podman, ROCm 10.1.0) serving DeepSeek-V4.1-Flash-1214 (nixlab EXL3 2.91bpw @31507125, LOCAL lock, not StrixFold-verified; Engram deepseek-ai @1589ebaa) across ai-01 (rank 1) + ai-02 (rank 0) over ONE USB4 cable (MTU 1500), STREAMS=4, DRAFTS=1, THINKING=1, inputs R=1,048,576, CONTEXT 262,144. Deterministic seeded synthetic prompts, concurrency 1, cold, T=0, reasoning_effort medium, max_tokens 8,192; retrieval = 8 vault codes spread through filler (exact JSON match); code-edit = one function buried mid-module, AST-equal check (never executed); --code-chars-per-token 2.73. Prompt tokens are server-reported. Energy unknown. Source: [MBR5-context-depth-sf1214-256k.json](../curriculum/MBR5-context-depth-sf1214-256k.json).

| Probe | Prompt tokens (server) | Result | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---|---:|---:|---:|
| code-edit | 25,337 | exact edit | 20s | 1282 | 70 |
| code-edit | 102,292 | exact edit | 81s | 1261 | 67 |
| code-edit | 187,446 | exact edit | 152s | 1234 | 63 |
| retrieval | 28,549 | 8/8 | 22s | 1297 | 68 |
| retrieval | 114,134 | 8/8 | 88s | 1303 | 69 |
| retrieval | 209,185 | 8/8 | 168s | 1246 | 63 |
