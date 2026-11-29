# Model overview

Generated from verified ledgers; do not hand-edit. Cloud and local are never pooled in one cell. Cost = native copilotUsage.total_nano_aiu × 10⁻⁹ AI credits × $0.01 per credit (GitHub's published rate, checked 2026-11-28). Local inference is $0 spend; energy unknown. Latest admitted task versions only; superseded versions excluded here (still in the matrix): design-alethiometer-case-v2, emv-thumbnails-gallery-v2, kerrigan-plan-conflict-queue-v2, orchestrate-voice-integration-v3, review-conflict-predictor-v3, yv-relevance-instrument-v2.

## How to choose

1. **Spend to get a task done:** read *Cost per verified pass*. It is the full-suite cost (every task once, failed attempts included) divided by the expected number of passes, so a cheap model that fails often is charged for its retries.
2. **Tied on correctness:** models whose 95% Wilson interval on scored attempts over the matched tasks overlaps the best model's (GPT 6.2 Astra, matched 100%). Differences inside this set are not statistically distinguishable at this sample size.
3. **Then trade time against cost inside the tie set.** ★ marks the Pareto frontier: no other tied model is both faster and cheaper per verified pass.

| Tied model | Matched score (95% Wilson, attempts) | Matched median verified | Cost per verified pass | Top failure pattern | Frontier |
|---|---:|---:|---:|---|---|
| GPT 6.2 Astra | 100% (94%–100%) | 69s | $0.422 | none |  |
| Gemini 4 Neon | 100% (94%–100%) | 160s | $0.426 | none |  |
| Claude Opus 5.5 | 97% (89%–99%) | 62s | $0.404 | `wrong-domain-rule` ×2 |  |
| GPT 6.2 Sol | 95% (87%–98%) | 96s | $0.193 | `unsupported-defect-claim` ×3 |  |
| GPT 5.6 Sol | 95% (87%–98%) | 84s | $0.469 | `unsupported-defect-claim` ×3 |  |
| Claude Sonnet 5.5 | 92% (83%–97%) | 28s | $0.142 | `stale-derived-document` ×2 | ★ |

Not tied (clearly lower correctness): MAI Code 2. Figures marked incomplete lack measured cost on some tasks, so the frontier for them is provisional.

4. **Per-work-type overrides** (cloud; ≥4 attempts, ≥25 points below the best, and the 95% upper bound below the best rate):

- **Claude Sonnet 5.5 on Design:** 4/6 vs best 100%; mostly `stale-derived-document`. Prefer another model for this work type.
- **MAI Code 2 on Design:** 3/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **Claude Sonnet 5.5 on Orchestrate:** 4/6 vs best 100%; mostly `wrong-domain-rule`. Prefer another model for this work type.
- **GPT 6.2 Sol on Orchestrate:** 3/6 vs best 100%; mostly `unsupported-defect-claim`. Prefer another model for this work type.

## All models

**Matched score** = for each of the same 22 tasks, the share of that model's scored repeats that passed, averaged across tasks, so every model is scored on the same task list.

Cost, tokens and time are matched the same way: per task first (mean over that model's measured runs), then across the same tasks. Full-suite cost = running every task once; cost per verified pass = full-suite cost ÷ expected passes (Σ per-task pass rates).

| Model | Deployment | Matched score | Coverage | Not scored | Matched median verified | Matched tokens in / out per task | Matched cost per task (coverage) | Full-suite cost | Cost per verified pass | Raw attempts (95% Wilson) | Raw cost per run | Top failure pattern | Anchors raw / adjusted |
|---|---|---:|---|---|---:|---:|---|---:|---:|---|---|---|---|
| [Claude Sonnet 5.5](claude-sonnet-5.5.md) | cloud | 92% | tasks: 22/22, repeats: 3 | — | 28s | 215,844 / 6,028 | $0.132 (22/22 tasks) | $2.90 | $0.142 | 61/66 (83%–97%) | $0.141/run | `stale-derived-document` ×2 | 12/15 / 12/15 |
| [MAI Code 2](mai-code-2.md) | cloud | 88% | tasks: 22/22, repeats: 3 | — | 119s | 356,957 / 6,966 | $0.051 (22/22 tasks) | $1.11 | $0.058 | 58/66 (78%–94%) | $0.053/run | `unsupported-defect-claim` ×3 | 12/15 / 12/15 |
| [Claude Opus 5.5](claude-opus-5.5.md) | cloud | 97% | tasks: 22/22, repeats: 2–3 | 1 excluded: task fault | 62s | 326,717 / 9,953 | $0.391 (22/22 tasks) | $8.61 | $0.404 | 63/65 (89%–99%) | $0.395/run | `wrong-domain-rule` ×2 | 15/15 / 15/15 |
| [GPT 6.2 Sol](gpt-6.2-sol.md) | cloud | 95% | tasks: 22/22, repeats: 1–3 | 2 excluded: task fault | 96s | 544,560 / 6,871 | $0.184 (22/22 tasks) | $4.05 | $0.193 | 61/64 (87%–98%) | $0.188/run | `unsupported-defect-claim` ×3 | 15/15 / 15/15 |
| [GPT 6.2 Astra](gpt-6.2-astra.md) | cloud | 100% | tasks: 22/22, repeats: 3 | — | 69s | 247,258 / 3,964 | $0.422 (22/22 tasks) | $9.28 | $0.422 | 66/66 (94%–100%) | $0.422/run | none | 15/15 / 15/15 |
| [Gemini 4 Neon](gemini-4-neon.md) | cloud | 100% | tasks: 22/22, repeats: 1–3 | 2 excluded: task fault | 160s | 156,260 / 19,061 | $0.426 (22/22 tasks) | $9.36 | $0.426 | 64/64 (94%–100%) | $0.424/run | none | 15/15 / 15/15 |
| [GPT 5.6 Sol](gpt-5.6-sol.md) | cloud | 95% | tasks: 22/22, repeats: 1–3 | 2 excluded: task fault | 84s | 429,074 / 7,601 | $0.448 (22/22 tasks) | $9.86 | $0.469 | 61/64 (87%–98%) | $0.453/run | `unsupported-defect-claim` ×3 | 12/15 / 12/15 |
| [Inkling-2-mini (local, native config, split tools)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split.md) | local laptop | 70% | tasks fitted: 20/22, repeats: 1 | 1 pending rerun, 1 excluded: task fault | 215s | 302,147 / 16,776 (20/22 tasks) | $0.000 (20/22 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 14/20 (48%–85%) | $0.000/run | `budget-noncompletion` ×3 | — |
| [Inkling-2-mini (local, native/tokenizer config)](mtplx-inkling-2-mini-optimized-quality-native-tokenizer.md) | local laptop | 48% | tasks fitted: 21/22, repeats: 1 | 1 pending rerun | 178s | 263,199 / 13,551 (21/22 tasks) | $0.000 (21/22 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 10/21 (28%–68%) | $0.000/run | `model-failure-unclassified` ×3 | — |
| [Inkling-2-mini (local, earlier hybrid config)](mtplx-inkling-2-mini-optimized-quality.md) | local laptop | 53% | tasks fitted: 16/22, repeats: 1–2 | 6 pending rerun | 121s | 114,055 / 9,668 (16/22 tasks) | $0.000 (16/22 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 15/25 (41%–77%) | $0.000/run | `premature-stop-without-edit` ×4 | — |
| [Qwen 3.8 27B (local, native config, split tools)](mtplx-qwen38-27b-optimized-speed-split.md) | local laptop | 70% | tasks fitted: 10/22, repeats: 1–2 | — | 261s | 98,276 / 16,062 (10/22 tasks) | $0.000 (10/22 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 8/11 (43%–90%) | $0.000/run | `budget-noncompletion` ×3 | — |
| [Bonsai 2 27B (local, native config, split tools)](mtplx-bonsai-2-27b-optimized-speed-split.md) | local laptop | 45% | tasks fitted: 11/22, repeats: 1 | 1 pending rerun, 1 excluded: task fault | 688s | 250,901 / 25,698 (11/22 tasks) | $0.000 (11/22 tasks, incomplete) | $0.00 (incomplete) | $0.000 (incomplete) | 5/11 (21%–72%) | $0.000/run | `budget-noncompletion` ×5 | — |

## Cost reconciliation

Native cost includes uncached input, cache reads and writes, output and reasoning; it is a list-price equivalent before plan allowances. The estimate uses the dated rate snapshot (2026-11-28).

| Model | Native $/run | List-price estimate $/run | Difference | Reasoning accounting | Flag (>15%) |
|---|---:|---:|---:|---|---|
| Claude Sonnet 5.5 | 0.141 | 0.141 | -0% | inside output | no |
| MAI Code 2 | 0.053 | 0.053 | +0% | inside output | no |
| Claude Opus 5.5 | 0.395 | 0.395 | +0% | inside output | no |
| GPT 6.2 Sol | 0.188 | 0.188 | +0% | inside output | no |
| GPT 6.2 Astra | 0.422 | 0.422 | +0% | inside output | no |
| Gemini 4 Neon | 0.424 | 0.424 | +0% | inside output | no |
| GPT 5.6 Sol | 0.453 | 0.453 | +0% | inside output | no |

Raw attempt counts differ because Sonnet and MAI also ran earlier rounds with three repeats, the newer models started with one screen attempt per task, and harness-fault, task-fault and local input-admission runs are not scored (shown under Not scored).

## Pass rate by work type

| Work type | Claude Sonnet 5.5 | MAI Code 2 | Claude Opus 5.5 | GPT 6.2 Sol | GPT 6.2 Astra | Gemini 4 Neon | GPT 5.6 Sol | Inkling-2-mini (local, native config, split tools) | Inkling-2-mini (local, native/tokenizer config) | Inkling-2-mini (local, earlier hybrid config) | Qwen 3.8 27B (local, native config, split tools) | Bonsai 2 27B (local, native config, split tools) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Design × medium | 4/6 | 3/6 | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/2 | 1/2 | 1/2 | 0/1 | 0/1 |
| Experiment × large | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | — | — | — |
| Experiment × medium | 3/3 | 1/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 1/1 | 0/1 | — | — |
| Experiment × small | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 2/2 | 1/1 |
| Implement × medium | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 3/3 | 2/3 | 0/1 | — | 0/1 |
| Implement × small | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 3/3 | 2/3 | 5/6 | 2/3 | 1/3 |
| Operate × large | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | — | — | — | — | — |
| Operate × small | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 | 1/2 | 1/1 | 1/1 |
| Orchestrate × large | 1/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 | — | — | — |
| Orchestrate × medium | 3/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 | 2/3 | 0/1 | 0/1 | 0/1 | — | — |
| Research × medium | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | 1/1 | 1/1 | — | — |
| Research × small | 5/6 | 6/6 | 5/5 | 4/4 | 6/6 | 4/4 | 4/4 | 2/2 | 2/2 | 4/4 | 2/2 | 1/1 |
| Review and repair × medium | 9/9 | 7/9 | 9/9 | 9/9 | 9/9 | 9/9 | 7/9 | 1/2 | 1/3 | 1/3 | 0/1 | 1/2 |
| Understand and plan × small | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/1 | 0/1 | 1/2 | 1/1 | 0/1 |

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
| Research × small | insufficient evidence | GPT 6.2 Astra | GPT 6.2 Astra |
| Review and repair × medium | insufficient evidence | Claude Sonnet 5.5 | Claude Sonnet 5.5 |
| Understand and plan × small | insufficient evidence | insufficient evidence | insufficient evidence |

Established: n≥5, 95% lower bound ≥80%, fastest. Provisional (weaker): n≥6 across ≥2 tasks, point success ≥90%, lower bound ≥50%, fastest. Every run is a fresh session; selection roles in admission are disclosed per scorecard.

Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. element-web and tutanota: host-resource-unavailable (blocked pending user decision).
