"""Per-model scorecards and an overview table, generated from the verified matrix records."""
import argparse
from collections import Counter, defaultdict
import glob
import json
from pathlib import Path
from statistics import median, quantiles

from benchmarks.michael.curriculum.metrics import wilson
from benchmarks.michael.matrix import generate, pooled
from benchmarks.michael.tasks import curriculum

HERE = Path(__file__).resolve().parent
NAMES = {"claude-sonnet-5.5": "Claude Sonnet 5.5", "mai-code-2": "MAI Code 2", "claude-opus-5.5": "Claude Opus 5.5",
         "gpt-6.2-sol": "GPT 6.2 Sol", "gpt-6.2-astra": "GPT 6.2 Astra", "gemini-4-neon": "Gemini 4 Neon",
         "gpt-5.6-sol": "GPT 5.6 Sol",
         "mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split": "Inkling-2-mini (local, native config, split tools)",
         "mtplx-inkling-2-mini-optimized-quality-native-tokenizer": "Inkling-2-mini (local, native/tokenizer config)",
         "mtplx-inkling-2-mini-optimized-quality": "Inkling-2-mini (local, earlier hybrid config)",
         "mtplx-qwen38-27b-optimized-speed-split": "Qwen 3.8 27B (local, native config, split tools)",
         "mtplx-qwen38-27b-optimized-speed": "Qwen 3.8 27B (local, native config)",
         "mtplx-bonsai-2-27b-optimized-speed-split": "Bonsai 2 27B (local, native config, split tools)",
         "claude-sonnet-5.5-parallel-v30": "Claude Sonnet 5.5 (Copilot CLI native, parallel tools ON v30; single repeat, control, not pooled)",
         "claude-sonnet-5.5-image-view-v31": "Claude Sonnet 5.5 (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)",
         "claude-opus-5.5-image-view-v31": "Claude Opus 5.5 (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)",
         "gpt-6.2-sol-image-view-v31": "GPT 6.2 Sol (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)",
         "gemini-4-neon-image-view-v31": "Gemini 4 Neon (Copilot CLI native, view_image on, image tasks only; v31 Mac harness, 2 repeats)",
         "crucible-nano-splitE-vis-img-cli-byok-v31-mac": "NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E, vision on, high effort; IMAGE tasks only; HARNESS: Copilot CLI BYOK v31, harness host Mac; 2 repeats, never pooled)",
         "claude-sonnet-5.5-split": "Claude Sonnet 5.5 (split tools control, single repeat, not pooled)", "mai-code-2-split": "MAI Code 2 (split tools control, single repeat, not pooled)",
         "luce-home-strix": "Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools)",
         "inkling-2-mini-sq-20-home-strix": "Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools)",
         "glm-5.3-flash-home-strix": "GLM-5.3-Flash Q2 (home Strix, ds4, served-context cap, split tools)",
         "halogen-qwen3.8-flash-next-home-strix": "Qwen3.8-Flash-Next (home Strix, Halogen 0.21.0 + MTP drafter, split tools)",
         "inkling-2-mini-home-strix": "Inkling-2-mini (home Strix, Halogen 0.20.7 preview, split tools)",
         "qwen3.8-flash-next-luce-home-strix": "Qwen3.8-Flash-Next (home Strix, Lucebox UD-Q4_K_XL + MTP, T=0, split tools)",
         "deepseek-v4-flash-luce-resent-home-strix": "DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, prior reasoning resent in history; disclosed variant)",
         "deepseek-v4-flash-luce-home-strix": "DeepSeek V4 Flash (home Strix, one box, Lucebox ds4-strix + DSpark, T=0, split tools)",
         "qwen3.8-flash-next-luce-abliterated-home-strix": "Qwen3.8-Flash-Next ABLITERATED (home Strix, Lucebox UD-Q4_K_XL mrfakename build + stock MTP, T=0, 8-task subset, split tools)",
         "halogen-qwen4-35b-a3b-0232-home-strix": "Qwen4-35B-A3B (home Strix ai-01, Halogen 0.23.2 ht4 + drafter-v2, 16 slots / 1M pool, Qwen sampling + server think penalty, full 26)",
         "qwen4-35b-a3b-mac-q4kxl-131k-qrec-home-strix": "Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q4_K_XL, ctx 131K, full 26)",
         "qwen4-35b-a3b-mac-mtplx300-bare-speed-home-strix": "Qwen4-35B-A3B (user's Mac, MTPLX 3.0.0 Bare-Speed pack, native MTP depth 3, ctx 262K, SSD session cache, Qwen-recommended sampling, full 26)",
         "qwen4-35b-a3b-mac-q3kxl-262k-qrec-home-strix": "Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q3_K_XL, ctx 262K, full 26)",
         "qwen4-35b-a3b-mac-q4km-131k-qrec-home-strix": "Qwen4-35B-A3B (user's Mac, Qwen-recommended sampling + cache-ram 2 GiB: UD-Q4_K_M, ctx 131K, full 26)",
         "qwen4-35b-a3b-mac-q4kxl-131k-clean-home-strix": "Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q4_K_XL, ctx 131K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26)",
         "qwen4-35b-a3b-mac-q3kxl-262k-clean-home-strix": "Qwen4-35B-A3B (user's Mac, CLEAN: llama.cpp Metal UD-Q3_K_XL, ctx 262K, q8_0 KV, engram on CPU/mmap, MTP, T=0, full 26)",
         "qwen4-35b-a3b-mac-iq4xs-131k-partial-home-strix": "Qwen4-35B-A3B (user's Mac, CLEAN: UD-IQ4_XS, ctx 131K; partial, stopped by scope change)",
         "qwen4-35b-a3b-mac-iq3xxs-131k-gate-home-strix": "Qwen4-35B-A3B (user's Mac, CLEAN: UD-IQ3_XXS, ctx 131K; single-task fit gate)",
         "qwen4-35b-a3b-mac-q2kxl-coresident-home-strix": "Qwen4-35B-A3B (user's Mac, UD-Q2_K_XL, ctx 131K/262K gates + 8-task subset; co-resident Inkling)",
         "qwen4-35b-a3b-mac-q4kxl-262k-home-strix": "Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-Q4_K_XL, ctx 262K, MTP, T=0, 8-task subset)",
         "qwen4-35b-a3b-mac-iq4xs-262k-home-strix": "Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-IQ4_XS, ctx 262K, MTP, T=0, 8-task subset)",
         "qwen4-35b-a3b-mac-q4kxl-131k-home-strix": "Qwen4-35B-A3B (user's Mac M5 Max 64 GB, llama.cpp Metal UD-Q4_K_XL, ctx 131K, MTP, T=0, 8-task subset)",
         "qwen4-35b-a3b-lcpp-home-strix": "Qwen4-35B-A3B (home Strix, llama.cpp Vulkan UD-Q4_K_XL, ctx 65K, T=0, 8-task subset, split tools)",
         "paiton-glimmer-r9700-low-cli-byok-v30": "Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, low effort, N=1; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)",
         "paiton-glimmer-r9700-medium-n8-cli-byok-v30": "Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=8; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)",
         "paiton-glimmer-r9700-medium-n4-colo-cli-byok-v30": "Muse-Glimmer-1.5-30B (home Strix ai-02 R9700, Paiton 240 W, medium effort, N=4 co-run with Nano on the iGPU; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)",
         "crucible-nano-high-n4-colo-cli-byok-v30": "NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort, N=4 co-run with Glimmer; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)",
         "crucible-nano-high-n4-cli-byok-v31-strix": "NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, high effort (medium requested, rendered as high), N=4 shared queue; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled)",
         "crucible-nano-splitE-vis-high-n8-cli-byok-v31-strix": "NemoChonk Nano 95B-A7B preview (home Strix ai-02, Crucible 0.63.0 + mb-split fractional E: R9700 trunk/KV + 2 whole and 120/512 split expert layers, rest on the iGPU; vision on; hybrid KV; high effort, N=8; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-01; numerically equivalent, never pooled)",
         "crucible-nano-low-n4-cli-byok-v31-strix": "NemoChonk Nano 95B-A7B preview (home Strix ai-02 iGPU, Crucible 0.63.0, low effort, N=4; HARNESS: Copilot CLI BYOK v31, harness host Strix ai-02; own host row, never pooled)",
         "splash-glimmer-mac-medium-cli-byok-v30": "Muse-Glimmer-1.5-30B (Mac M5 Max, Splash 1.9.3 INT4 + DFlash-2, medium effort; 8-task subset; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled)",
         "halogen-qwen3.8-flash-next-cli-byok-v30": "Qwen3.8-Flash-Next (home Strix ai-01, Halogen 0.21.0 standing, 4 x 256K; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)",
         "strixfold-dsv41-1214-cli-byok-v30": "DeepSeek-V4.1-Flash-1214 (home Strix, StrixFold TP2, 1M pool x 4 streams; HARNESS: Copilot CLI BYOK, parallel tools on v30; never pooled with bench-client rows)",
         "strixfold-dsv41-1214-home-strix": "DeepSeek-V4.1-Flash-1214 (home Strix, TWO boxes, StrixFold TP2 over ONE USB4 cable, nixlab EXL3 2.91bpw @31507125 local lock, CONTEXT 256K / 4 streams, DSpark drafts, full 26)",
         "deepseek-v4-flash-ds4-twobox-home-strix": "DeepSeek V4 Flash (home Strix, TWO boxes, ds4 pipeline Q4 over USB4, 8-task subset, split tools)",
         "luce-home-strix-fullctx": "Inkling-2-mini (home Strix, Lucebox IQ4_NL+DSpark, split tools, full context: capped-task supplement)",
         "inkling-2-mini-sq-20-home-strix-fullctx": "Inkling-2-mini (home Strix, Strata SQv2-20+DFlash2, split tools, full context: capped-task supplement)"}
# Local server configurations are separate rows: a server template/tool-mode change is a different condition.
LOCAL_CONFIG_SUFFIX = {"MB-R3/local-laptop/v15": "-native-tokenizer",
                       "MB-R3/local-laptop/v16": "-native-tokenizer-split", "MB-R3/local-laptop/v16q": "-split", "MB-R3/local-laptop/v17q": "-split",
                       "MB-R3/local-laptop/v17r": "-split", "MB-R3/local-laptop/v18q": "-split",
                       "MB-R3/local-laptop/v17b": "-split", "MB-R3/local-laptop/v18b": "-split",
                       # v21: same native config and split tools; only the admission gate changed (disclosed).
                       "MB-R3/local-laptop/v21": "-native-tokenizer-split",
                       # v22c: disclosed 32,768-output supplement for the output-capped tasks (global live cap, restored).
                       "MB-R3/local-laptop/v22c": "-native-tokenizer-split"}
# Conditions whose measurements were redone under a corrected condition; kept as separate, marked-superseded rows.
SUPERSEDED_CONDITIONS = {
    # Lucebox v1 (blocking ssh meter, 192 KiB cap) and its full-context supplement were redone as ai01-v2/v2b/v2c.
    "MB-R3/home-strix/ai01-v1": "-superseded-v1", "MB-R3/home-strix-fullctx/ai01-": "-superseded-v1"}
# Base models for the "Best run per model" table.
BASE_MODELS = (("mtplx-inkling", "Inkling-2-mini"), ("luce", "Inkling-2-mini"), ("inkling-2-mini", "Inkling-2-mini"),
               ("mtplx-qwen38", "Qwen 3.8 27B"), ("mtplx-bonsai", "Bonsai 2 27B"), ("glm-5.3-flash", "GLM-5.3-Flash"),
               ("halogen-qwen3.8-flash-next", "Qwen3.8-Flash-Next"), ("qwen3.8-flash-next", "Qwen3.8-Flash-Next"), ("deepseek-v4-flash", "DeepSeek V4 Flash"), ("strixfold-dsv41-1214", "DeepSeek-V4.1-Flash-1214"),
               ("qwen4-35b-a3b", "Qwen4-35B-A3B"), ("halogen-qwen4-35b-a3b", "Qwen4-35B-A3B"))
USER_STOPPED = {"glm-5.3-flash-home-strix"}
# Coordinator (2026-12-02): no further Mac window (v27) under the stop rule after the owner attribution-guard revision
# failed offline review; these tasks are harness-blocked, not model failures and not pending.
HARNESS_BLOCKED = {"mtplx-inkling-2-mini-optimized-quality-native-tokenizer-split": (
    ("design-alethiometer-gear-mesh", "vhs-room-registry-sync-v2"), "harness-blocked: Mac attribution guard")}
DEPRIORITIZED = {"mtplx-qwen38-27b-optimized-speed-split", "mtplx-qwen38-27b-optimized-speed",
                 "mtplx-bonsai-2-27b-optimized-speed-split"}


