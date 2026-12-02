# Model overview

Generated from verified ledgers; do not hand-edit. Cloud and local are never pooled in one cell. Cost = native copilotUsage.total_nano_aiu × 10⁻⁹ AI credits × $0.01 per credit (GitHub's published rate, checked 2026-11-28). Local inference is $0 spend; energy unknown. Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-cs-speech-stack, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

## Best run per model

One row per base model: its best usable configuration. Selection: highest **full-set pass rate** over all 26 current tasks (unrun, unfit and budget-noncompleted tasks count as not passed, so a small denominator cannot win), then median task time, then cost. Superseded, control and deprioritized rows are not eligible. Every run is in **All runs** below.

| Model | Best configuration | Full-set pass | Matched score (95% Wilson) | Coverage | Median task time | In / out tok/s (median) | Cached % | Cost or energy per pass | Top failure pattern |
|---|---|---:|---|---|---:|---|---:|---|---|
| Claude Sonnet 5.5 | [Claude Sonnet 5.5](claude-sonnet-5.5.md) | 91% | 91%; raw 71/78 (83%–96%) | 26/26 | 28s | n/a / n/a | 90% | $0.146 | `model-failure-unclassified` ×3 |
| MAI Code 2 | [MAI Code 2](mai-code-2.md) | 88% | 88%; raw 69/78 (80%–94%) | 26/26 | 113s | n/a / n/a | 87% | $0.057 | `unsupported-defect-claim` ×3 |
| Claude Opus 5.5 | [Claude Opus 5.5](claude-opus-5.5.md) | 97% | 97%; raw 76/78 (91%–99%) | 26/26 | 64s | n/a / n/a | 92% | $0.396 | `wrong-domain-rule` ×2 |
| GPT 6.2 Sol | [GPT 6.2 Sol](gpt-6.2-sol.md) | 96% | 96%; raw 75/78 (89%–99%) | 26/26 | 82s | n/a / n/a | 96% | $0.207 | `unsupported-defect-claim` ×3 |
| GPT 6.2 Astra | [GPT 6.2 Astra](gpt-6.2-astra.md) | 100% | 100%; raw 78/78 (95%–100%) | 26/26 | 66s | n/a / n/a | 93% | $0.436 | none |
| Gemini 4 Neon | [Gemini 4 Neon](gemini-4-neon.md) | 100% | 100%; raw 78/78 (95%–100%) | 26/26 | 156s | n/a / n/a | 73% | $0.420 | none |
| GPT 5.6 Sol | [GPT 5.6 Sol](gpt-5.6-sol.md) | 95% | 95%; raw 74/78 (88%–98%) | 26/26 | 84s | n/a / n/a | 92% | $0.466 | `unsupported-defect-claim` ×3 |
| Inkling-2-mini | [Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools)](luce-home-strix.md) | 88% | 92%; raw 23/25 (75%–98%) | 25/26 | 432s | 418 / 57 | 98% | 87 kJ/pass | `budget-noncompletion` ×1 |
| GLM-5.3-Flash | [GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools)](glm-5.3-flash-home-strix.md) | 19% | 100%; raw 5/5 (57%–100%) | 5/26 | 2441s | n/a / n/a | 98% | 207 kJ/pass | none |
| Qwen3.8-Flash-Next | [Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools)](halogen-qwen3.8-flash-next-home-strix.md) | 92% | 100%; raw 24/24 (86%–100%) | 24/26 | 173s | 937 / 90 | n/a | 22 kJ/pass | none |

## How to choose

1. **Spend to get a task done:** read *Cost per verified pass*. It is the full-suite cost (every task once, failed attempts included) divided by the expected number of passes, so a cheap model that fails often is charged for its retries.
2. **Tied on correctness:** models whose 95% Wilson interval on scored attempts over the matched tasks overlaps the best model's (GPT 6.2 Astra, matched 100%). Differences inside this set are not statistically distinguishable at this sample size.
3. **Then trade time against cost inside the tie set.** ★ marks the Pareto frontier: no other tied model is both faster and cheaper per verified pass.

