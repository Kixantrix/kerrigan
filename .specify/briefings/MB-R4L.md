# Briefing: MB-R4L local-model fairness, cost reporting, more local models

User (2026-11-28): "I noticed inkling 2 mini had some failures -- can we address
those? Also not seeing cost in tokens or $$ (there has to be some way for ghcp
to fetch it) Also was expecting more local models to be run per local ai session
to test how they compare. But that part after we've fixed what's wrong about
inkling 2 so we give the local models the best chance possible."

## A. Give Inkling-2-mini the best fair chance (first)
Analyse every local non-pass offline, from the retained per-request records,
before changing anything. The failures are premature-stop-without-edit x3,
ignored-existing-state, spec-misread, duplicate-defect, an output cap and the
input-admission caps. For each one, decide whether the cause is the model, our
local adapter, or a configuration that differs from how this model is meant to
run as an agent. Check:
1. **Stop handling.** Does our loop end the task when the model returns text
   without a tool call? Stock agent loops usually continue or nudge. Copy the
   Copilot CLI's actual behavior with custom providers. If it ends on the first
   tool-less reply, match it; if it continues, add the same continuation.
   Record which.
2. **Tool-call format.** Check the chat template, the tool schema rendering,
   parallel calls, malformed JSON and reasoning-content handling. Is anything
   the model emits dropped or misparsed?
3. **Output and reasoning budget.** Is 16,384 output tokens, including
   reasoning, starving the long tasks? Reasoning-token counts are unknown, so
   measure what's observable.
4. **Input cap.** Proceed with the approved 128 KiB pilot, then propose a
   bound from the data so all tasks can be admitted.
5. **Recommended settings.** Ask Local AI setup
   (bd5369f9-6de5-4f0e-8cc3-f76a2b61caad) for the model's recommended agentic
   settings: sampling, reasoning mode, system-prompt conventions, and MTPLX
   agent features.

Fix the adapter or harness causes as a new labeled local epoch. Changing
sampling or reasoning settings means a separately labeled local configuration,
agreed with Local AI setup. Then rerun every local task, all 32 latest tasks
where they fit, and report old versus new for each cause. Model failures stay
results.

## B. Cost (cloud)
GitHub publishes per-token prices per model: input, cached input, cache write
and output, at 1 AI credit = $0.01
(docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing).
Native usage already records input, output, cacheRead and cacheWrite tokens,
and `copilotUsage.tokenDetails`.
- Compute cost per run as AI credits and USD from the native counters and a
  dated, sha-pinned snapshot of that pricing table, using the right tier
  (Default or Long context, by the input threshold).
- Where native `copilotUsage` gives an authoritative credit or cost figure,
  prefer it, and report any discrepancy.
- Add to the scorecards and overview: cost per run, cost per verified pass, and
  tokens in, out and cached per run.
- Label it "list-price estimate, as of <date>". Plan allowances and promotional
  rates are noted, not netted out.
- Local cost stays unknown, except for measured energy.

## C. More local models (after A)
Ask Local AI setup for its inventory of models that are already downloaded and
runnable on this Mac, e.g. the MTPLX/Sushi/mlx-dspark Qwen pilot configurations.
No new downloads without its agreement. Pick 2-4 candidates, and run each on
the same task set under the post-A best-practice local condition. Each model is
its own local-laptop row and scorecard. Model switches go only through Local AI
setup's procedure, and serving setup is restored afterwards.

## Routing
R-local.device-io / R-local.os-specific. Standing autonomy applies. No cloud
and local overlap beyond the agreed concurrent rule.