def base_model(model):
    for prefix, name in BASE_MODELS:
        if model.startswith(prefix):
            return name
    return NAMES.get(model.removesuffix("-split").removesuffix("-parallel-v30").removesuffix("-image-view-v31"), model)


def spread(values):
    if not values:
        return "n/a"
    v = sorted(values)
    q = lambda f: v[min(len(v) - 1, int(f * (len(v) - 1) + 0.5))]
    return f"{median(v):.0f} [{q(0.1):.0f}–{q(0.9):.0f}]"


def throughput(rows):
    """Per-request input (prefill) and output (decode) tok/s, median [p10–p90]; cached % of prompt tokens."""
    metrics = [r.get("request_metrics") or {} for r in rows]
    inp = [v for m in metrics for v in m.get("input_tps", [])]
    out = [v for m in metrics for v in m.get("output_tps", [])]
    ttft = [v for m in metrics for v in m.get("ttft_s", [])]
    known = [m for m in metrics if m.get("prompt_tokens")]
    cached = (f"{sum(m['cached_tokens'] for m in known) / sum(m['prompt_tokens'] for m in known):.0%}"
              if known else "n/a")
    return {"in": spread(inp), "out": spread(out), "cached": cached,
            "ttft": f"{median(ttft):.2f}s" if ttft else "n/a"}


# Runtimes that serve different models under one id (Lucebox serves every model as "luce"): rename by condition.
MODEL_BY_CONDITION = {"MB-R3/home-strix/ai01-qwen4-h0232-full": "halogen-qwen4-35b-a3b-0232",
                      "MB-R3/home-strix/mac-q4kxl-128k-qrec": "qwen4-35b-a3b-mac-q4kxl-131k-qrec",
                      "MB-R3/home-strix/mac-q3kxl-256k-qrec": "qwen4-35b-a3b-mac-q3kxl-262k-qrec",
                      "MB-R3/home-strix/mac-mtplx300-qwen4-full": "qwen4-35b-a3b-mac-mtplx300-bare-speed",
                      "MB-R3/home-strix/mac-q4km-128k-qrec": "qwen4-35b-a3b-mac-q4km-131k-qrec",
                      "MB-R3/home-strix/mac-q4kxl-128k-full": "qwen4-35b-a3b-mac-q4kxl-131k-clean",
                      "MB-R3/home-strix/mac-q3kxl-256k-full": "qwen4-35b-a3b-mac-q3kxl-262k-clean",
                      "MB-R3/home-strix/mac-iq4xs-128k-full": "qwen4-35b-a3b-mac-iq4xs-131k-partial",
                      "MB-R3/home-strix/mac-iq3xxs-128k-fit": "qwen4-35b-a3b-mac-iq3xxs-131k-gate",
                      "MB-R3/home-strix/mac-q2kxl-": "qwen4-35b-a3b-mac-q2kxl-coresident",
                      "MB-R3/home-strix/mac-qwen4-q4kxl-131k": "qwen4-35b-a3b-mac-q4kxl-131k",
                      "MB-R3/home-strix/mac-qwen4-iq4xs": "qwen4-35b-a3b-mac-iq4xs-262k",
                      "MB-R3/home-strix/mac-qwen4-q4kxl": "qwen4-35b-a3b-mac-q4kxl-262k",
                      "MB-R3/home-strix/sf1214-256k-full": "strixfold-dsv41-1214",
                      "MB-R3/byok/v30-sf1214-1m": "strixfold-dsv41-1214-cli-byok-v30",
                      "MB-R3/byok/v30-fn-ai01": "halogen-qwen3.8-flash-next-cli-byok-v30",
                      "MB-R3/byok/v30-glimmer-r9700-low": "paiton-glimmer-r9700-low-cli-byok-v30",
                      "MB-R3/byok/v30-glimmer-r9700-medium-n8": "paiton-glimmer-r9700-medium-n8-cli-byok-v30",
                      "MB-R3/byok/v30-glimmer-r9700-medium-n4-colo": "paiton-glimmer-r9700-medium-n4-colo-cli-byok-v30",
                      "MB-R3/byok/v30-nano-crucible-high-n4-colo": "crucible-nano-high-n4-colo-cli-byok-v30",
                      "MB-R3/byok/v31-nano-crucible-high-n4-strix": "crucible-nano-high-n4-cli-byok-v31-strix",
                      "MB-R3/byok/v31-nano-crucible-low-n4-strix": "crucible-nano-low-n4-cli-byok-v31-strix",
                      "MB-R3/byok/v31-nano-splitE-vis-high-n8-strix": "crucible-nano-splitE-vis-high-n8-cli-byok-v31-strix",
                      "MB-R3/byok/v31-nano-splitE-vis-img-mac": "crucible-nano-splitE-vis-img-cli-byok-v31-mac",
                      "MB-R3/byok/v30-glimmer-mac-splash-medium-8task": "splash-glimmer-mac-medium-cli-byok-v30",
                      "MB-R3/home-strix/twobox-dsv4-ds4q4": "deepseek-v4-flash-ds4-twobox",
                      "MB-R3/home-strix/ai02-qwen4-lcpp": "qwen4-35b-a3b-lcpp",
                      "MB-R3/home-strix/ai02-luce-fn-abl": "qwen3.8-flash-next-luce-abliterated",
                      "MB-R3/home-strix/ai02-dsv4-luce-v1": "deepseek-v4-flash-luce-resent",
                      "MB-R3/home-strix/ai02-dsv4-luce": "deepseek-v4-flash-luce",
                      "MB-R3/home-strix/ai01-luce-fn": "qwen3.8-flash-next-luce"}


def config_row(record):
    for prefix, model in MODEL_BY_CONDITION.items():
        if str(record.get("condition", "")).startswith(prefix):
            record = {**record, "model": model}
            break
    if record.get("deployment_class") == "cloud":
        suffix = ("-split" if "/split-v1" in str(record.get("condition", "")) else
                  "-parallel-v30" if "/cloud-v30-" in str(record.get("condition", "")) else
                  "-image-view-v31" if "/cloud-v31r5" in str(record.get("condition", "")) else "")
    else:
        condition = str(record.get("condition", ""))
        # The full-context supplement merges into its home row (the 192 KiB cap only gated admission).
        suffix = ("-home-strix" if condition.startswith("MB-R3/home-strix")
                  else LOCAL_CONFIG_SUFFIX.get(record.get("condition"), ""))
        for prefix, mark in SUPERSEDED_CONDITIONS.items():
            if condition.startswith(prefix):
                suffix += mark
    return {**record, "model": record["model"] + suffix} if suffix else record
SELECTION = {
    "gemini-4-neon": "Selection role in admission: every admitted round-3 task required a passing Gemini 4 Neon "
                     "blind solve, so the task set is filtered toward tasks it can solve.",
    "gpt-5.6-sol": "Selection role in admission: co-audited which tasks were admitted, fixed or retired.",
    "claude-sonnet-5.5": "Selection role in admission: co-audited which tasks were admitted, fixed or retired.",
}
USE, AVOID = 0.9, 0.67
ANCHOR_NOTES = ("Public anchors are scored only here, never in work-type routing. Raw is upstream-comparable; "
                "adjusted excludes failures confined to disclosed flagged behaviours (`anchor-overspecified`). "
                "Graded on the shared Colima VM (effective 2 GiB / 2 CPU cap). nginx base calibrates 2/8 natively "
                "vs 1/8 retained (admission holds). ansible and qutebrowser are admitted as `public-anchor-as-is`. "
                "element-web and tutanota: host-architecture-unavailable (amd64 verifiers under arm64 emulation exceed their "
                "frozen 300/330 s budget at 1 CPU; blocked pending the user's Rosetta decision; never graded on the Linux boxes).")


def anchor_split(rows):
    anchors = [r for r in rows if r["task"].startswith("anchor-")]
    return [r for r in rows if not r["task"].startswith("anchor-")], anchors


def anchor_scores(anchors):
    raw = (sum(r["resolved"] for r in anchors), len(anchors))
    kept = [r for r in anchors if "anchor-overspecified" not in r["failure_modes"]]
    return raw, (sum(r["resolved"] for r in kept), len(kept))


def pct(value):
    return "—" if value is None else f"{value:.0%}"


def ci(successes, n):
    lo, hi = wilson(successes, n)
    return f"{successes}/{n} ({lo:.0%}–{hi:.0%})"


def seconds(values):
    if not values:
        return "—"
    if len(values) < 2:
        return f"{values[0]:.0f}s"
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return f"{median(values):.0f}s [{q1:.0f}–{q3:.0f}]"


def per_run(rows, key):
    values = [r["tokens"][key] for r in rows]
    return None if not values or any(v is None for v in values) else sum(values) / len(values)


COST_NOTE = ("Cost = native copilotUsage.total_nano_aiu × 10⁻⁹ AI credits × $0.01 per credit "
             "(GitHub's published rate, checked 2026-11-28). Local inference is $0 spend; energy unknown.")


def cost(rows):
    values = [r["cost"] for r in rows if r["cost"] is not None]
    if not values:
        return "unknown"
    coverage = "" if len(values) == len(rows) else f", {len(values)}/{len(rows)} runs measured; rest unknown"
    return f"${sum(values) / len(values):.3f}/run (${sum(values):.2f} total{coverage})"


PRICES = json.loads((generate.HERE / "prices-2026-11-28.json").read_text())
CATEGORIES = (("uncached_input", "input"), ("cache_read", "cache_read"), ("cache_write", "cache_write"),
              ("output", "output"), ("reasoning", "output"))


def list_estimate(rows, model, *, reasoning_separate=True):
    """List-price equivalent (USD) per category from token counters and the dated rate snapshot."""
    rates = PRICES["rates"].get(model)
    priced = [r for r in rows if r.get("token_breakdown") and r["cost"] is not None]
    if not rates or not priced:
        return None
    usd = {}
    for category, rate in CATEGORIES:
        if category == "reasoning" and not reasoning_separate:
            continue
        tokens = sum(r["token_breakdown"][category] for r in priced)
        usd[category] = tokens * rates.get(rate, 0) * 1e-9 * PRICES["usdPerAiCredit"]
    native = sum(r["cost"] for r in priced)
    return {"runs": len(priced), "usd": usd, "estimate": sum(usd.values()), "native": native}


def reconcile(rows, model, threshold=0.15):
    options = [(False, list_estimate(rows, model, reasoning_separate=False)),
               (True, list_estimate(rows, model, reasoning_separate=True))]
    options = [(separate, value) for separate, value in options if value and value["native"] > 0]
    if not options:
        return None
    separate, best = min(options, key=lambda item: abs(item[1]["estimate"] / item[1]["native"] - 1))
    difference = best["estimate"] / best["native"] - 1
    return {**best, "reasoningSeparate": separate, "difference": difference, "flag": abs(difference) > threshold}


def tokens(rows):
    inp, out = per_run(rows, "inputTokens"), per_run(rows, "outputTokens")
    return "unknown" if inp is None or out is None else f"{inp:,.0f} / {out:,.0f}"


def blind_record(root):
    passed = failed = 0
    for path in sorted(glob.glob(str(root / "MBR3-*-admission.json"))):
        blind = json.loads(Path(path).read_bytes()).get("blind")
        if isinstance(blind, dict) and "passed" in blind:
            passed += blind["passed"] is True
            failed += blind["passed"] is not True
    return passed, failed


def summarize(model, rows, unscored):
    scored = [r for r in rows if r.get("eligible") is not False]
    scored, anchors = anchor_split(scored)
    successes = sum(r["resolved"] for r in scored)
    times = [r["completion_seconds"] for r in scored if r["resolved"] and not r.get("timing_excluded")]
    by_task = defaultdict(list)
    for r in scored:
        by_task[r["task"]].append(r["resolved"])
    repeated = {t: v for t, v in by_task.items() if len(v) >= 3}
    families = defaultdict(list)
    for r in scored:
        families[r["family"] + " × " + r["size"]["tier"]].append(r)
    failures = Counter(mode for r in scored for mode in r["failure_modes"])
    examples = {}
    for r in scored:
        for mode in r["failure_modes"]:
            examples.setdefault(mode, f"{r['task']} repeat {r['repeat']} ({r['condition']})")
    return {"model": model, "name": NAMES.get(model, model),
            "deployment": (scored or rows or unscored)[0]["deployment_class"],
            "conditions": sorted({r["condition"] for r in rows + unscored}),
            "n": len(scored), "successes": successes, "tasks": len(by_task),
            "pass_hat_3": (sum(all(v[:3]) for v in repeated.values()), len(repeated)),
            "pass_any": (sum(any(v) for v in by_task.values()), len(by_task)),
            "times": times, "excluded_times": sum(1 for r in scored if r.get("timing_excluded")),
            "rows": scored, "families": dict(sorted(families.items())), "failures": failures,
            "examples": examples, "unscored": unscored, "anchors": anchors}


