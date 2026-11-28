# Model overview

Generated from verified ledgers; do not hand-edit. Cloud and local are never pooled in one cell. Cost = native copilotUsage.total_nano_aiu × 10⁻⁹ AI credits × $0.01 per credit (GitHub's published rate, checked 2026-11-28). Local inference is $0 spend; energy unknown. Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

## How to choose

1. **Spend to get a task done:** read *Cost per verified pass*. It is the full-suite cost (every task once, failed attempts included) divided by the expected number of passes, so a cheap model that fails often is charged for its retries.
2. **Tied on correctness:** models whose 95% Wilson interval on scored attempts over the matched tasks overlaps the best model's (GPT 6.2 Astra, matched 100%). Differences inside this set are not statistically distinguishable at this sample size.
3. **Then trade time against cost inside the tie set.** ★ marks the Pareto frontier: no other tied model is both faster and cheaper per verified pass.

| Tied model | Matched score (95% Wilson, attempts) | Matched median verified | Cost per verified pass | Top failure pattern | Frontier |
|---|---:|---:|---:|---|---|
| GPT 6.2 Astra | 100% (85%–100%) | 75s | $0.434 | none |  |
| Gemini 4 Neon | 100% (85%–100%) | 158s | $0.437 (incomplete) | none |  |
| GPT 5.6 Sol | 100% (85%–100%) | 86s | $0.446 (incomplete) | none |  |
| GPT 6.2 Sol | 95% (77%–99%) | 89s | $0.200 (incomplete) | `unsupported-defect-claim` ×1 |  |
| Claude Sonnet 5.5 | 94% (82%–97%) | 37s | $0.183 (incomplete) | `stale-derived-document` ×2 | ★ |
| Claude Opus 5.5 | 91% (72%–97%) | 58s | $0.432 | `wrong-domain-rule` ×2 |  |
| MAI Code 2 | 88% (72%–92%) | 105s | $0.074 (incomplete) | `unsupported-defect-claim` ×3 | ★ |

Not tied (clearly lower correctness): none. Figures marked incomplete lack measured cost on some tasks, so the frontier for them is provisional.

4. **Per-work-type overrides** (cloud; ≥4 attempts, ≥25 points below the best, and the 95% upper bound below the best rate):

- **Claude Sonnet 5.5 on Design:** 4/6 vs best 100%; mostly `stale-derived-document`. Prefer another model for this work type.
- **MAI Code 2 on Design:** 3/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **MAI Code 2 on Experiment:** 5/7 vs best 100%; mostly `spec-misread`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Orchestrate:** 4/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.

## All models

**Matched score** = for each of the same 22 tasks, the share of that model's scored repeats that passed, averaged across tasks, so every model is scored on the same task list.

Cost, tokens and time are matched the same way: per task first (mean over that model's measured runs), then across the same tasks. Full-suite cost = running every task once; cost per verified pass = full-suite cost ÷ expected passes (Σ per-task pass rates).

| Model | Deployment | Matched score | Coverage | Not scored | Matched median verified | Matched tokens in / out per task | Matched cost per task (coverage) | Full-suite cost | Cost per verified pass | Raw attempts (95% Wilson) | Raw cost per run | Top failure pattern | Anchors raw / adjusted |
|---|---|---:|---|---|---:|---:|---|---:|---:|---|---|---|---|
| [Claude Sonnet 5.5](claude-sonnet-5.5.md) | cloud | 94% | tasks: 22/22, repeats: 1–3 | — | 37s | 217,290 / 6,252 | $0.167 (15/22 tasks, incomplete) | $2.51 (incomplete) | $0.183 (incomplete) | 48/52 (82%–97%) | $0.167/run | `stale-derived-document` ×2 | 9/9 / 9/9 |
| [MAI Code 2](mai-code-2.md) | cloud | 88% | tasks: 22/22, repeats: 1–3 | — | 105s | 347,481 / 6,739 | $0.061 (15/22 tasks, incomplete) | $0.92 (incomplete) | $0.074 (incomplete) | 44/52 (72%–92%) | $0.061/run | `unsupported-defect-claim` ×3 | 9/9 / 9/9 |
| [Claude Opus 5.5](claude-opus-5.5.md) | cloud | 91% | tasks: 22/22, repeats: 1 | — | 58s | 342,043 / 9,829 | $0.393 (22/22 tasks) | $8.64 | $0.432 | 20/22 (72%–97%) | $0.393/run | `wrong-domain-rule` ×2 | 9/9 / 9/9 |
| [GPT 6.2 Sol](gpt-6.2-sol.md) | cloud | 95% | tasks: 21/22, repeats: 1 | 1 pending rerun | 89s | 574,246 / 7,096 (21/22 tasks) | $0.191 (21/22 tasks, incomplete) | $4.01 (incomplete) | $0.200 (incomplete) | 20/21 (77%–99%) | $0.191/run | `unsupported-defect-claim` ×1 | 9/9 / 9/9 |
| [GPT 6.2 Astra](gpt-6.2-astra.md) | cloud | 100% | tasks: 22/22, repeats: 1 | — | 75s | 259,635 / 4,091 | $0.434 (22/22 tasks) | $9.55 | $0.434 | 22/22 (85%–100%) | $0.434/run | none | 9/9 / 9/9 |
| [Gemini 4 Neon](gemini-4-neon.md) | cloud | 100% | tasks: 21/22, repeats: 1 | 1 pending rerun | 158s | 159,357 / 19,179 (21/22 tasks) | $0.437 (21/22 tasks, incomplete) | $9.17 (incomplete) | $0.437 (incomplete) | 21/21 (85%–100%) | $0.437/run | none | 9/9 / 9/9 |
| [GPT 5.6 Sol](gpt-5.6-sol.md) | cloud | 100% | tasks: 21/22, repeats: 1 | 1 excluded: task fault | 86s | 420,324 / 7,682 (21/22 tasks) | $0.446 (21/22 tasks, incomplete) | $9.36 (incomplete) | $0.446 (incomplete) | 21/21 (85%–100%) | $0.446/run | none | 8/9 / 8/9 |
| [Inkling-2-mini (local)](mtplx-inkling-2-mini-optimized-quality.md) | local laptop | 50% | tasks fitted: 16/22, repeats: 1 | 6 pending rerun | 100s | 119,830 / 9,715 (16/22 tasks) | $0.000 (16/22 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 8/16 (28%–72%) | $0.000/run | `premature-stop-without-edit` ×3 | — |

## Cost reconciliation

Native cost includes uncached input, cache reads and writes, output and reasoning; it is a list-price equivalent before plan allowances. The estimate uses the dated rate snapshot (2026-11-28).

| Model | Native $/run | List-price estimate $/run | Difference | Reasoning accounting | Flag (>15%) |
|---|---:|---:|---:|---|---|
| Claude Sonnet 5.5 | 0.167 | 0.167 | +0% | inside output | no |
| MAI Code 2 | 0.061 | 0.061 | +0% | inside output | no |
| Claude Opus 5.5 | 0.393 | 0.393 | +0% | inside output | no |
| GPT 6.2 Sol | 0.191 | 0.191 | +0% | inside output | no |
| GPT 6.2 Astra | 0.434 | 0.434 | +0% | inside output | no |
| Gemini 4 Neon | 0.437 | 0.437 | +0% | inside output | no |
| GPT 5.6 Sol | 0.446 | 0.446 | +0% | inside output | no |

Raw attempt counts differ because Sonnet and MAI also ran earlier rounds with three repeats, the newer models started with one screen attempt per task, and harness-fault, task-fault and local input-admission runs are not scored (shown under Not scored).

## Pass rate by work type

| Work type | Claude Sonnet 5.5 | MAI Code 2 | Claude Opus 5.5 | GPT 6.2 Sol | GPT 6.2 Astra | Gemini 4 Neon | GPT 5.6 Sol | Inkling-2-mini (local) |
|---|---|---|---|---|---|---|---|---|
| Design × medium | 4/6 | 3/6 | 1/2 | 1/1 | 2/2 | 2/2 | 2/2 | 1/2 |
| Experiment × large | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | — |
| Experiment × medium | 3/3 | 1/3 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 |
| Experiment × small | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Implement × medium | 9/9 | 9/9 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 |
| Implement × small | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 |
| Operate × large | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | — | 1/1 | — |
| Operate × small | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Orchestrate × large | 1/3 | 3/3 | 0/1 | 1/1 | 1/1 | 1/1 | 1/1 | — |
| Orchestrate × medium | 3/3 | 2/3 | 1/1 | 0/1 | 1/1 | 1/1 | 1/1 | 0/1 |
| Research × medium | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Research × small | 4/4 | 4/4 | 2/2 | 2/2 | 2/2 | 2/2 | 1/1 | 2/2 |
| Review and repair × medium | 9/9 | 7/9 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/2 |
| Understand and plan × small | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 |

## Routing picks (cloud, pooled across conditions)

| Work type | Established | Provisional | Most reliable |
|---|---|---|---|
| Design × medium | insufficient evidence | insufficient evidence | Claude Sonnet 5.5 |
| Experiment × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Experiment × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Implement × medium | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Implement × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Operate × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Operate × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Orchestrate × large | insufficient evidence | insufficient evidence | insufficient evidence |
| Orchestrate × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Research × medium | insufficient evidence | insufficient evidence | insufficient evidence |
| Research × small | insufficient evidence | insufficient evidence | insufficient evidence |
| Review and repair × medium | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Understand and plan × small | insufficient evidence | insufficient evidence | insufficient evidence |

Established: n≥5, 95% lower bound ≥80%, fastest. Provisional (weaker): n≥6 across ≥2 tasks, point success ≥90%, lower bound ≥50%, fastest. Every run is a fresh session; selection roles in admission are disclosed per scorecard.

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-resource-unavailable (blocked pending user decision).