| Tied model | Matched score (95% Wilson, attempts) | Matched median verified | Cost per verified pass | Top failure pattern | Frontier |
|---|---:|---:|---:|---|---|
| GPT 6.2 Astra | 100% (95%–100%) | 66s | $0.436 | none |  |
| Gemini 4 Neon | 100% (95%–100%) | 156s | $0.420 | none |  |
| Claude Opus 5.5 | 97% (91%–99%) | 64s | $0.396 | `wrong-domain-rule` ×2 |  |
| GPT 6.2 Sol | 96% (89%–99%) | 82s | $0.207 | `unsupported-defect-claim` ×3 |  |
| GPT 5.6 Sol | 95% (88%–98%) | 84s | $0.466 | `unsupported-defect-claim` ×3 |  |
| Claude Sonnet 5.5 (split tools control, single repeat, not pooled) | 94% (74%–99%) | 39s | $0.157 (incomplete) | `wrong-domain-rule` ×1 |  |
| Claude Sonnet 5.5 | 91% (83%–96%) | 28s | $0.146 | `model-failure-unclassified` ×3 | ★ |

Not tied (clearly lower correctness): MAI Code 2, MAI Code 2 (split tools control, single repeat, not pooled). Figures marked incomplete lack measured cost on some tasks, so the frontier for them is provisional.

4. **Per-work-type overrides** (cloud; ≥4 attempts, ≥25 points below the best, and the 95% upper bound below the best rate):

- **Claude Sonnet 5.5 on Design:** 4/6 vs best 100%; mostly `stale-derived-document`. Prefer another model for this work type.
- **MAI Code 2 on Design:** 3/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Orchestrate:** 4/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **GPT 6.2 Sol on Orchestrate:** 3/6 vs best 100%; mostly `unsupported-defect-claim`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Research:** 6/9 vs best 100%; mostly `model-failure-unclassified`. Prefer another model for this work type.
- **MAI Code 2 on Research:** 6/9 vs best 100%; mostly `model-failure-unclassified`. Prefer another model for this work type.

## All runs

Every row and condition, grouped by base model. ★ marks the row chosen above; superseded, control and deprioritized rows are marked. Throughput is per request, median [p10–p90]; n/a where the runtime does not report it (cloud APIs report no timings).

**Matched score** = for each of the same 26 tasks, the share of that model's scored repeats that passed, averaged across tasks, so every model is scored on the same task list.