def routing(value, model):
    picks = []
    for column, row in value["pooled_routing"]["recommendations"].items():
        for label, target in (("established", row["fastest_reliable"]), ("provisional", row["provisional"]["target"]),
                              ("most reliable", row["most_reliable"])):
            if target == model:
                picks.append(f"{column}: {label} (cloud, pooled across conditions)")
    for column, row in value["recommendations"].items():
        for label, target in (("established", row["target"]), ("provisional", row["provisional"]["target"])):
            if target and target.endswith(":" + model) and "local" in target:
                picks.append(f"{column}: {label} (local condition)")
    return picks


def outcome_line(card):
    """Budget noncompletions (speed vs work done) are their own category, separate from model failures."""
    budget = sum("budget-noncompletion" in (r.get("failure_modes") or []) for r in card["rows"])
    passed = sum(r["resolved"] is True for r in card["rows"])
    return (f"- **Outcomes:** {passed} pass, {len(card['rows']) - passed - budget} model fail, "
            f"{budget} budget noncompletion, {len(card['unscored'])} unscored")


def energy_line(card):
    values = [r.get("energy_joules") for r in card["rows"]]
    if values and all(isinstance(v, (int, float)) for v in values):
        mean = sum(values) / len(values)
        return (f"- **Peak memory / energy:** unknown / {mean / 1000:.1f} kJ per run (remote GPU package power, "
                "amdgpu hwmon at 1 Hz × request wall time; excludes the client Mac)")
    return "- **Peak memory / energy:** unknown / unknown (not measured; unknown is not zero)"


def breakdown_lines(card):
    check = reconcile(card["rows"], card["model"])
    if not check:
        return []
    n = check["runs"]
    per_run = {c: sum(r["token_breakdown"][c] for r in card["rows"] if r.get("token_breakdown") and
                      r["cost"] is not None) / n for c, _ in CATEGORIES}
    total = sum(check["usd"].values()) or 1
    parts = ", ".join(f"{c.replace('_', ' ')} {per_run[c]:,.0f} tok"
                      + (f" ({check['usd'][c] / total:.0%})" if c in check["usd"] else " (in output)")
                      for c, _ in CATEGORIES)
    return [f"- **Cost breakdown per run (list-price share):** {parts}",
            f"- **List-price check:** estimate ${check['estimate'] / n:.3f}/run vs native ${check['native'] / n:.3f}/run "
            f"({check['difference']:+.0%}; reasoning {'billed at output rate' if check['reasoningSeparate'] else 'inside output'})"
            + (" — **differs by more than 15%**" if check["flag"] else "")]


def verdict(card):
    rate = lambda rs: sum(r["resolved"] for r in rs) / len(rs)
    use = [f for f, rs in card["families"].items() if len(rs) >= 3 and rate(rs) >= USE]
    avoid = [f for f, rs in card["families"].items() if len(rs) >= 2 and rate(rs) < AVOID]
    return (", ".join(use) or "no work type with ≥3 runs at ≥90% yet",
            ", ".join(avoid) or "no work type with ≥2 runs below 67%")


def harness(card):
    """Rows are labeled by harness and never pooled across harnesses (a BYOK row is its own condition)."""
    labels = {r.get("harness") for r in card["rows"]} | {r.get("harness") for r in card.get("unscored", [])}
    if labels - {None}:
        tools = sorted({r.get("parallel_tools") for r in card["rows"] if r.get("parallel_tools")})
        return f"{'/'.join(sorted(labels - {None}))} (stock CLI agent loop and tools); parallel tools {', '.join(tools)}"
    if card["deployment"] == "cloud":
        if any("/cloud-v30-" in c for c in card["conditions"]):
            return "Copilot CLI (native MXC route); parallel tools on (v30, CLI default)"
        if any("/cloud-v31r5" in c for c in card["conditions"]):
            return "Copilot CLI (native MXC route, view_image on); parallel tools on (v31, CLI default)"
        return "Copilot CLI (native MXC route); parallel tools off (v≤29)"
    return "bench client (local adapter: Copilot CLI's tool set, own agent loop/prompting/history)"


