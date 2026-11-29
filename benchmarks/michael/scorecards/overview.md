# Model overview

Generated from verified ledgers; do not hand-edit. Cloud and local are never pooled in one cell. Cost = native copilotUsage.total_nano_aiu × 10⁻⁹ AI credits × $0.01 per credit (GitHub's published rate, checked 2026-11-28). Local inference is $0 spend; energy unknown. Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, foal-meadow-regression-review-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, research-serverless-cost-v2, review-conflict-predictor-v3, yv-relevance-instrument-v2, yv-relevance-instrument-v4.

## How to choose

1. **Spend to get a task done:** read *Cost per verified pass*. It is the full-suite cost (every task once, failed attempts included) divided by the expected number of passes, so a cheap model that fails often is charged for its retries.
2. **Tied on correctness:** models whose 95% Wilson interval on scored attempts over the matched tasks overlaps the best model's (GPT 6.2 Astra, matched 100%). Differences inside this set are not statistically distinguishable at this sample size.
3. **Then trade time against cost inside the tie set.** ★ marks the Pareto frontier: no other tied model is both faster and cheaper per verified pass.

| Tied model | Matched score (95% Wilson, attempts) | Matched median verified | Cost per verified pass | Top failure pattern | Frontier |
|---|---:|---:|---:|---|---|
| GPT 6.2 Astra | 100% (95%–100%) | 66s | $0.418 | none |  |
| Gemini 4 Neon | 100% (95%–100%) | 156s | $0.416 | none |  |
| Claude Opus 5.5 | 97% (90%–99%) | 64s | $0.399 | `wrong-domain-rule` ×2 |  |
| GPT 6.2 Sol | 96% (88%–99%) | 82s | $0.202 | `unsupported-defect-claim` ×3 |  |
| Claude Sonnet 5.5 (split tools control, single repeat, not pooled) | 95% (75%–99%) | 34s | $0.152 (incomplete) | `wrong-domain-rule` ×1 |  |
| GPT 5.6 Sol | 94% (86%–98%) | 84s | $0.471 | `unsupported-defect-claim` ×3 |  |
| Claude Sonnet 5.5 | 90% (81%–95%) | 30s | $0.145 | `model-failure-unclassified` ×3 | ★ |

Not tied (clearly lower correctness): MAI Code 2, MAI Code 2 (split tools control, single repeat, not pooled). Figures marked incomplete lack measured cost on some tasks, so the frontier for them is provisional.

4. **Per-work-type overrides** (cloud; ≥4 attempts, ≥25 points below the best, and the 95% upper bound below the best rate):

- **Claude Sonnet 5.5 on Design:** 4/6 vs best 100%; mostly `stale-derived-document`. Prefer another model for this work type.
- **MAI Code 2 on Design:** 3/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Orchestrate:** 4/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **GPT 6.2 Sol on Orchestrate:** 3/6 vs best 100%; mostly `unsupported-defect-claim`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Research:** 6/9 vs best 100%; mostly `model-failure-unclassified`. Prefer another model for this work type.
- **MAI Code 2 on Research:** 6/9 vs best 100%; mostly `model-failure-unclassified`. Prefer another model for this work type.

## All models

**Matched score** = for each of the same 24 tasks, the share of that model's scored repeats that passed, averaged across tasks, so every model is scored on the same task list.

Cost, tokens and time are matched the same way: per task first (mean over that model's measured runs), then across the same tasks. Full-suite cost = running every task once; cost per verified pass = full-suite cost ÷ expected passes (Σ per-task pass rates).

| Model | Deployment | Matched score | Coverage | Not scored | Matched median verified | Matched tokens in / out per task | Matched cost per task (coverage) | Full-suite cost | Cost per verified pass | Raw attempts (95% Wilson) | Raw cost per run | Top failure pattern | Anchors raw / adjusted |
|---|---|---:|---|---|---:|---:|---|---:|---:|---|---|---|---|
| [Claude Sonnet 5.5](claude-sonnet-5.5.md) | cloud | 90% | tasks: 24/24, repeats: 3 | — | 30s | 214,888 / 5,876 | $0.131 (24/24 tasks) | $3.13 | $0.145 | 65/72 (81%–95%) | $0.137/run | `model-failure-unclassified` ×3 | 12/15 / 12/15 |
| [MAI Code 2](mai-code-2.md) | cloud | 88% | tasks: 24/24, repeats: 3 | 1 excluded: task fault | 113s | 346,378 / 7,128 | $0.050 (24/24 tasks) | $1.19 | $0.057 | 63/72 (78%–93%) | $0.051/run | `unsupported-defect-claim` ×3 | 12/15 / 12/15 |
| [Claude Opus 5.5](claude-opus-5.5.md) | cloud | 97% | tasks: 24/24, repeats: 3 | 1 excluded: task fault | 64s | 320,234 / 9,791 | $0.388 (24/24 tasks) | $9.30 | $0.399 | 70/72 (90%–99%) | $0.388/run | `wrong-domain-rule` ×2 | 15/15 / 15/15 |
| [GPT 6.2 Sol](gpt-6.2-sol.md) | cloud | 96% | tasks: 24/24, repeats: 3 | 2 excluded: task fault | 82s | 621,363 / 6,869 | $0.193 (24/24 tasks) | $4.64 | $0.202 | 69/72 (88%–99%) | $0.193/run | `unsupported-defect-claim` ×3 | 15/15 / 15/15 |
| [GPT 6.2 Astra](gpt-6.2-astra.md) | cloud | 100% | tasks: 24/24, repeats: 3 | — | 66s | 246,755 / 3,869 | $0.418 (24/24 tasks) | $10.02 | $0.418 | 72/72 (95%–100%) | $0.418/run | none | 15/15 / 15/15 |
| [Gemini 4 Neon](gemini-4-neon.md) | cloud | 100% | tasks: 24/24, repeats: 3 | 2 excluded: task fault | 156s | 154,531 / 18,315 | $0.416 (24/24 tasks) | $9.97 | $0.416 | 72/72 (95%–100%) | $0.416/run | none | 15/15 / 15/15 |
| [GPT 5.6 Sol](gpt-5.6-sol.md) | cloud | 94% | tasks: 24/24, repeats: 1–3 | 2 excluded: task fault | 84s | 424,559 / 7,481 | $0.445 (24/24 tasks) | $10.68 | $0.471 | 66/70 (86%–98%) | $0.450/run | `unsupported-defect-claim` ×3 | 12/15 / 12/15 |
| [Inkling-2-mini (local, native config, split tools)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split.md) | local laptop | 72% | tasks fitted: 18/24, repeats: 1 | 1 pending rerun, 1 excluded: task fault | 221s | 315,123 / 17,411 (18/24 tasks) | $0.000 (18/24 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 13/18 (49%–88%) | $0.000/run | `budget-noncompletion` ×3 | — |
| [Inkling-2-mini (local, native/tokenizer config)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer.md) | local laptop | 44% | tasks fitted: 18/24, repeats: 1 | 1 pending rerun | 203s | 292,525 / 14,690 (18/24 tasks) | $0.000 (18/24 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 8/18 (25%–66%) | $0.000/run | `model-failure-unclassified` ×3 | — |
| [Inkling-2-mini (local, earlier hybrid config)](mtplx-inkling-2-mini-optimized-quality.md) | local laptop | 54% | tasks fitted: 14/24, repeats: 1–2 | 5 pending rerun | 122s | 108,441 / 9,696 (14/24 tasks) | $0.000 (14/24 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 13/22 (39%–77%) | $0.000/run | `premature-stop-without-edit` ×4 | — |
| [Qwen 3.8 27B (local, native config, split tools)](mtplx-qwen38-27b-optimized-speed-split.md) | local laptop | 67% | tasks fitted: 9/24, repeats: 1–2 | — | 314s | 101,746 / 17,157 (9/24 tasks) | $0.000 (9/24 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 7/10 (40%–89%) | $0.000/run | `budget-noncompletion` ×3 | — |
| [Bonsai 2 27B (local, native config, split tools)](mtplx-bonsai-2-27b-optimized-speed-split.md) | local laptop | 45% | tasks fitted: 11/24, repeats: 1 | 1 excluded: task fault | 688s | 250,901 / 25,698 (11/24 tasks) | $0.000 (11/24 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 5/11 (21%–72%) | $0.000/run | `budget-noncompletion` ×5 | — |
| [Claude Sonnet 5.5 (split tools control, single repeat, not pooled)](claude-sonnet-5.5-split.md) | cloud | 95% | tasks: 19/24, repeats: 1 | — | 34s | 227,494 / 6,760 (19/24 tasks) | $0.144 (19/24 tasks, incomplete) | $2.73 (incomplete) | $0.152 (incomplete) | 18/19 (75%–99%) | $0.144/run | `wrong-domain-rule` ×1 | — |
| [MAI Code 2 (split tools control, single repeat, not pooled)](mai-code-2-split.md) | cloud | 79% | tasks: 19/24, repeats: 1 | — | 117s | 303,786 / 8,095 (19/24 tasks) | $0.046 (19/24 tasks, incomplete) | $0.87 (incomplete) | $0.058 (incomplete) | 15/19 (57%–91%) | $0.046/run | `stale-derived-document` ×1 | — |

## Cost reconciliation

Native cost includes uncached input, cache reads and writes, output and reasoning; it is a list-price equivalent before plan allowances. The estimate uses the dated rate snapshot (2026-11-28).

| Model | Native $/run | List-price estimate $/run | Difference | Reasoning accounting | Flag (>15%) |
|---|---:|---:|---:|---|---|
| Claude Sonnet 5.5 | 0.137 | 0.137 | +0% | inside output | no |
| MAI Code 2 | 0.051 | 0.051 | +0% | inside output | no |
| Claude Opus 5.5 | 0.388 | 0.388 | +0% | inside output | no |
| GPT 6.2 Sol | 0.193 | 0.193 | +0% | inside output | no |
| GPT 6.2 Astra | 0.418 | 0.418 | +0% | inside output | no |
| Gemini 4 Neon | 0.416 | 0.416 | +0% | inside output | no |
| GPT 5.6 Sol | 0.450 | 0.450 | +0% | inside output | no |

Raw attempt counts differ because Sonnet and MAI also ran earlier rounds with three repeats, the newer models started with one screen attempt per task, and harness-fault, task-fault and local input-admission runs are not scored (shown under Not scored).

## Pass rate by work type

| Work type | Claude Sonnet 5.5 | MAI Code 2 | Claude Opus 5.5 | GPT 6.2 Sol | GPT 6.2 Astra | Gemini 4 Neon | GPT 5.6 Sol | Inkling-2-mini (local, native config, split tools) | Inkling-2-mini (local, native/tokenizer config) | Inkling-2-mini (local, earlier hybrid config) | Qwen 3.8 27B (local, native config, split tools) | Bonsai 2 27B (local, native config, split tools) | Claude Sonnet 5.5 (split tools control, single repeat, not pooled) | MAI Code 2 (split tools control, single repeat, not pooled) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Design × medium | 4/6 | 3/6 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/2 | 1/2 | 1/2 | 0/1 | 0/1 | 2/2 | 0/2 |
| Experiment × large | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | — | — | — | 1/1 | 1/1 |
| Experiment × medium | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | — | — | — | — | — | — | — |
| Experiment × small | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 2/2 | 1/1 | 1/1 | 1/1 |
| Implement × medium | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 3/3 | 2/3 | 0/1 | — | 0/1 | 3/3 | 3/3 |
| Implement × small | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 3/3 | 2/3 | 5/6 | 2/3 | 1/3 | 3/3 | 3/3 |
| Operate × large | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | — | — | — | — | — | 1/1 | 1/1 |
| Operate × small | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 1/1 | 1/1 | 1/1 | 1/1 |
| Orchestrate × large | 1/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 | — | — | — | 0/1 | 1/1 |
| Orchestrate × medium | 3/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 | 2/3 | 0/1 | 0/1 | 0/1 | — | — | 1/1 | 0/1 |
| Research × medium | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | — | — | 1/1 | 1/1 |
| Research × small | 3/6 | 3/6 | 6/6 | 6/6 | 6/6 | 6/6 | 3/4 | 1/1 | 1/1 | 2/2 | 1/1 | 1/1 | 1/1 | 1/1 |
| Review and repair × medium | 9/9 | 7/9 | 9/9 | 9/9 | 9/9 | 9/9 | 7/9 | 1/2 | 1/2 | 1/3 | 0/1 | 1/2 | 2/2 | 1/2 |
| Understand and plan × small | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 0/1 | 0/1 | 1/2 | 1/1 | 0/1 | 1/1 | 1/1 |

## Routing picks (cloud, pooled across conditions)

| Work type | Established | Provisional | Most reliable |
|---|---|---|---|
| Design × medium | insufficient evidence | GPT 6.2 Astra | GPT 6.2 Astra |
| Experiment × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Implement × medium | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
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

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-resource-unavailable (blocked pending user decision).