Cost, tokens and time are matched the same way: per task first (mean over that model's measured runs), then across the same tasks. Full-suite cost = running every task once; cost per verified pass = full-suite cost ÷ expected passes (Σ per-task pass rates).

| Model | Deployment | Matched score | Coverage | Not scored | Matched median verified | Matched tokens in / out per task | Input tok/s | Output tok/s | Cached % | TTFT | Matched cost per task (coverage) | Full-suite cost | Cost per verified pass | Raw attempts (95% Wilson) | Raw cost per run | Top failure pattern | Anchors raw / adjusted |
|---|---|---:|---|---|---:|---:|---|---|---:|---:|---|---:|---:|---|---|---|---|
| ★ [Claude Sonnet 5.5](claude-sonnet-5.5.md) | cloud | 91% | tasks: 26/26, repeats: 3 | — | 28s | 213,174 / 6,037 | n/a | n/a | 90% | n/a | $0.133 (26/26 tasks) | $3.46 | $0.146 | 71/78 (83%–96%) | $0.139/run | `model-failure-unclassified` ×3 | 12/15 / 12/15 |
| [Claude Sonnet 5.5 (split tools control, single repeat, not pooled)](claude-sonnet-5.5-split.md) *(control)* | cloud | 94% | tasks: 18/26, repeats: 1 | — | 39s | 232,159 / 6,993 (18/26 tasks) | n/a | n/a | 90% | n/a | $0.148 (18/26 tasks, incomplete) | $2.66 (incomplete) | $0.157 (incomplete) | 17/18 (74%–99%) | $0.148/run | `wrong-domain-rule` ×1 | — |
| ★ [MAI Code 2](mai-code-2.md) | cloud | 88% | tasks: 26/26, repeats: 3 | 1 excluded: task fault | 113s | 352,064 / 7,253 | n/a | n/a | 87% | n/a | $0.050 (26/26 tasks) | $1.30 | $0.057 | 69/78 (80%–94%) | $0.052/run | `unsupported-defect-claim` ×3 | 12/15 / 12/15 |
| [MAI Code 2 (split tools control, single repeat, not pooled)](mai-code-2-split.md) *(control)* | cloud | 78% | tasks: 18/26, repeats: 1 | — | 119s | 310,962 / 8,375 (18/26 tasks) | n/a | n/a | 88% | n/a | $0.047 (18/26 tasks, incomplete) | $0.85 (incomplete) | $0.060 (incomplete) | 14/18 (55%–91%) | $0.047/run | `stale-derived-document` ×1 | — |
| ★ [Claude Opus 5.5](claude-opus-5.5.md) | cloud | 97% | tasks: 26/26, repeats: 3 | 1 excluded: task fault | 64s | 329,133 / 9,576 | n/a | n/a | 92% | n/a | $0.386 (26/26 tasks) | $10.03 | $0.396 | 76/78 (91%–99%) | $0.386/run | `wrong-domain-rule` ×2 | 15/15 / 15/15 |
| ★ [GPT 6.2 Sol](gpt-6.2-sol.md) | cloud | 96% | tasks: 26/26, repeats: 3 | 2 excluded: task fault | 82s | 654,516 / 7,024 | n/a | n/a | 96% | n/a | $0.199 (26/26 tasks) | $5.18 | $0.207 | 75/78 (89%–99%) | $0.199/run | `unsupported-defect-claim` ×3 | 15/15 / 15/15 |
| ★ [GPT 6.2 Astra](gpt-6.2-astra.md) | cloud | 100% | tasks: 26/26, repeats: 3 | — | 66s | 259,387 / 4,071 | n/a | n/a | 93% | n/a | $0.436 (26/26 tasks) | $11.33 | $0.436 | 78/78 (95%–100%) | $0.436/run | none | 15/15 / 15/15 |
| ★ [Gemini 4 Neon](gemini-4-neon.md) | cloud | 100% | tasks: 26/26, repeats: 3 | 2 excluded: task fault | 156s | 156,731 / 18,426 | n/a | n/a | 73% | n/a | $0.420 (26/26 tasks) | $10.92 | $0.420 | 78/78 (95%–100%) | $0.420/run | none | 15/15 / 15/15 |
| ★ [GPT 5.6 Sol](gpt-5.6-sol.md) | cloud | 95% | tasks: 26/26, repeats: 3 | 2 excluded: task fault | 84s | 421,396 / 7,326 | n/a | n/a | 92% | n/a | $0.442 (26/26 tasks) | $11.50 | $0.466 | 74/78 (88%–98%) | $0.442/run | `unsupported-defect-claim` ×3 | 12/15 / 12/15 |
| [Inkling-2-mini (local, native config, split tools)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split.md) | local laptop | 88% | tasks fitted: 24/26, repeats: 1 | 1 excluded: task fault, 2 harness-blocked: Mac attribution guard | 222s | 490,116 / 18,646 (24/26 tasks) | 960 [282–1678] | 74 [56–109] | 96% | 0.35s | $0.000 (24/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 21/24 (69%–96%) | $0.000/run | `wrong-domain-rule` ×1 | — |
| [Inkling-2-mini (local, native/tokenizer config)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer.md) | local laptop | 50% | tasks fitted: 14/26, repeats: 1 | 3 pending rerun, 1 excluded: task fault | 270s | 349,900 / 14,845 (14/26 tasks) | 1017 [244–1759] | 82 [54–114] | 97% | 0.41s | $0.000 (14/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 7/14 (27%–73%) | $0.000/run | `model-failure-unclassified` ×3 | — |
| [Inkling-2-mini (local, earlier hybrid config)](mtplx-inkling-2-mini-optimized-quality.md) | local laptop | 65% | tasks fitted: 10/26, repeats: 1–2 | 7 pending rerun, 1 excluded: task fault | 135s | 108,782 / 7,791 (10/26 tasks) | 1186 [424–1926] | 93 [61–126] | 93% | 0.36s | $0.000 (10/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 11/17 (41%–83%) | $0.000/run | `premature-stop-without-edit` ×4 | — |
| ★ [Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools)](luce-home-strix.md) | self-hosted infrastructure | 92% | tasks fitted: 25/26, repeats: 1 | 1 excluded: task fault | 432s | 990,640 / 30,409 (25/26 tasks) | 418 [178–696] | 57 [33–89] | 98% | n/a | $0.000 (25/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 23/25 (75%–98%) | $0.000/run | `budget-noncompletion` ×1 | — |
| [Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools)](inkling-2-mini-sq-20-home-strix.md) | self-hosted infrastructure | 78% | tasks fitted: 18/26, repeats: 1 | — | 405s | 688,962 / 24,886 (18/26 tasks) | 462 [90–1214] | 39 [26–55] | 98% | n/a | $0.000 (18/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 14/18 (55%–91%) | $0.000/run | `unsupported-defect-claim` ×2 | — |
| [Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools)](inkling-2-mini-home-strix.md) | self-hosted infrastructure | 86% | tasks fitted: 22/26, repeats: 1 | 4 pending rerun, 1 excluded: task fault | 278s | 554,619 / 18,719 (22/26 tasks) | n/a | n/a | 95% | n/a | $0.000 (22/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 19/22 (67%–95%) | $0.000/run | `stale-derived-document` ×1 | — |
| [luce-home-strix-superseded-v1](luce-home-strix-superseded-v1.md) *(superseded)* | self-hosted infrastructure | 88% | tasks fitted: 16/26, repeats: 1 | 1 pending rerun, 1 excluded: task fault | 457s | 1,034,528 / 34,257 (16/26 tasks) | 401 [170–705] | 57 [34–89] | 98% | n/a | $0.000 (16/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 14/16 (64%–97%) | $0.000/run | `ignored-existing-state` ×1 | — |
| [Qwen 3.8 27B (local, native config, split tools)](mtplx-qwen38-27b-optimized-speed-split.md) *(partial (deprioritized by user))* | local laptop | 100% | tasks fitted: 5/26, repeats: 1–2 | 3 pending rerun | 367s | 132,070 / 15,266 (5/26 tasks) | 484 [231–660] | 44 [37–71] | 95% | 0.99s | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 6/6 (61%–100%) | $0.000/run | none | — |
| [Bonsai 2 27B (local, native config, split tools)](mtplx-bonsai-2-27b-optimized-speed-split.md) *(partial (deprioritized by user))* | local laptop | 80% | tasks fitted: 5/26, repeats: 1 | 5 pending rerun, 1 excluded: task fault | 742s | 477,898 / 35,783 (5/26 tasks) | 386 [199–644] | 48 [35–70] | 98% | 0.62s | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 4/5 (38%–96%) | $0.000/run | `model-failure-unclassified` ×1 | — |
| ★ [GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools)](glm-5.3-flash-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 5/26, repeats: 1 | 11 unscored (stopped early by user) | 2441s | 299,771 / 21,368 (5/26 tasks) | n/a | n/a | 98% | n/a | $0.000 (5/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 5/5 (57%–100%) | $0.000/run | none | — |
| ★ [Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools)](halogen-qwen3.8-flash-next-home-strix.md) | self-hosted infrastructure | 100% | tasks fitted: 24/26, repeats: 1 | 2 pending rerun | 173s | 328,666 / 19,529 (24/26 tasks) | 937 [278–1537] | 90 [73–112] | n/a | n/a | $0.000 (24/26 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 24/24 (86%–100%) | $0.000/run | none | — |

## Cost reconciliation

Native cost includes uncached input, cache reads and writes, output and reasoning; it is a list-price equivalent before plan allowances. The estimate uses the dated rate snapshot (2026-11-28).

| Model | Native $/run | List-price estimate $/run | Difference | Reasoning accounting | Flag (>15%) |
|---|---:|---:|---:|---|---|
| Claude Sonnet 5.5 | 0.139 | 0.139 | +0% | inside output | no |
| MAI Code 2 | 0.052 | 0.052 | +0% | inside output | no |
| Claude Opus 5.5 | 0.386 | 0.386 | -0% | inside output | no |
| GPT 6.2 Sol | 0.199 | 0.199 | +0% | inside output | no |
| GPT 6.2 Astra | 0.436 | 0.436 | +0% | inside output | no |
| Gemini 4 Neon | 0.420 | 0.420 | -0% | inside output | no |
| GPT 5.6 Sol | 0.442 | 0.442 | +0% | inside output | no |

Raw attempt counts differ because Sonnet and MAI also ran earlier rounds with three repeats, the newer models started with one screen attempt per task, and harness-fault, task-fault and local input-admission runs are not scored (shown under Not scored).

## Pass rate by work type

| Work type | Claude Sonnet 5.5 | Claude Sonnet 5.5 (split tools control, single repeat, not pooled) | MAI Code 2 | MAI Code 2 (split tools control, single repeat, not pooled) | Claude Opus 5.5 | GPT 6.2 Sol | GPT 6.2 Astra | Gemini 4 Neon | GPT 5.6 Sol | Inkling-2-mini (local, native config, split tools) | Inkling-2-mini (local, native/tokenizer config) | Inkling-2-mini (local, earlier hybrid config) | Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools) | Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools) | Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools) | luce-home-strix-superseded-v1 | Qwen 3.8 27B (local, native config, split tools) | Bonsai 2 27B (local, native config, split tools) | GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools) | Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Design × medium | 4/6 | 2/2 | 3/6 | 0/2 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/1 | 1/1 | 1/1 | 1/2 | 1/2 | 0/1 | 1/2 | — | — | — | 1/1 |
| Experiment × large | 3/3 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | — | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 1/1 |
| Experiment × medium | 3/3 | — | 3/3 | — | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | — | — | 1/1 | — | 1/1 | — | — | — | — | 1/1 |
| Experiment × small | 3/3 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 1/1 | 1/1 | 1/1 | 1/1 | 2/2 | 1/1 | 1/1 | 1/1 |
| Implement × medium | 18/18 | 3/3 | 18/18 | 3/3 | 18/18 | 18/18 | 18/18 | 18/18 | 18/18 | 6/6 | 2/3 | 0/1 | 6/6 | 3/3 | 6/6 | 3/3 | — | — | 1/1 | 6/6 |
| Implement × small | 9/9 | 3/3 | 9/9 | 3/3 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 3/3 | 2/3 | 5/6 | 3/3 | 3/3 | 3/3 | 3/3 | 2/2 | 1/2 | 1/1 | 3/3 |
| Operate × large | 3/3 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | — | — | — | 1/1 | 1/1 | — | 1/1 | — | — | — | 1/1 |
| Operate × small | 3/3 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | 1/1 |
| Orchestrate × large | 1/3 | 0/1 | 3/3 | 1/1 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 | — | 1/1 | 0/1 | 0/1 | 1/1 | — | — | — | 1/1 |
| Orchestrate × medium | 3/3 | 1/1 | 2/3 | 0/1 | 3/3 | 0/3 | 3/3 | 3/3 | 2/3 | 1/1 | — | — | — | 1/1 | — | — | — | — | — | 1/1 |
| Research × medium | 3/3 | 1/1 | 3/3 | 1/1 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — | — | — | 1/1 |
| Research × small | 3/6 | — | 3/6 | — | 6/6 | 6/6 | 6/6 | 6/6 | 5/6 | 2/2 | — | — | 2/2 | — | 2/2 | — | — | — | 1/1 | 2/2 |
| Review and repair × medium | 9/9 | 2/2 | 7/9 | 1/2 | 9/9 | 9/9 | 9/9 | 9/9 | 7/9 | 2/3 | 1/1 | 1/2 | 3/3 | 1/2 | 2/2 | 1/1 | — | 1/1 | 1/1 | 2/2 |
| Understand and plan × small | 6/6 | 1/1 | 6/6 | 1/1 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/2 | 0/1 | 1/2 | 1/2 | 0/1 | 1/2 | 0/1 | 1/1 | — | — | 2/2 |

## Routing picks (cloud, pooled across conditions)

| Work type | Established | Provisional | Most reliable |
|---|---|---|---|
| Design × medium | insufficient evidence | GPT 6.2 Astra | GPT 6.2 Astra |
| Experiment × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Implement × medium | Claude Sonnet 5.5 | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Implement × small | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Operate × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Operate × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Orchestrate × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Orchestrate × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Research × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Research × small | insufficient evidence | Claude Opus 5.5 | Claude Opus 5.5 |
| Review and repair × medium | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Understand and plan × small | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |

Established: n≥5, 95% lower bound ≥80%, fastest. Provisional (weaker): n≥6 across ≥2 tasks, point success ≥90%, lower bound ≥50%, fastest. Every run is a fresh session; selection roles in admission are disclosed per scorecard.

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).