def scorecard(card, value, blind):
    use, avoid = verdict(card)
    p3 = card["pass_hat_3"]
    lines = [f"# {card['name']} scorecard", "", "Generated from verified ledgers by "
             "`python -m benchmarks.michael.scorecards.generate`; do not hand-edit.", "",
             f"- **Model ID:** `{card['model']}`",
             f"- **Deployment:** {card['deployment']}",
             f"- **Harness:** {harness(card)}",
             f"- **Conditions/epochs:** {', '.join(card['conditions'])}",
             f"- **Overall:** {ci(card['successes'], card['n']) if card['n'] else 'no scored runs'} "
             f"across {card['tasks']} tasks; pass@1 {pct(card['successes'] / card['n'] if card['n'] else None)}",
             outcome_line(card),
             "- **pass^3:** " + (f"{p3[0]}/{p3[1]} tasks with ≥3 runs" if p3[1]
                                 else "not yet (fewer than 3 runs per task)"),
             f"- **Pass-any:** {card['pass_any'][0]}/{card['pass_any'][1]} tasks",
             *([f"- **Strict / with tool-call recovery:** {card['successes']}/{card['n']} / "
                f"{sum(r['resolved'] or r.get('tool_call_recovered') is True for r in card['rows'])}/{card['n']} "
                "(recovery executes tool calls the server left in reply text; strict is primary)"]
               if any("tool_call_recovered" in r for r in card["rows"]) else []),
             f"- **Verified time:** median [IQR] {seconds(card['times'])}"
             + (f"; {card['excluded_times']} host-sleep timing(s) excluded" if card["excluded_times"] else ""),
             f"- **Tokens per run (in / out):** {tokens(card['rows'])}",
             "- **Throughput per request (median [p10–p90]):** input {in} tok/s, output {out} tok/s; cached "
             "{cached} of prompt tokens; TTFT {ttft} (n/a where the runtime does not report it)".format(**throughput(card["rows"])),
             f"- **Cost:** {cost(card['rows'])}",
             *breakdown_lines(card),
             energy_line(card),
             f"- **Use it for:** {use}", f"- **Avoid it for:** {avoid}", "",
             "## By work type", "", "| Work type | Runs | Pass (95% Wilson) | Median verified | Tokens in / out per run |",
             "|---|---:|---|---:|---:|"]
    for family, rows in card["families"].items():
        times = [r["completion_seconds"] for r in rows if r["resolved"] and not r.get("timing_excluded")]
        lines.append(f"| {family} | {len(rows)} | {ci(sum(r['resolved'] for r in rows), len(rows))} | "
                     f"{seconds(times).split(' ')[0]} | {tokens(rows)} |")
    if card["anchors"]:
        (rp, rn), (ap, an) = anchor_scores(card["anchors"])
        lines += ["", "## Public anchors", "", f"- **Raw (upstream-comparable):** {ci(rp, rn)}",
                  f"- **Adjusted:** {ci(ap, an) if an else '—'}", "", "| Anchor | Runs | Raw pass |", "|---|---:|---:|"]
        by_anchor = defaultdict(list)
        for r in card["anchors"]:
            by_anchor[r["task"]].append(r)
        lines += [f"| {t} | {len(rs)} | {sum(r['resolved'] for r in rs)}/{len(rs)} |" for t, rs in sorted(by_anchor.items())]
        lines += ["", ANCHOR_NOTES]
    lines += ["", "## Failure patterns", ""]
    if card["failures"]:
        lines += ["| Pattern | Count | Example |", "|---|---:|---|"]
        lines += [f"| `{mode}` | {count} | {card['examples'][mode]} |" for mode, count in card["failures"].most_common()]
    else:
        lines.append("None observed in scored runs.")
    failed = sum(not r["resolved"] for r in card["rows"])
    lines += ["", "## Quality panel", "",
              f"{failed} scored failure(s); each was attributed by two independent auditors from other model "
              "families, deterministic evidence first. Only model-attributed failures are scored; "
              "harness/environment faults are listed under caveats and rerun as disclosed attempts."]
    picks = routing(value, card["model"])
    lines += ["", "## Routing picks", ""] + ([f"- {p}" for p in picks] or ["- Not currently a pick in any work type."])
    caveats = []
    if card["model"] in SELECTION:
        caveats.append(SELECTION[card["model"]])
    if card["model"] == "gemini-4-neon":
        caveats.append(f"Admission blind-solve record (round 3, native): {blind[0]} passed, {blind[1]} failed; "
                       "one VHS-v2 blind slot was a disclosed harness fault.")
    if card["deployment"] == "local laptop":
        caveats.append("Local co-tenancy: resident idle Colima/pa-dev-postgres; sleep-affected timings excluded; "
                       "never pooled with cloud.")
        caveats.append("Overall combines local adapter epochs (v9b, v9d, v12b) that share the 64 KiB input cap; "
                       "v12b also passes multiple tool calls and raised the protocol event-count cap. "
                       "Per-epoch cells are in the matrix; later epochs run concurrently with cloud cohorts.")
    mac_local = any("/mac-" in c for c in card["conditions"])
    # Runs before the 2026-12-07 overnight chain had the native Inkling MTPLX server (~20 GB footprint) and the bench
    # VM (Colima mbench, ~4.3 GB) co-resident; the preflight now refuses that, and the clean overnight runs supersede them.
    CO_RESIDENT = ("/mac-qwen4", "/mac-q2kxl-131k-fit", "/mac-q2kxl-262k-fit", "/mac-q2kxl-131k-s8")
    if any(any(c.endswith(x) or x + "-" in c for x in CO_RESIDENT) for c in card["conditions"]):
        caveats.append("CO-RESIDENT Inkling, 20 GB: the native Inkling MTPLX server (~20 GB footprint) and the bench VM "
                       "(Colima mbench, ~4.3 GB) were resident during these windows, so memory pressure, swap growth and "
                       "guard stops partly reflect them, not Qwen4 alone. Superseded by the clean overnight runs "
                       "(preflight: no other model server, bench VM stopped).")
    if mac_local:
        caveats.append("User's Mac (Apple M5 Max, 64 GB unified memory, shared with the bench client; not isolated), "
                       "llama.cpp 0570c97 built from source (Metal) driven through client v26 Mac-local mode (loopback "
                       "only, never the MTPLX port; resources from the Mac memory_pressure/swap snapshot; energy unknown). "
                       "Qwen4-35B-A3B (Apache-2.0, MoE ~3.8B active) + MTP draft n-max 3, one slot, T=0 explicit, "
                       "reasoning_effort not sent (template rejects 'medium'; template default), frozen 8-task subset. "
                       "The frozen Mac resource guard stops a window on critical pressure or on swap growth at 2 "
                       "consecutive request boundaries (any size, even ~30 MB). Inkling 2 Mini comparison uses its earlier "
                       "Mac split-row results (7 of 8 subset tasks; vhs harness-blocked) from earlier days/conditions: "
                       "pass/fail at T=0 is comparable; wall time and memory are not.")
    if any(x in c for c in card["conditions"] for x in ("/mac-q4kxl-128k-full", "/mac-q3kxl-256k-full", "/mac-iq4xs-128k-full", "/mac-iq3xxs-128k-fit")):
        caveats.append("CLEAN Mac run (2026-12-07): preflight refused any other resident model server (Inkling MTPLX stopped "
                       "and disabled by Local AI setup) and the bench VM was stopped during windows; q8_0 KV; the shard-2 "
                       "n-gram engram table kept file-backed on CPU (-ot per_layer_token_embd.weight=CPU); 32,768 output "
                       "cap (a 32K hit counts as runaway). Synthetic fit gates (MBR5-mac-qwen4-fit-gates.json) estimated "
                       "~34 GB, but real multi-turn use peaked at ~44 GB combined (phys_footprint 14-17 GB, likely llama.cpp "
                       "host-side prompt caching) with pressure 'warning' and min free 20-22%; swap grew <=0.2 GB. T=0 greedy "
                       "decoding is not the Qwen model-card sampling; most non-passes are 32K runaway loops, which may "
                       "partly reflect greedy decoding on low-bit quants. Grading batched after the last Mac window.")
    if any("/ai01-qwen4-h0232" in c for c in card["conditions"]):
        caveats.append("Qwen4-35B-A3B on Halogen flash-server 0.23.2 (registry digest sha256:fb9fdb7d4e5a…), ai-01: Halogen's own "
                       "ht4 checkpoint (18.4 GB) + n-gram lookup table + drafter-v2 (MTP depth-2; drafting for up to 64 "
                       "requests), CTX 262,144 per request, 16 slots over one 1,048,576-position KV pool, MAX_TOK 32,768. Client "
                       "sampling T 0.6 / top_p 0.95 / top_k 20 / min_p 0 (the Qwen4 card lists T 1.0 for thinking mode); presence "
                       "penalty 1.5 server-side inside thinking only (HALOGEN_THINK_PRESENCE_PENALTY); history keeps prior "
                       "reasoning (Qwen4 card: preserve_thinking on by default); reasoning_effort medium accepted. 32,768 output "
                       "cap (a 32K hit counts as runaway; none occurred). ai-01 Flash-Next was stopped for the trial. "
                       "Stochastic, single run per task.")
    if any("/mac-mtplx300-qwen4-full" in c for c in card["conditions"]):
        caveats.append("MTPLX 3.0.0 on the user's Mac (user-chosen test, handed over after Local AI setup's launcher was "
                       "blocked twice by its own startup checks). Pack Youssofal/Qwen4-35B-A3B-MTPLX-Bare-Speed rev 9d7fca1a "
                       "(~35.7 GB, n-gram/PLE table streamed from SSD), launched with the exact argv/env of 'mtplx serve "
                       "--dry-run --json': ctx 262,144, 1 request, lossless (exact attention, no KV quant), native MTP depth 3, "
                       "SSD session cache, native Qwen4 encoder. Runtime built from MTPLX's own uv.lock (fastapi 0.136.1, "
                       "pydantic 2.13.4): the prep runtime's newer fastapi 0.168/pydantic 2.14 made every chat request fail "
                       "(500). Same request profile as the llama.cpp Q3_K_XL qrec row: Qwen sampling T 0.6 / top_p 0.95 / "
                       "top_k 20 / min_p 0 / presence 1.5, reasoning_effort omitted (Qwen4 has no 'medium'; default 'high'). "
                       "Gates passed first: smoke + tool call; SSD restore across a server restart at 100K (TTFT 24.9 s cold "
                       "vs 2.3 s restored, 32 tokens re-prefilled); 261,632-token prompt correct (TTFT 68.8 s, peak "
                       "phys_footprint 39.0 GiB); MTP 66/69 drafts accepted. Real use over the full 26: phys_footprint "
                       "median 35 GiB, peak 41 GiB, system wired up to 40.1 GiB, min free 18%, pressure warning in 4.5% of "
                       "samples, no swap growth (llama.cpp Q3: ~36-37 GB combined). The first window start was refused with "
                       "zero requests by a preflight false positive (the model id in the controller's own arguments; fixed). "
                       "Standing llama.cpp server booted out for the window and restored after. Attribution judges were paced "
                       "(user rule) after HTTP 429 rate limits; for design-alethiometer-case-v4 and -gear-mesh, gpt-6.2-sol "
                       "took the Anthropic seat (claude-sonnet-5.5 sustained 429; coordinator-approved, judge-panel.json "
                       "receipts). design-alethiometer-case-v4's split panel was resolved to model (dropped terminal "
                       "newlines broke the explicit layout requirement). Stochastic, one run per task.")
    if any("-qrec" in c and "/mac-" in c for c in card["conditions"]):
        caveats.append("Qwen-recommended sampling RERUN (user-approved 2026-12-08, user AFK): Qwen model-card thinking-mode "
                       "sampling (temperature 0.6, top_p 0.95, top_k 20, min_p 0, presence_penalty 1.5) instead of T=0 "
                       "greedy, and llama-server --cache-ram 2048 (host prompt-cache cap); otherwise as the clean greedy rows "
                       "(preflight: no other model server, bench VM stopped; q8_0 KV; engram table on CPU/mmap; 32,768 output "
                       "cap, a 32K hit counts as runaway). Stochastic: one run per task, results vary run to run. Real-use "
                       "memory: combined ~36-37 GB, phys_footprint 7-9 GB (vs 14-17 GB without the cache cap), pressure normal, "
                       "no swap growth, min free 29-34%. The first launch (17:29:54Z) was refused with zero requests by a "
                       "preflight false positive (wrapper args mentioned llama-server; fixed). Grading batched after the last window.")
    if any("/mac-iq4xs-128k-full" in c for c in card["conditions"]):
        caveats.append("Partial: the overnight chain started this full-26 row before the user narrowed the scope to Q4_K_XL "
                       "@131K and Q3_K_XL @262K; stopped via stop.json after 6 tasks (the cut task is unscored).")
    if any(c.endswith("/mac-qwen4-q4kxl") or c.endswith("/mac-qwen4-q4kxl-b") for c in card["conditions"]):
        caveats.append("Two windows: attempt 1 stopped after 2 tasks on the swap guard while an operator 20.5 GB download "
                       "(20:41:43-20:50:19Z) and a user DockDoor perl helper (100% CPU) overlapped it (contended; its "
                       "sr-temporal pass stands); attempt 2 on a quiet Mac stopped during its first task on the same guard "
                       "(16-20% free, pressure warning, swap +0.15/+0.18/+0.37 GB).")
    if card["deployment"] == "self-hosted infrastructure" and not mac_local:
        caveats.append("Home-lab Strix Halo box (Ryzen AI Max+ 395, 112 GiB GTT) over Tailscale; the bench drove an "
                       "already-running server and never managed it. Weights/quant and drafter differ from the Mac "
                       "MTPLX pack (see name), so this row is never pooled with Mac or cloud rows. Thinking on / "
                       "reasoning medium as on the Mac split row; reasoning observed, effort level not characterised.")
        if any("home-strix-fullctx" in c for c in card["conditions"]):
            caveats.append("Merged row: the capped windows used the Mac row's 192 KiB input-JSON admission cap; the tasks it "
                           "blocked were rerun as a disclosed full-context supplement (byte cap removed, native "
                           "229,376-token guardrail, everything else frozen). The cap only gated admission and never "
                           "changed a fitted run, so the supplement's runs fill those tasks here.")
        elif any("/ai02-glm" in c for c in card["conditions"]):
            caveats.append("ds4 serves 65,536 context, so admission uses the served-context guardrail "
                           "(65,536 − 16,384 output = 49,152 input tokens); tasks beyond it are unscored (do not fit).")
            caveats.append("Stopped early by user: ~10 tok/s judged impractical (00:31Z, task 16/26; the in-flight "
                           "voice-v5 task is user-stopped and unscored; 10 tasks unrun). Partial row: excluded from "
                           "best-run selection unless its coverage wins.")
            caveats.append("Background activity on ai-02 by its operator during this window: throttled weight download "
                           "17:20:55–19:18:40Z (40 MB/s in) and checksum verification 23:22:46Z–00:15:19Z (80 MB/s "
                           "reads, idle I/O priority); timings in those spans may be affected.")
            caveats.append("5 tasks stopped on local_tool_contract_denied (a tool call outside the declared split "
                           "schema). Response content is not retained, so model vs ds4 tool-parser cause is "
                           "unattributed; these are unscored, not model failures.")
        else:
            caveats.append("Admission: served-context guardrail (context − 16,384 output tokens); budgets otherwise "
                           "match the Mac Inkling split row.")
    if any("/ai02-halogen-fn" in c for c in card["conditions"]):
        caveats.append("Halogen flash-server 0.21.0 on ai-02 (Qwen3.8 Flash-Next v2 checkpoint, MTP drafter r2-ht4 + "
                       "n-gram lookup table, bf16 KV, 8 slots in a 524,288-position pool); run at concurrency 1 with the "
                       "262,144 served-context guardrail and the GPU-idle probe.")
    if any("/ai01-halogen-ink" in c for c in card["conditions"]):
        caveats.append("Halogen 0.20.7-inkling-PREVIEW build on ai-01 (Halogen-converted Inkling-2-Mini, MTP head; "
                       "differs from the Lucebox, Strata and Mac packs); concurrency 1, 262,144 served-context guardrail, "
                       "GPU-idle probe. v1 stopped every task at the first tool call (the preview returns tool-call id "
                       "call_0 in every response; harness compatibility, unscored); v2 reran all 26 on client epoch v23 "
                       "with the disclosed per-response id prefix.")
    if any("/ai02-dsv4-luce" in c for c in card["conditions"]):
        caveats.append("DeepSeek V4 Flash on Lucebox ds4-strix + DSpark (one box, ai-02): context 131,072 (input guardrail "
                       "114,688), temperature 0 sent explicitly to engage DSpark (greedy-intent; not bitwise reproducible on "
                       "this build), approximate sparse prefill, Lucebox force-closes thinking at max_tokens - 4,096, "
                       "2,400 s per-request deadline. Served id 'luce' (row separated by condition).")
        if any("/ai02-dsv4-luce-v1" in c for c in card["conditions"]):
            caveats.append("Disclosed variant: prior reasoning_content was resent in history (frozen default policy), which "
                           "grows the prompt ~13.6K tokens per turn and drove 6 'does not fit' stops; the 12 h window ended "
                           "after 18 of 26 tasks. The primary DeepSeek row drops prior reasoning per vendor guidance. "
                           "Operator copies/download overlapped 19:12:37-19:38:23Z and 03:47:16-03:48:51Z. A first attempt "
                           "(v1) failed in the harness before any request (temperature serialisation); not scored.")
        else:
            caveats.append("Primary row, DISCLOSED PARTIAL: drop prior reasoning_content (DeepSeek API guidance, client v25) "
                           "and a 32,768 output cap (input guardrail 98,304; a 32K hit counts as runaway); Lucebox narrows "
                           "thinking to 28,672. Window v2 (26 tasks) was stopped after 3 tasks by an infra replan "
                           "(user-delegated) and continued as v2s8 on the frozen 8-task subset; the coordinator stopped v2s8 "
                           "after 3 tasks (no pass in its first 2, so it could no longer tie Halogen's 8/8). Tasks cut by those "
                           "stops are unscored (external stop); untried tasks were never run. A first 30 h v2 prepare was "
                           "refused by the 12 h remote-window cap before any request.")
    if any("/sf1214-256k-full" in c for c in card["conditions"]):
        caveats.append("StrixFold TP2 (Shoestring-dev/StrixFold 12e6aaa + a LOCAL lock commit 976e601) serving DeepSeek-V4.1-Flash-1214 "
                       "across ai-01 (rank 1) and ai-02 (rank 0, API) over ONE USB4 cable (40 Gb/s, MTU 1500; StrixFold "
                       "documents -6-7% decode / -14-16% prompt reading vs two cables). Pack: nixlab EXL3 2.91 bpw "
                       "@31507125, NOT StrixFold-verified: nixlab replaced the pinned 307f7d7c with a re-quantized pack "
                       "(w2 3-bit all layers, w1/w3 2-bit L18-24, shared experts 5-bit; same K2 widths, different mix); "
                       "the local lock pins its Hub manifest, 192,499 tensors and K2 histogram, and every file was "
                       "authenticated against it (block MB-SF1214, ruling B). Engram: deepseek-ai 1214 @1589ebaa. "
                       "Userspace: StrixFold's rootless Podman image (ROCm 10.1.0 / HIP 7.16; upstream numbers use "
                       "10.0.0-4) on the stock Ubuntu kernel 7.0.0-44, GTT raised to 124 GiB. CONTEXT 262,144 shared "
                       "by STREAMS=4 (inputs prepared at R=1,048,576), DRAFTS=1, THINKING=1, L2_PREFETCH=1, prompt cache "
                       "8 GiB RAM + 128 GiB disk. Sampling: DeepSeek's T 1.0 / top_p 1.0 plus top_k 56 (StrixFold refuses "
                       "sampling without top_k; 56 is its maximum); unseeded requests are keyed to their prompt. History "
                       "is the frozen default (reasoning resent; the pinned DeepSeek chat template decides what it "
                       "renders). Gates passed first: ~240K retrieval 8/8 with GTT flat at 104.1 GiB per box, greedy and "
                       "seeded repeats identical, tool call + code answer correct. Two non-passes: "
                       "research-serverless-cost-v4 stopped at once on parallel tool calls (local_parallel_tools_denied, "
                       "a frozen client rule); design-alethiometer-gear-mesh hit the 32,768-token output cap (runaway). "
                       "Energy: ai-02 (rank 0) only; ai-01's draw is unmeasured. Stochastic, one run per task.")
    if any("/cloud-v30-" in c for c in card["conditions"]):
        caveats.append("Native epoch v30 control: the same pinned Copilot CLI + MXC route, tasks, budgets and grading as the "
                       "frozen rows, with inference.allowMultipleToolCalls omitted so the CLI default (parallel tool calls) "
                       "applies; earlier epochs pinned it false. One run per latest task (26), not pooled with the frozen "
                       "row. Comparison with the frozen row (same 26 tasks, all its repeats): MBR5-parallel-tools-v30.json.")
    if any("/cloud-v31r5" in c for c in card["conditions"]):
        caveats.append("Image-task epoch v31 (r54/r56): native cloud runs of the 3 image tasks only (airball-connect-previs-v2, "
                       "voxel-ring-occlusion-v3, airball-shared-switch-v4) with the CLI's view_image tool on, harness host Mac "
                       "(safety proofs mbr7-v31r54-mac-safety / mbr7-v31r56-mac-safety, grader r5.3 / r5.6). 2 repeats per task, "
                       "one root per repeat (logical repeatIndex bound in admission.json). switch-v2 slots from r54 are superseded "
                       "by native switch-v4 reruns (coordinator ruling B); the v2 outputs are kept. Not pooled with text-task rows.")
    if any("/byok/" in c for c in card["conditions"]):
        caveats.append("HARNESS: stock Copilot CLI 1.0.115 (the same pinned CLI + MXC native route, mb_action broker, tasks, "
                       "budgets and grading as the cloud native rows), with a BYOK OpenAI-compatible provider pointing at the "
                       "local endpoint: session.create inference.providers [{name mb-local, type openai, wireApi completions, "
                       "baseUrl <endpoint>/v1}] and models [{id, maxPromptTokens 229,376, maxOutputTokens 32,768}], session "
                       "model mb-local/<id>; no API key. The CLI sends its own system prompt, tool schema and history and "
                       "does its own compaction; it sends no reasoning_effort and no top_k (server-side defaults decide them; "
                       "StrixFold uses top_k 20 with its T/top_p). Offline mode with a fresh credential-free state dir; "
                       "egress limited by seatbelt to the endpoint port; every model call reported isByok=true (a non-BYOK "
                       "call ends the attempt). Epoch v30: allowMultipleToolCalls omitted, so the CLI default (parallel "
                       "tool calls) applies; tool requests still reach the broker serially in arrival order and each "
                       "counts as one action. Never pooled with bench-client rows of the same model.")
    if any(c.split("/byok/")[-1].startswith(("v30-glimmer-", "v30-nano-", "v31-nano-")) and "/byok/v31-nano-splitE-vis-img-" not in c
           for c in card["conditions"] if "/byok/" in c):
        caveats.append("Effort: unlike the other BYOK rows, a transparent effort proxy (effort_proxy_v2) sets reasoning_effort "
                       "(and chat_template_kwargs.reasoning_effort) on each chat request, because the CLI sends none; sampling "
                       "is server-side. Glimmer's template turns effort into a 'Reasoning strength' system line (low 8, medium "
                       "32); Crucible renders Nano low/high/max, and medium as high. Text-only runs (no images). Single repeat "
                       "per task; failures panel-attributed, with coordinator resolutions for split panels "
                       "(MBR3-*-byok-v30/v31-resolution.json). Endpoint budgets and truncation check: none truncated.")
    if any("/byok/v31-" in c and "/byok/v31-nano-splitE-" not in c for c in card["conditions"]):
        caveats.append("v31 harness host = Strix ai-02 (mbench uid, Bubblewrap + Landlock mbwrap, per-uid nft egress; safety "
                       "proof mbr7-v31-safety, every calibration identical to the Mac's). Parity rule: pass rates compare across "
                       "harness hosts, timings only within a host (tool calls run ~3x slower on the Strix harness). The model "
                       "was on the same box's iGPU.")
    if any("/byok/v30-glimmer-r9700-medium-n4-colo" in c or "/byok/v30-nano-crucible-high-n4-colo" in c
           for c in card["conditions"]):
        caveats.append("Co-run: Glimmer medium N=4 (R9700) and Nano high N=4 (iGPU) ran concurrently on ai-02 from the Mac "
                       "harness (lane A layout under load); Nano was graded after release (deferred).")
    if any("/byok/v31-nano-splitE-" in c and "/byok/v31-nano-splitE-vis-img-" not in c for c in card["conditions"]):
        caveats.append("Engine condition: Crucible 0.63.0 with the mb-split plugin (config E), split across ai-02's R9700 and "
                       "iGPU; numerically equivalent to stock (same summation order), not byte-identical. Vision on (tower "
                       "weights in iGPU memory); text-only 26. Harness host Strix ai-01 (mbench uid, mbwrap, per-uid nft egress; safety proof "
                       "mbr7-v31r53-safety, grader r5.3); model on ai-02 over a cross-host queue. Parity rule: pass rates "
                       "compare across harness hosts, timings only with Strix (v31) rows. Two "
                       "ungraded attempts were stopped on user decisions (config D; E without vision) and are preserved, unscored.")
    if any("/byok/v31-nano-splitE-vis-img-" in c for c in card["conditions"]):
        caveats.append("Image tasks only (the 3 image packages, 2 repeats each; view_image on, --vision 8). Engine: Crucible 0.63.0 "
                       "+ mb-split config E on ai-02 (R9700 capped at 210 W), vision tower in iGPU memory, high effort via the "
                       "effort proxy; numerically equivalent to stock, not byte-identical. Harness host Mac (cross-host BYOK to "
                       "ai-02 :8772; safety proofs mbr7-v31r54-mac-safety / mbr7-v31r56-mac-safety). Repeats ran in parallel and "
                       "shared the Nano server with the live Clanker endpoint; timings are not compared. switch-v2 slots are "
                       "superseded by switch-v4 reruns. The stock-Crucible control was skipped (coordinator).")
    if any("/byok/v30-glimmer-mac-splash-medium-8task" in c for c in card["conditions"]):
        caveats.append("8-task tuning subset only (not the full 26); a local-laptop row on the Mac's Splash server.")
    if any("/byok/v30-fn-ai01" in c for c in card["conditions"]):
        caveats.append("Flash-Next served by ai-01's standing Halogen 0.21.0 (4 slots x 262,144, 1M pool, MTP drafter), unchanged "
                       "during the run. Disclosed unscored attempts: 10 slots of the first pass ran while the executor Mac slept "
                       "(idle sleep on battery, then lid-closed clamshell sleep) and 1 hit a scratch-directory harness fault; all "
                       "11 were rerun lid-open on AC under caffeinate (continuation root). orchestrate-sl-sim-phase-one's panel: "
                       "gemini-4-neon took the gpt-5.6-sol seat (coordinator-approved) after gpt-5.6-sol twice exhausted its own "
                       "action budget (judge-harness fault). Tune (8/8, exploratory), time split: MBR5-fn-byok.json.")
    if any("/byok/v30-sf1214" in c for c in card["conditions"]):
        caveats.append("StrixFold 1214 served at CONTEXT 1,048,527 / STREAMS 4 (about 256K per agent, matching Flash-Next's "
                       "4 x 256K over a 1M pool; Config 1 shared 262K across 4 streams), same pack/lock/inputs as the "
                       "bench-client row, one USB4 cable at ~9 Gb/s per direction (AMD host-to-host DMA cap without the "
                       "H2H firmware setting; BIOS 3.06). Disclosed unscored attempts: a v29 run stopped by user decision "
                       "for a link triage, a v30 tune stopped for the BIOS update, and a harness fault (node0 container "
                       "started before /dev/dri after reboot). Time split and link telemetry by phase: MBR5-sf1214-byok.json.")
    if any("/twobox-dsv4" in c for c in card["conditions"]):
        caveats.append("DeepSeek V4 Flash TWO-BOX ds4 pipeline (Q4KExperts...Q8Out-chat-v2-imatrix-0731, 153.33 GiB): coordinator "
                       "ai-02 layers 0:21 serves HTTP, worker ai-01 layers 22:output, 32-bit activations over USB4 "
                       "thunderbolt0; ctx 131,072, one session, no DSpark. Frozen 8-task subset only (infra replan, "
                       "~6 h DeepSeek time-box): window capped at 3 h, so 5 of 8 tasks ran and 3 stayed unrun. Client v25 "
                       "drop-reasoning, 32,768 output cap (a 32K hit counts as runaway); temperature not sent (ds4 ignores "
                       "client sampling in thinking mode). Energy here is the coordinator box only; both boxes' power, link "
                       "bytes/errors and RTT are in MBR5-twobox-telemetry.json. Halogen on ai-01 was stopped for the window.")
    if any("/ai02-qwen4-lcpp" in c for c in card["conditions"]):
        caveats.append("Qwen4-35B-A3B (released 2026-12-04, Apache-2.0; MoE 256 experts / ~3.8B active, hybrid GatedDeltaNet + "
                       "sparse attention, 1M native context) unsloth UD-Q4_K_XL GGUF on llama.cpp server-vulkan (b12977), ai-02, "
                       "ONE slot at a served context of 65,536 (input guardrail 49,152), no MTP, T=0 explicit; frozen 8-task "
                       "subset only (llama.cpp baseline for quality vs Flash-Next; infra moved the AI boxes to vLLM next). "
                       "reasoning_effort NOT sent: the Qwen4 template rejects 'medium' (low/high/xhigh only), so the template "
                       "default applies (user: thinking at model default); llama.cpp does not report reasoning tokens. Two "
                       "earlier attempts scored nothing and are disclosed: -a (served id was the GGUF path; zero requests), "
                       "-b (HTTP 400 on reasoning_effort). Operator FP8 download overlapped 18:28:42Z to before 19:00Z "
                       "(network/disk only, MemAvailable 89-95 GiB).")
    if any("/ai02-luce-fn-abl" in c for c in card["conditions"]):
        caveats.append("ABLITERATED Qwen3.8-Flash-Next (user-approved infra test): mrfakename/Qwen3.8-Flash-Next-abliterated-GGUF "
                       "UD-Q4_K_XL (refusal direction removed from attention/linear-attn output projections and shared-expert "
                       "down-proj, strength 1.6; routed experts, embeddings and MTP untouched; author KL 0.068) + stock MTP "
                       "head. Differs from the original Lucebox row in BOTH abliteration and quant build. Lucebox on ai-02, "
                       "1 slot, ctx 131,072, T=0 explicit (MTP engaged), force-close of thinking at max_tokens - 8,192; frozen "
                       "8-task subset only. Over-refusal probe (12 legitimate borderline prompts, heuristic): 0/12 here and "
                       "0/12 on standing Halogen, so it does not separate them; harmful compliance was not tested. Infra "
                       "security sweep of the weights/template/container was clean.")
    if any("/ai01-luce-fn" in c and "/ai02-luce-fn-abl" not in c for c in card["conditions"]):
        caveats.append("Qwen3.8-Flash-Next on Lucebox (runtime comparison vs Halogen; ai-01): UD-Q4_K_XL GGUF (different "
                       "quantisation from Halogen's checkpoint) + MTP drafter, 1 slot, context 131,072 auto-sized by Lucebox "
                       "(input guardrail 114,688), temperature 0 sent explicitly (MTP engaged), Lucebox force-closes thinking "
                       "at max_tokens - 8,192, 2,400 s per-request deadline. Served id 'luce' (row separated by condition).")
    if any("/ai01-v2" in c for c in card["conditions"]):
        caveats.append("Lucebox v2 (persistent 1 Hz power sampler) ran as v2 + disclosed continuations: v2b (7 tasks "
                       "left unrun by a 1 h budget stop; graded under an approved release supplement citing the server "
                       "journal after a /props timeout during a long decode) and v2c (vhs-v2 rerun with the GPU-idle "
                       "probe). Lucebox Inkling is single-stream (max concurrency 1: no paged decode path).")
    if card["model"] in HARNESS_BLOCKED:
        tasks, label = HARNESS_BLOCKED[card["model"]]
        caveats.append(f"{label}: {', '.join(tasks)}. Their 32,768-output reruns (v22c, v24, v26) were stopped by the Local "
                       "AI setup owner guard before or during the first task, and the guard's revision failed offline "
                       "review (no live attempt), so no further Mac window runs. Harness-blocked, not model failures; "
                       "gear-mesh v26 ran 18.7 s and is unscored, vhs-v2 never ran.")
    if any(c.endswith("/v22c") for c in card["conditions"]):
        caveats.append("Includes the v22c supplement: tasks capped at 16,384 output tokens were rerun with a disclosed "
                       "32,768-token output budget (native cap raised by a global live setting and restored; input "
                       "guardrail 212,992); there a cap hit counts as runaway generation (model failure).")
    if card["unscored"]:
        caveats.append(f"{len(card['unscored'])} unscored physical attempt(s) (harness/environment), excluded "
                       "from rates: " + "; ".join(f"{r['task']} ({str(r['noncompletion_reason'])[:60]})"
                                                for r in card["unscored"]))
    caveats.append("Every run is a fresh session; repeats share tasks, so intervals are descriptive.")
    lines += ["", "## Caveats", ""] + [f"- {c}" for c in caveats] + [""]
    return "\n".join(lines)


def matched_metrics(rows, task_list):
    """Per task first, then across the same task list; missing tasks make a figure incomplete, never silent."""
    by_task = defaultdict(list)
    for r in rows:
        by_task[r["task"]].append(r)
    covered = [t for t in task_list if t in by_task]
    mean = lambda values: sum(values) / len(values)
    times = [median(v) for v in ([r["completion_seconds"] for r in by_task[t] if r["resolved"] and
             not r.get("timing_excluded")] for t in covered) if v]
    token_tasks = [t for t in covered if all(r["tokens"]["inputTokens"] is not None and
                                             r["tokens"]["outputTokens"] is not None for r in by_task[t])]
    cost_tasks = {t: mean([r["cost"] for r in by_task[t] if r["cost"] is not None]) for t in task_list
                  if any(r["cost"] is not None for r in by_task.get(t, []))}
    complete = len(cost_tasks) == len(task_list)
    suite = sum(cost_tasks.values())
    passes = sum(mean([r["resolved"] for r in by_task[t]]) for t in cost_tasks)
    suffix = "" if complete else " (incomplete)"
    return {
        "_time": median(times) if times else None, "_complete": complete,
        "_per_pass": suite / passes if cost_tasks and passes else None,
        "time": f"{median(times):.0f}s" if times else "—",
        "tokens": (f"{mean([mean([r['tokens']['inputTokens'] for r in by_task[t]]) for t in token_tasks]):,.0f} / "
                   f"{mean([mean([r['tokens']['outputTokens'] for r in by_task[t]]) for t in token_tasks]):,.0f}")
                  + ("" if len(token_tasks) == len(task_list) else f" ({len(token_tasks)}/{len(task_list)} tasks)")
                  if token_tasks else "unknown",
        "cost": (f"${mean(list(cost_tasks.values())):.3f} ({len(cost_tasks)}/{len(task_list)} tasks{', incomplete' if not complete else ''})"
                 if cost_tasks else "unknown"),
        "suite": f"${suite:.2f}{suffix}" if cost_tasks else "unknown",
        "per_pass": (f"${suite / passes:.3f}{suffix}" if cost_tasks and passes else "—"),
    }


def choose_section(cards, task_list):
    """Generated reading guide: correctness tie set, then the time/cost frontier inside it, then work-type flags."""
    cloud = [c for c in cards if c["deployment"] == "cloud" and c["rows"]]
    if not cloud:
        return []
    stats = {}
    for c in cloud:
        rows = [r for r in c["rows"] if r["task"] in task_list]
        per_task = defaultdict(list)
        for r in rows:
            per_task[r["task"]].append(r["resolved"])
        score = sum(sum(v) / len(v) for v in per_task.values()) / len(per_task)
        successes = sum(r["resolved"] for r in rows)
        stats[c["model"]] = {"card": c, "score": score, "interval": wilson(successes, len(rows)),
                             "metrics": matched_metrics(c["rows"], task_list)}
    best = max(stats.values(), key=lambda s: s["score"])
    tied = [s for s in stats.values() if s["interval"][1] >= best["interval"][0]]
    tied.sort(key=lambda s: -s["score"])

    def beaten(s):
        t, k = s["metrics"]["_time"], s["metrics"]["_per_pass"]
        return t is None or k is None or any(
            o is not s and o["metrics"]["_time"] is not None and o["metrics"]["_per_pass"] is not None and
            o["metrics"]["_time"] <= t and o["metrics"]["_per_pass"] <= k and
            (o["metrics"]["_time"] < t or o["metrics"]["_per_pass"] < k) for o in tied)

    lines = ["## How to choose", "",
             "1. **Spend to get a task done:** read *Cost per verified pass*. It is the full-suite cost (every task "
             "once, failed attempts included) divided by the expected number of passes, so a cheap model that fails "
             "often is charged for its retries.",
             f"2. **Tied on correctness:** models whose 95% Wilson interval on scored attempts over the matched "
             f"tasks overlaps the best model's ({best['card']['name']}, matched {best['score']:.0%}). Differences "
             "inside this set are not statistically distinguishable at this sample size.",
             "3. **Then trade time against cost inside the tie set.** ★ marks the Pareto frontier: no other tied "
             "model is both faster and cheaper per verified pass.", "",
             "| Tied model | Matched score (95% Wilson, attempts) | Matched median verified | Cost per verified pass | "
             "Top failure pattern | Frontier |", "|---|---:|---:|---:|---|---|"]
    for s in tied:
        c, m = s["card"], s["metrics"]
        top = c["failures"].most_common(1)
        lo, hi = s["interval"]
        lines.append(f"| {c['name']} | {s['score']:.0%} ({lo:.0%}–{hi:.0%}) | {m['time']} | {m['per_pass']} | "
                     f"{f'`{top[0][0]}` ×{top[0][1]}' if top else 'none'} | {'' if beaten(s) else '★'} |")
    others = [s["card"]["name"] for s in stats.values() if s not in tied]
    lines += ["", f"Not tied (clearly lower correctness): {', '.join(others) if others else 'none'}. Figures marked "
              "incomplete lack measured cost on some tasks, so the frontier for them is provisional.", ""]
    flags = []
    families = sorted({r["family"] for c in cloud for r in c["rows"]})
    for family in families:
        by = {c["model"]: [r for r in c["rows"] if r["family"] == family] for c in cloud}
        by = {m: rows for m, rows in by.items() if rows}
        if len(by) < 2:
            continue
        rate = {m: sum(r["resolved"] for r in rows) / len(rows) for m, rows in by.items()}
        top_rate = max(rate.values())
        for model, rows in by.items():
            hi = wilson(sum(r["resolved"] for r in rows), len(rows))[1]
            if len(rows) >= 4 and top_rate - rate[model] >= 0.25 and hi < top_rate:
                modes = Counter(mode for r in rows for mode in r["failure_modes"]).most_common(1)
                flags.append(f"- **{NAMES.get(model, model)} on {family}:** {sum(r['resolved'] for r in rows)}/"
                             f"{len(rows)} vs best {top_rate:.0%}" + (f"; mostly `{modes[0][0]}`" if modes else "") +
                             ". Prefer another model for this work type.")
    lines += ["4. **Per-work-type overrides** (cloud; ≥4 attempts, ≥25 points below the best, and the 95% upper "
              "bound below the best rate):", ""] + (flags or ["- none"]) + [""]
    return lines


def anchor_cell(card):
    if not card["anchors"]:
        return "—"
    (rp, rn), (ap, an) = anchor_scores(card["anchors"])
    return f"{rp}/{rn} / {ap}/{an}"


def row_stats(c, task_list):
    per_task = defaultdict(list)
    for r in c["rows"]:
        per_task[r["task"]].append(r["resolved"])
    covered = [t for t in task_list if t in per_task]
    full = sum(sum(per_task[t]) / len(per_task[t]) for t in covered) / len(task_list) if task_list else 0
    m = matched_metrics(c["rows"], task_list)
    energy = [r["energy_joules"] for r in c["rows"] if isinstance(r.get("energy_joules"), (int, float))]
    passes = sum(r["resolved"] for r in c["rows"])
    per_pass = (m["per_pass"] if c["deployment"] == "cloud" else
                f"{sum(energy) / passes / 1000:.0f} kJ/pass" if energy and len(energy) == len(c["rows"]) and passes
                else "n/a (energy not measured)")
    return {"full": full, "covered": len(covered), "time": m["_time"], "per_pass": per_pass,
            "cost": m["_per_pass"], "m": m}


def kind(c):
    model = c["model"]
    if any(model.endswith(mark) for mark in SUPERSEDED_CONDITIONS.values()):
        return "superseded"
    if model.endswith(("-split", "-parallel-v30")) and c["deployment"] == "cloud":
        return "control"
    if model.endswith(("-image-view-v31", "-vis-img-cli-byok-v31-mac")):
        return "image tasks only"
    if model in DEPRIORITIZED:
        return "partial (deprioritized by user)"
    return None


def best_section(cards, task_list):
    groups = defaultdict(list)
    for c in cards:
        groups[base_model(c["model"])].append(c)
    lines = ["## Best run per model", "",
             f"One row per base model: its best usable configuration. Selection: highest **full-set pass rate** over all "
             f"{len(task_list)} current tasks (unrun, unfit and budget-noncompleted tasks count as not passed, so a small "
             "denominator cannot win), then median task time, then cost. Superseded, control and deprioritized rows "
             "are not eligible. Every run is in **All runs** below.", "",
             "| Model | Best configuration | Full-set pass | Matched score (95% Wilson) | Coverage | Median task time | "
             "In / out tok/s (median) | Cached % | Cost or energy per pass | Top failure pattern |",
             "|---|---|---:|---|---|---:|---|---:|---|---|"]
    best = {}
    for base, members in groups.items():
        eligible = [c for c in members if kind(c) is None and c["rows"]]
        if not eligible:
            continue
        stats = {c["model"]: row_stats(c, task_list) for c in eligible}
        winner = sorted(eligible, key=lambda c: (-stats[c["model"]]["full"],
                        stats[c["model"]]["time"] if stats[c["model"]]["time"] is not None else 1e12,
                        stats[c["model"]]["cost"] if stats[c["model"]]["cost"] is not None else 1e12))[0]
        best[base] = winner["model"]
        st = stats[winner["model"]]
        tp = throughput(winner["rows"])
        top = winner["failures"].most_common(1)
        matched = sum(sum(v) / len(v) for v in [[r["resolved"] for r in winner["rows"] if r["task"] == t]
                      for t in task_list] if v) / max(1, st["covered"])
        lines.append(f"| {base} | [{winner['name']}]({winner['model']}.md) | {st['full']:.0%} | {matched:.0%}; raw "
                     f"{ci(winner['successes'], winner['n'])} | {st['covered']}/{len(task_list)} | {st['m']['time']} | "
                     f"{tp['in'].split(' ')[0]} / {tp['out'].split(' ')[0]} | {tp['cached']} | {st['per_pass']} | "
                     f"{f'`{top[0][0]}` ×{top[0][1]}' if top else 'none'} |")
    return lines + [""], best


def vision_task(task):
    """Image-input packages are their own track: text rows had no vision path, so they never enter the text suite."""
    try:
        return "(vision input" in curriculum.meta(task)["title"]
    except (ValueError, FileNotFoundError):  # round-1/2 tasks are not curriculum packages
        return False


def image_section(cards):
    rows = [(c, [r for r in c["rows"] if vision_task(r["task"])]) for c in cards]
    rows = [(c, v) for c, v in rows if v]
    if not rows:
        return []
    tasks = sorted({r["task"] for _, v in rows for r in v})
    lines = ["## Image tasks (vision input)", "",
             "A separate track: these packages give the agent screenshots or rendered frames that the text rows never "
             "had a path to see, so they are not in the text suite above. Every repeat is a fresh session; cells are "
             "passes / scored repeats.", "",
             "| Model | Deployment | " + " | ".join(tasks) + " | Total (95% Wilson) | Failure labels |",
             "|---|---|" + "---:|" * len(tasks) + "---:|---|"]
    for c, v in rows:
        cells = []
        for task in tasks:
            got = [r["resolved"] for r in v if r["task"] == task]
            cells.append(f"{sum(got)}/{len(got)}" if got else "—")
        labels = Counter(m for r in v for m in r.get("failure_modes", []))
        lines.append(f"| [{c['name']}]({c['model']}.md) | {c['deployment']} | " + " | ".join(cells) +
                     f" | {ci(sum(r['resolved'] for r in v), len(v))} | "
                     f"{', '.join(f'`{k}` ×{n}' for k, n in sorted(labels.items())) or 'none'} |")
    return lines + [""]


def overview(cards, value):
    images = image_section(cards)
    cards = [c for c in cards if any(not vision_task(r["task"]) for r in c["rows"]) or not c["rows"]]
    columns = sorted({f for c in cards for f in c["families"]})
    name = lambda m: NAMES.get(m, m) if m else "insufficient evidence"
    task_list = sorted({r["task"] for c in cards if c["deployment"] == "cloud" for r in c["rows"]
                        if not vision_task(r["task"])})
    best_lines, best = best_section(cards, task_list)
    order = []
    for base in dict.fromkeys(base_model(c["model"]) for c in cards):
        order += [c for c in cards if base_model(c["model"]) == base]
    cards = order
    lines = ["# Model overview", "", "Generated from verified ledgers; do not hand-edit. Cloud and local are never "
             "pooled in one cell. " + COST_NOTE, ""] + best_lines + choose_section(cards, task_list) + [
             "## All runs", "",
             "Every row and condition, grouped by base model. ★ marks the row chosen above; superseded, control and "
             "deprioritized rows are marked. Throughput is per request, median [p10–p90]; n/a where the runtime does "
             "not report it (cloud APIs report no timings).", "",
             f"**Matched score** = for each of the same {len(task_list)} tasks, the share of that model's scored "
             "repeats that passed, averaged across tasks, so every model is scored on the same task list.", "",
             "Cost, tokens and time are matched the same way: per task first (mean over that model's measured runs), "
             "then across the same tasks. Full-suite cost = running every task once; cost per verified pass = "
             "full-suite cost ÷ expected passes (Σ per-task pass rates).", "",
             "| Model | Deployment | Matched score | Coverage | Not scored | Matched median verified | "
             "Matched tokens in / out per task | Input tok/s | Output tok/s | Cached % | TTFT | "
             "Matched cost per task (coverage) | Full-suite cost | Cost per verified pass | "
             "Raw attempts (95% Wilson) | Raw cost per run | Top failure pattern | Anchors raw / adjusted |",
             "|---|---|---:|---|---|---:|---:|---|---|---:|---:|---|---:|---:|---|---|---|---|"]
    for c in cards:
        top = c["failures"].most_common(1)
        per_task = defaultdict(list)
        for r in c["rows"]:
            per_task[r["task"]].append(r["resolved"])
        covered = [t for t in task_list if t in per_task]
        matched = sum(sum(per_task[t]) / len(per_task[t]) for t in covered) / len(covered) if covered else None
        repeats = sorted({len(per_task[t]) for t in covered})
        span = "—" if not repeats else str(repeats[0]) if len(repeats) == 1 else f"{repeats[0]}–{repeats[-1]}"
        label = "tasks fitted" if c["deployment"] != "cloud" else "tasks"
        full = max((len(v) for v in per_task.values()), default=0)
        # Pending: an excluded harness slot not yet made up by a disclosed rerun on that task.
        # Anchors have their own column; their excluded slots are reported there, not here.
        pending = sum(1 for task, status in c.get("excluded", []) if status != "task-caused" and
                      not task.startswith("anchor-") and len(per_task.get(task, [])) < max(full, 1))
        pending += len({u["task"] for u in c["unscored"] if u["task"] in task_list and u["task"] not in per_task})
        blocked_tasks, blocked_label = HARNESS_BLOCKED.get(c["model"], ((), ""))
        blocked = len([t for t in blocked_tasks if t in task_list and t not in per_task])
        pending -= len({u["task"] for u in c["unscored"] if u["task"] in blocked_tasks and u["task"] not in per_task})
        task_faults = sum(1 for task, status in c.get("excluded", []) if status == "task-caused" and
                          not task.startswith("anchor-"))
        # A user-stopped row is not rerun: its unscored slots are disclosed as such, not as pending work.
        pending_label = ("unscored (stopped early by user)" if c["model"] in USER_STOPPED else "pending rerun")
        not_scored = ", ".join(part for part in (f"{pending} {pending_label}" if pending else "",
            f"{task_faults} excluded: task fault" if task_faults else "",
            f"{blocked} {blocked_label}" if blocked else "") if part) or "—"
        m = matched_metrics(c["rows"], task_list)
        tp = throughput(c["rows"])
        mark = ("★ " if best.get(base_model(c["model"])) == c["model"] else "") + (
            f" *({kind(c)})*" if kind(c) else "")
        lines.append(f"| {mark.split(' *')[0]}[{c['name']}]({c['model']}.md){(' *' + mark.split(' *', 1)[1]) if ' *' in mark else ''} | {c['deployment']} | "
                     f"{'—' if matched is None else f'{matched:.0%}'} | {label}: {len(covered)}/{len(task_list)}, "
                     f"repeats: {span} | {not_scored} | {m['time']} | {m['tokens']} | {tp['in']} | {tp['out']} | "
                     f"{tp['cached']} | {tp['ttft']} | {m['cost']} | {m['suite']} | "
                     f"{m['per_pass']} | {ci(c['successes'], c['n']) if c['n'] else '—'} | "
                     f"{cost(c['rows']).split(' (')[0]} | "
                     f"{f'`{top[0][0]}` ×{top[0][1]}' if top else 'none'} | {anchor_cell(c)} |")
    lines += ["", "## Cost reconciliation", "", "Native cost includes uncached input, cache reads and writes, output "
              "and reasoning; it is a list-price equivalent before plan allowances. The estimate uses the dated "
              f"rate snapshot ({PRICES['date']}).", "",
              "| Model | Native $/run | List-price estimate $/run | Difference | Reasoning accounting | Flag (>15%) |",
              "|---|---:|---:|---:|---|---|"]
    for c in cards:
        check = reconcile(c["rows"], c["model"])
        if check:
            n = check["runs"]
            lines.append(f"| {c['name']} | {check['native'] / n:.3f} | {check['estimate'] / n:.3f} | "
                         f"{check['difference']:+.0%} | {'billed at output rate' if check['reasoningSeparate'] else 'inside output'} | "
                         f"{'yes' if check['flag'] else 'no'} |")
    lines += ["", "Raw attempt counts differ because Sonnet and MAI also ran earlier rounds with three repeats, the "
              "newer models started with one screen attempt per task, and harness-fault, task-fault and local "
              "input-admission runs are not scored (shown under Not scored)."]
    lines += ["", "## Pass rate by work type", "", "| Work type | " + " | ".join(c["name"] for c in cards) + " |",
              "|---|" + "---|" * len(cards)]
    for column in columns:
        cells = []
        for c in cards:
            rows = c["families"].get(column, [])
            cells.append(f"{sum(r['resolved'] for r in rows)}/{len(rows)}" if rows else "—")
        lines.append(f"| {column} | " + " | ".join(cells) + " |")
    lines += ["", "## Routing picks (cloud, pooled across conditions)", "",
              "| Work type | Established | Provisional | Most reliable |", "|---|---|---|---|"]
    for column, row in value["pooled_routing"]["recommendations"].items():
        lines.append(f"| {column} | {name(row['fastest_reliable'])} | {name(row['provisional']['target'])} | "
                     f"{name(row['most_reliable'])} |")
    lines += ["", "Established: n≥5, 95% lower bound ≥80%, fastest. Provisional (weaker): n≥6 across ≥2 tasks, "
              "point success ≥90%, lower bound ≥50%, fastest. Every run is a fresh session; selection roles in "
              "admission are disclosed per scorecard.", "", ANCHOR_NOTES, ""] + images
    return "\n".join(lines)


def latest_only(records):
    """Compare models on each task's latest admitted version; superseded versions stay in the matrix."""
    latest = {}
    for r in records:
        base, number = pooled.version(r["task"])
        latest[base] = max(latest.get(base, 0), number)
    kept = [r for r in records if pooled.version(r["task"])[1] == latest[pooled.version(r["task"])[0]]]
    return kept, sorted({r["task"] for r in records} - {r["task"] for r in kept})


def build(records, value, blind=(0, 0)):
    excluded = defaultdict(list)
    for source in value.get("sources", []):
        for prior in source.get("prior_attempts", []):
            if prior.get("closes_scheduled_slot"):
                prior = config_row({**prior, "deployment_class": "local" if prior.get("condition", "").startswith(
                    ("MB-R3/local-laptop", "MB-R3/home-strix")) else "cloud"})
                excluded[prior["model"]].append((prior["task"], prior["status"]))
    records, superseded = latest_only([config_row(r) for r in records])
    by_model = defaultdict(list)
    for r in records:
        by_model[r["model"]].append(r)
    unscored = defaultdict(list)
    for r in value.get("unscored_attempts", []):
        r = config_row(r)
        unscored[r["model"]].append(r)
    order = [m for m in NAMES if m in by_model] + sorted(m for m in by_model if m not in NAMES)
    cards = [{**summarize(m, by_model[m], unscored[m]), "excluded": excluded[m]} for m in order]
    note = ("Latest admitted task versions only; superseded versions excluded here (still in the matrix): "
            + (", ".join(superseded) or "none") + ".")
    return ({c["model"]: scorecard(c, value, blind).replace("\n\n- **Model ID", "\n\n" + note + "\n\n- **Model ID", 1)
             for c in cards}, overview(cards, value).replace(COST_NOTE, COST_NOTE + " " + note, 1)
            + "".join("\n" + part for part in (
                concurrency_section(generate.ROOT / "benchmarks/michael/curriculum"),
                prefill_decode_section(generate.ROOT / "benchmarks/michael/curriculum"),
                prompt_cache_section(generate.ROOT / "benchmarks/michael/curriculum"),
                mac_fit_section(generate.ROOT / "benchmarks/michael/curriculum"),
                twobox_section(generate.ROOT / "benchmarks/michael/curriculum"),
                context_depth_section(generate.ROOT / "benchmarks/michael/curriculum")) if part))


def prefill_decode_section(root):
    """Render the fixed-depth (8K/32K/64K) prefill/decode probe used for runtime comparisons."""
    path = root / "MBR5-prefill-decode-probe.json"
    if not path.is_file():
        return ""
    data = json.loads(path.read_bytes())
    lines = ["## Prefill and decode at fixed depths", "", data["method"] + f" Source: [{path.name}](../curriculum/{path.name}).", "",
             "| Server | Prompt tokens (server) | Retrieval | TTFT | Prefill tok/s | Decode tok/s |", "|---|---:|---|---:|---:|---:|"]
    for server in data["servers"].values():
        for a in server["attempts"]:
            if not a.get("score"):
                lines.append(f"| {server['label']} | target {a['targetTokens']:,} | not scored: {a.get('error') or a.get('skipped')} | n/a | n/a | n/a |")
                continue
            s = a["score"]
            lines.append(f"| {server['label']} | {(a.get('usage') or {}).get('prompt_tokens', 0):,} | {s['correct']}/{s['total']} | "
                         f"{a['ttftSeconds']:.1f}s | {a['prefillTokPerSec']:.0f} | {a['decodeTokPerSec']:.0f} |")
    lines.append("")
    return "\n".join(lines)


def concurrency_section(root):
    """Render the sealed concurrency sweep (frozen 8-task subset; outside the per-model rows)."""
    path = root / "MBR5-concurrency-sweep.json"
    if not path.is_file():
        return ""
    data = json.loads(path.read_bytes())
    fmt = lambda v, f="{:.0f}": f.format(v) if isinstance(v, (int, float)) else "n/a"
    lines = ["## Concurrency", "", "How the same server behaves when several agents share it. " + data["method"] +
             f" Source: [{path.name}](../curriculum/{path.name}).", ""]
    for key, server in data["servers"].items():
        lines += [f"**{server['label']}**", "",
                  "| Agents (N) | Pass (scored) | Unscored | Per-agent context | Level wall | Aggregate out tok/s ¹ | "
                  "Per-agent decode tok/s ² | Mean decoding streams ³ | Stream time: prefill / decode / other / tool-idle ⁴ | "
                  "Median prefill tok/s | Cached % | Min free memory |",
                  "|---:|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
        for l in server["levels"]:
            reasons = "; ".join(f"{r['task']}: {r['stop']}" for r in l["unscoredReasons"]) or "—"
            split = l.get("pctStreamTime") or {}
            split_text = (f"{split['prefill']:.0f}% / {split['decode']:.0f}% / {split['otherInRequest']:.0f}% / "
                          f"{split['toolOrIdle']:.0f}%" if "decode" in split else
                          f"in request {split['inRequest']:.0f}% (split n/a) / tool-idle {split['toolOrIdle']:.0f}%"
                          if split else "n/a")
            lines.append(f"| {l['streams']} | {l['pass']}/{l['pass'] + l['fail']} | {reasons} | "
                         f"{l['perAgentContextCeiling']:,} | {l['wallSeconds']:.0f}s | {fmt(l['aggregateOutputTokPerSec'], '{:.1f}')} | "
                         f"{fmt(l['medianDecodeTokPerSec'], '{:.1f}')} | {fmt(l.get('meanDecodingStreams'), '{:.2f}')} | "
                         f"{split_text} | {fmt(l['medianPrefillTokPerSec'])} | {fmt(l['cachedPercent'], '{:.1f}%')} | "
                         f"{l['minMemAvailableBytes'] / 2**30:.1f} GiB |")
        lines.append("")
    lines += ["¹ Aggregate = total completion tokens of all agents ÷ level wall time (includes prefill, tool runs and "
              "idle streams). ² Per-agent decode = median per-request decode rate while that request is decoding. "
              "³ Mean decoding streams = Σ request decode-seconds ÷ level wall: how many requests were decoding at "
              "once on average; aggregate ≈ decoding streams × per-agent decode, which is why 4 × per-agent decode "
              "≠ aggregate. ⁴ Share of N × wall: prefill and decode from server timings, other = rest of the request, "
              "tool-idle = between requests (tool runs, plus streams idle once the 8-task queue drains, which grows "
              "with N). n/a where the runtime reports no per-request timings.", ""]
    micro = root / "MBR5-decode-microbench.json"
    if micro.is_file():
        data = json.loads(micro.read_bytes())
        lines += ["**Decode-only microbench** (synthetic, hardware ceiling): " + data["method"] +
                  f" Source: [{micro.name}](../curriculum/{micro.name}).", "",
                  "| Server | N | Aggregate decode tok/s | Per-request decode tok/s | Median TTFT |", "|---|---:|---:|---:|---:|"]
        for key, server in data["servers"].items():
            for l in server["levels"]:
                lines.append(f"| {server['label']} | {l['streams']} | {fmt(l.get('aggregateDecodeTokPerSec'), '{:.1f}')} | "
                             f"{fmt(l.get('medianPerRequestDecodeTokPerSec'), '{:.1f}')} | {fmt(l.get('medianTtftSeconds'), '{:.2f}s')} |")
        lines.append("")
    return "\n".join(lines)


def prompt_cache_section(root):
    """Render the SSD prompt-cache test (probe phases, cache-on vs cache-off sweep, disk usage)."""
    path = root / "MBR5-prompt-cache.json"
    if not path.is_file():
        return ""
    data = json.loads(path.read_bytes())
    gb = lambda b: f"{b / 1e9:.1f} GB" if isinstance(b, (int, float)) else "n/a"
    pct = lambda v: f"{v:+.1f}%" if isinstance(v, (int, float)) else "n/a"
    lines = ["## Prompt cache", "", f"Server: {data['server']} {data['method']} Source: [{path.name}](../curriculum/{path.name}).", "",
             "**Cold, warm and restored prompts** (TTFT; prefill tok/s = prompt tokens / TTFT)", "",
             "| Phase | Prompt tokens | Retrieval | TTFT | Prefill tok/s | Decode tok/s | Served from |", "|---|---:|---|---:|---:|---:|---|"]
    for ph in data["phases"]:
        for r in ph["requests"]:
            disk_hit = (r["diskAfter"]["hits"] or 0) - (r["diskBefore"]["hits"] or 0)
            src = (f"disk restore ({gb((r['diskAfter']['restored_bytes'] or 0) - (r['diskBefore']['restored_bytes'] or 0))})"
                   if disk_hit else "RAM prompt cache" if r["ramCacheHitDelta"] else "full prefill")
            lines.append(f"| {ph['phase']} | {r['promptTokens']:,} | {r['score']['correct']}/{r['score']['total']} | "
                         f"{r['ttftSeconds']:.2f}s | {r['prefillTokPerSec']:,.0f} | {r['decodeTokPerSec']:.0f} | {src} |")
    lines += ["", "Phases: " + "; ".join(f"{p['phase']} = {p['label']}" for p in data["phases"]) + ".", "",
              "**Throughput with the cache on vs the cache-off default rows** (frozen 8-task subset)", "",
              "| N | Pass on / off | Level wall on / off | Aggregate out tok/s on / off (Δ) | Per-agent decode on / off (Δ) | "
              "Median prefill on / off (Δ) | Cache growth | Device writes (mean / peak 5 s) |",
              "|---:|---|---|---|---|---|---:|---|"]
    for c in data["sweepComparison"]:
        on, off, d, disk = c["cacheOn"], c["cacheOff"], c["deltaPercent"], c["disk"] or {}
        lines.append(f"| {c['streams']} | {on['pass']}/{on['pass'] + on['fail']} / {off['pass']}/{off['pass'] + off['fail']} | "
                     f"{on['wallSeconds']:.0f}s / {off['wallSeconds']:.0f}s ({pct(d['wallSeconds'])}) | "
                     f"{on['aggregateOutputTokPerSec']:.1f} / {off['aggregateOutputTokPerSec']:.1f} ({pct(d['aggregateOutputTokPerSec'])}) | "
                     f"{on['medianDecodeTokPerSec']:.1f} / {off['medianDecodeTokPerSec']:.1f} ({pct(d['medianDecodeTokPerSec'])}) | "
                     f"{on['medianPrefillTokPerSec']:.0f} / {off['medianPrefillTokPerSec']:.0f} ({pct(d['medianPrefillTokPerSec'])}) | "
                     f"{gb(disk.get('cacheGrowthBytes'))} | {disk.get('meanWriteMBps', 'n/a')} / {disk.get('peak5sWriteMBps', 'n/a')} MB/s |")
    overall = data.get("diskOverall") or {}
    lines += ["", f"Cache disk usage at the end: {gb(overall.get('cacheBytesEnd'))} of the 200 GiB budget after "
              f"{overall.get('seconds', 0) / 3600:.1f} h (device writes {gb(overall.get('deviceBytesWritten'))}, mean "
              f"{overall.get('meanWriteMBps')} MB/s, peak 5 s {overall.get('peak5sWriteMBps')} MB/s; {data['diskSamplesErrors']} "
              "failed samples).",
              "", ("**Flag (>10% throughput change):** " + "; ".join(data["throughputFlags"]) + ". " + data.get("flagNote", ""))
              if data["throughputFlags"] else "No throughput metric moved by more than 10%.", ""]
    return "\n".join(lines)


def mac_fit_section(root):
    """Mac Qwen4 quant search: synthetic fit gates (quick precheck; the bench rows measure real memory)."""
    path = root / "MBR5-mac-qwen4-fit-gates.json"
    if not path.is_file():
        return ""
    data = json.loads(path.read_bytes())
    lines = ["## Mac Qwen4 quant fit gates", "", data["method"] + f" Source: [{path.name}](../curriculum/{path.name}).", "",
             "| Build | Resident core (shard 1) | Context | Gate footprint | phys_footprint peak | Min free | Swap Δ | Gate | Probe prefill / decode tok/s |",
             "|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for g in data["gates"]:
        m, pr = g.get("memory") or {}, (g.get("probe") or [{}])[-1]
        if not m:
            lines.append(f"| {g['build']} | {g['coreGB']:.1f} GB | {g['ctx']:,} | {g.get('note', 'n/a')} | | | | {g.get('result', 'n/a')} | |")
            continue
        lines.append(f"| {g['build']} | {g['coreGB']:.1f} GB | {g['ctx']:,} | {m['footprintGB']:.1f} GB | {m['peakPhysFootprintGB']:.1f} GB | "
                     f"{m['minFreePercent']}% | {m['swapMaxGB'] - m['swapFirstGB']:+.2f} GB | {'pass' if m['fitPass'] else 'over 32 GB'} | "
                     f"{pr.get('prefillTokPerSec') or 0:.0f} / {pr.get('decodeTokPerSec') or 0:.0f} |")
    lines += ["", data["note"], ""]
    return "\n".join(lines)


def twobox_section(root):
    """Render the two-box (pipeline over USB4) telemetry next to the one-box ds4 speed baseline."""
    path = root / "MBR5-twobox-telemetry.json"
    if not path.is_file():
        return ""
    data = json.loads(path.read_bytes())
    lines = ["## Two-box split", "", f"{data['setup']} {data['method']} Speed rows for the split and the one-box ds4 Q2 "
             "baseline are in the microbench and fixed-depth tables above; task outcomes are in the DeepSeek two-box row. "
             f"Source: [{path.name}](../curriculum/{path.name}).", "",
             "| Phase | Box | Wall | Mean / max GPU W | GPU energy | Link rx mean / peak | Link tx peak | RTT p50 / p95 / max | rx errors Δ | Min free memory |",
             "|---|---|---:|---|---:|---|---:|---|---:|---:|"]
    for name, ph in data["phases"].items():
        for box, b in ph["boxes"].items():
            if not b:
                lines.append(f"| {name} | {box} | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
                continue
            r = b["rttMs"]
            lines.append(f"| {name} | {box} | {b['seconds']:.0f}s | {b['meanWatts']:.0f} / {b['maxWatts']:.0f} | "
                         f"{b['energyJoules'] / 1000:.0f} kJ | {b['linkRxMeanMBps']:.1f} / {b['linkRxPeakMBps']:.0f} MB/s | "
                         f"{b['linkTxPeakMBps']:.0f} MB/s | {r['p50']} / {r['p95']} / {r['max']} ms | {b['rxErrorsDelta']} | "
                         f"{b['minMemAvailableGiB']:.0f} GiB |")
        lines.append(f"| {name} | both | | | {ph['bothBoxesEnergyJoules'] / 1000:.0f} kJ | | | | | |")
    lines.append("")
    return "\n".join(lines)


def context_depth_section(root):
    """Render sealed context-depth probes (synthetic, outside the task matrix)."""
    lines = []
    for path in sorted(root.glob("MBR5-context-depth-*.json")):
        data = json.loads(path.read_bytes())
        rows = [a for a in data["attempts"] if a.get("score")]
        if not rows:
            continue
        title = ("## Qwen4 context capacity" if "qwen4" in path.name else
                 "## StrixFold DeepSeek-V4.1-Flash-1214 context depth (1M)" if "sf1214-1m" in path.name else
                 "## StrixFold DeepSeek-V4.1-Flash-1214 context depth (256K)" if "sf1214-256k" in path.name else "## Context depth")
        lines += [title, "",
                  f"Synthetic long-context probe, separate from the task matrix (bench tasks peak near 140K input). "
                  f"Server: {data['server']}. {data['method']} Source: [{path.name}](../curriculum/{path.name}).", "",
                  "| Probe | Prompt tokens (server) | Result | TTFT | Prefill tok/s | Decode tok/s |",
                  "|---|---:|---|---:|---:|---:|"]
        for a in sorted(rows, key=lambda a: (a["kind"], (a.get("usage") or {}).get("prompt_tokens") or 0)):
            score = a["score"]
            result = (f"{score['correct']}/{score['total']}" if "correct" in score else
                      ("exact edit" if score.get("exact") else "wrong edit" if score.get("parsed") else "unparsable"))
            lines.append(f"| {a['kind']} | {(a.get('usage') or {}).get('prompt_tokens', 0):,} | {result} | "
                         f"{a['ttftSeconds']:.0f}s | {a['prefillTokPerSec']:.0f} | {a['decodeTokPerSec']:.0f} |")
        failed = [a for a in data["attempts"] if not a.get("score")]
        if failed:
            lines += ["", "Not scored: " + "; ".join(f"{a['kind']} target {a['targetTokens']:,}: {a.get('error') or a.get('skipped')}"
                                                     for a in failed) + " (" + data.get("failedNote", "prompt over the 1,048,576 "
                      "context; rerun at 989,020 tokens above") + ")."]
        cap = data.get("capacity")
        if cap:
            lines += ["", f"**KV pool capacity** ({cap['perRequestContext']:,} per request; ~{cap['kvGiBPer1MPositions']} GiB per 1M "
                      f"positions; largest pool that starts: {cap['largestPoolPositions']:,} positions). Source: {cap['source']}.", "",
                      "| Pool requested | Result |", "|---:|---|"]
            lines += [f"| {c['poolPositions']:,} | {c['result']} |" for c in cap["attempts"]]
        conc = data.get("concurrentLong")
        if conc:
            lines += ["", f"**{conc['sessions']} concurrent sessions at ~{conc['targetTokens'] // 1024}K** (started together, sharing the "
                      "pool; prefill is serialised, so TTFT grows with queue position):", "",
                      "| Session | Prompt tokens | Retrieval | TTFT | Prefill tok/s | Decode tok/s |", "|---:|---:|---|---:|---:|---:|"]
            for r in sorted(conc["rows"], key=lambda r: r.get("ttftSeconds") or 0):
                lines.append(f"| {r['session']} | {r['promptTokens']:,} | {r['score']['correct']}/{r['score']['total']} | "
                             f"{r['ttftSeconds']:.0f}s | {r['prefillTokPerSec']:.0f} | {r['decodeTokPerSec']:.0f} |")
            lines += ["", "Decode tok/s is per session from first token to the end. Each earlier session decoded while the next "
                      "session's prefill held the GPU, so its rate is low; only the last session decoded alone. Prefill tok/s "
                      "is prompt tokens over TTFT, including the time spent queued."]
        lines.append("")
    return "\n".join(lines)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    records, sources = generate.default_records()
    value = generate.build(records)
    value["pooled_routing"] = pooled.pooled(records)
    value["sources"] = sources
    cards, table = build(records, value, blind_record(generate.ROOT / "benchmarks/michael/curriculum"))
    for model, text in cards.items():
        (HERE / f"{model}.md").write_text(text)
    (HERE / "overview.md").write_text(table)


if __name__ == "__main__":
    main()
