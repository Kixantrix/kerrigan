"""Frozen home-strix condition (remote dedicated box). Budgets match the Mac Inkling split-v1 row (v16).

usage: make_condition_home.py START_MS END_MS OUT HOST PORT MODEL PROBE RUNTIME_LABEL QUANT NAMESPACE [RESPONSE_MODEL]
env: MB_THINKING_TRANSPORT (top-level | top-level+chat_template_kwargs), MB_THINKING_HONORED (true|false|unverified),
     MB_THINKING_DISCLOSURE (required when false)
"""
import json, os, sys
start_ms, end_ms, out, host, port, model, probe, runtime, quant, namespace = sys.argv[1:11]
if model == "luce" and probe != "none":
    # Lucebox /props can stall for >20 s during a long decode (ai01-v2b, 2026-12-01): use the GPU-idle probe only.
    sys.exit("Lucebox windows must use quiescence probe 'none' (GPU idle), not " + probe)
condition = {
    "deployment": "home-strix", "endpoint": f"http://{host}:{int(port)}/v1", "remoteHost": host,
    "quiescenceProbe": probe, "model": model,
    "limits": {"inputTokens": 229376, "contextTokens": 262144, "outputTokens": 16384},
    "requestSeconds": 600, "windowStartMs": int(start_ms), "windowEndMs": int(end_ms), "concurrency": 1,
    "grading": "after-window-release", "windowApproved": True,
    "setupAcknowledged": True,  # coordinator assignment 2026-11-30 (toolu_01QZ2K8oXdQh5NWoPkyiqTaX); no Mac lease applies
    "owningSession": "michael-bench-local-executor-2:home-strix", "requestNamespace": namespace,
    "allowWarning": True, "synthetic": False, "exploratoryInputTokensAbove": 131072,
    "inputBound": "empirical-v15", "sampling": {"enable_thinking": True, "reasoning_effort": "medium"},
    "toolShape": "split-v1", "toolCallRecovery": False,
    "runtimeLabel": runtime, "quantDisclosure": quant,
    "runtime": {"hardware": "AMD Ryzen AI Max+ 395 (Strix Halo), 112 GiB GTT, Ubuntu; reached over Tailscale",
                "server": runtime, "weights": quant,
                "note": "Differs from the Mac MTPLX weights/runtime; never pooled with Mac or cloud rows."},
    "energy": "amdgpu hwmon power over ssh (ops@host), 1 Hz per request; unknown when unavailable, never zero",
    "sleepPrevention": "process-scoped caffeinate -i -w <driver pid> on the client Mac",
    "sshIdentity": os.path.expanduser("~/.ssh/homelab_ed25519"),
    "adapterEpoch": "home-strix (dev, remote endpoint condition on top of v18 2dc3429)",
}
import os
import subprocess
condition["thinkingTransport"] = os.environ.get("MB_THINKING_TRANSPORT", "top-level")
condition["thinkingHonored"] = {"true": True, "false": False}.get(os.environ.get("MB_THINKING_HONORED", "unverified"), "unverified")
if os.environ.get("MB_TEMPERATURE") is not None:
    # Disclosed explicit sampler: e.g. Lucebox DeepSeek DSpark verifies greedily only, so T=0 must be sent to engage it.
    condition["sampling"] = {**condition["sampling"], "temperature": (lambda t: int(t) if t.is_integer() else t)(float(os.environ["MB_TEMPERATURE"]))}  # int when integral: JS canonical JSON writes 0, not 0.0
    condition["samplingDisclosure"] = os.environ.get("MB_TEMPERATURE_DISCLOSURE", "explicit temperature sent")
if os.environ.get("MB_SAMPLING_PROFILE") == "qwen-recommended":
    # Disclosed condition variant (prepared 2026-12-07, run only on the user's decision): Qwen model-card sampling for
    # thinking mode instead of T=0 greedy, which the card warns can cause endless repetition / non-terminating thinking.
    condition["sampling"] = {**condition["sampling"], "temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0,
                             "presence_penalty": 1.5}
    condition["samplingProfile"] = "qwen-recommended"
    condition["samplingDisclosure"] = ("Qwen model-card thinking-mode sampling: temperature 0.6, top_p 0.95, top_k 20, "
                                       "min_p 0, presence_penalty 1.5 (card: 0-2 to curb endless repetition, higher for "
                                       "quantized models); stochastic, so single-run results vary.")
if os.environ.get("MB_SAMPLING_PROFILE") == "qwen-recommended-server-think-penalty":
    # Halogen 0.22.3+: HALOGEN_THINK_PRESENCE_PENALTY applies only when the client sends no presence_penalty, and only
    # inside the thinking block; so the client sends T/top_p/top_k/min_p and leaves the penalty to the server.
    condition["sampling"] = {**condition["sampling"], "temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0}
    condition["samplingProfile"] = "qwen-recommended-server-think-penalty"
    condition["samplingDisclosure"] = ("Qwen thinking-mode sampling sent by the client: temperature 0.6 (coordinator; the "
                                       "Qwen4 card lists 1.0), top_p 0.95, top_k 20, min_p 0; presence penalty 1.5 applied "
                                       "server-side inside the thinking block only (HALOGEN_THINK_PRESENCE_PENALTY=1.5), "
                                       "not sent. Stochastic: single-run results vary.")
if os.environ.get("MB_SAMPLING_PROFILE") == "deepseek-recommended":
    # DeepSeek's recommended sampling for V4.1-Flash (temperature 1.0, top_p 1.0), sent per request; thinking on.
    # StrixFold samples only with top_k 1..56 (no whole-vocabulary nucleus yet), so top_k 56 (its maximum) is sent too.
    condition["sampling"] = {**condition["sampling"], "temperature": 1, "top_p": 1, "top_k": 56}
    condition["samplingProfile"] = "deepseek-recommended"
    condition["samplingDisclosure"] = ("DeepSeek-recommended sampling sent per request: temperature 1.0, top_p 1.0, plus "
                                       "top_k 56 (StrixFold's maximum; it refuses sampling without top_k); an unseeded "
                                       "request's sampler is keyed to its prompt (SEED_RANDOM=0). Stochastic across prompts.")
if os.environ.get("MB_REASONING_EFFORT_OMIT") == "1":
    # Disclosed: the model's chat template rejects the frozen reasoning_effort value (Qwen4: low/high/xhigh only), so
    # reasoning_effort is not sent and the template default applies; enable_thinking stays as frozen.
    condition["sampling"] = {k: v for k, v in condition["sampling"].items() if k != "reasoning_effort"}
    condition["reasoningEffortOmittedDisclosure"] = os.environ["MB_REASONING_EFFORT_DISCLOSURE"]
if os.environ.get("MB_OUTPUT_CAP") == "32768":
    # Disclosed 32K-output rerun of output-capped tasks: per-request max_tokens 32,768 (remote: no MTPLX cap fields);
    # input guardrail shrinks by the same 16,384; a 32,768 cap hit counts as runaway generation (model failure).
    condition["outputCap"] = 32768
    condition["limits"] = {**condition["limits"], "outputTokens": 32768,
                           "inputTokens": condition["limits"]["inputTokens"] - 16384}
if os.environ.get("MB_HISTORY_REASONING"):
    condition["historyReasoning"] = os.environ["MB_HISTORY_REASONING"]  # e.g. drop-reasoning (DeepSeek guidance)
if os.environ.get("MB_TOOL_ID_REWRITE"):
    condition["toolCallIdRewrite"] = os.environ["MB_TOOL_ID_REWRITE"]
if os.environ.get("MB_PROBE_DISCLOSURE"):
    condition["probeDisclosure"] = os.environ["MB_PROBE_DISCLOSURE"]
if os.environ.get("MB_THINKING_DISCLOSURE"):
    condition["thinkingDisclosure"] = os.environ["MB_THINKING_DISCLOSURE"]
if os.environ.get("MB_SERVER_CONTEXT"):
    # Context-limited server: input guardrail = served context - 16,384 output tokens (disclosed).
    condition.update(inputBound="server-context-v20", serverContextTokens=int(os.environ["MB_SERVER_CONTEXT"]))
if os.environ.get("MB_REQUEST_SECONDS"):
    condition["requestSeconds"] = int(os.environ["MB_REQUEST_SECONDS"])  # slow runtimes; disclosed, <= 2400
if os.environ.get("MB_CONTINUE_AFTER_BUDGET", "1") == "1":  # default on (coordinator-approved 2026-12-01)
    # A 1 h task-budget abort waits (<= 300 s) for verified server idle and admissions continue; other faults still stop.
    condition["continueAfterBudgetAbort"] = True
if os.environ.get("MB_SWEEP_STREAMS"):
    # Disclosed separate condition: concurrency sweep level with N parallel agent sessions (never pooled with N=1 rows).
    condition["sweepStreams"] = int(os.environ["MB_SWEEP_STREAMS"])
if os.environ.get("MB_FULLCTX") == "1":
    # Disclosed separate condition: input-JSON byte cap removed; native 229,376-token guardrail governs.
    condition.update(deployment="home-strix-fullctx", inputBound="native-token-v19")
if os.environ.get("MB_MAC_LOCAL_RUNTIME") in ("llama.cpp", "mtplx"):
    # v26: llama.cpp on this Mac (loopback, not the MTPLX port); resources from the local snapshot; energy unknown.
    condition["macLocalRuntime"] = os.environ["MB_MAC_LOCAL_RUNTIME"]
    condition["deployment"] = "home-strix"
    condition["energy"] = "unknown (no privileged power sampling on the Mac)"
    condition["runtime"] = {**condition["runtime"], "hardware": "Apple M5 Max, 64 GB unified memory (this Mac, shared with the bench client; not isolated)"}
# Preflight (user direction 2026-12-07): never run beside another resident model server or (Mac) the bench VM.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mac_preflight
if condition.get("macLocalRuntime") in ("llama.cpp", "mtplx"):
    pre = mac_preflight.preflight(int(port))
    if pre["refusals"]:
        sys.exit("mac preflight refused: " + "; ".join(pre["refusals"]))
    condition["macPreflight"] = pre
elif os.environ.get("MB_SKIP_REMOTE_PREFLIGHT") != "1":
    ps = subprocess.run(["/usr/bin/ssh", "-i", os.path.expanduser("~/.ssh/homelab_ed25519"), "-o", "BatchMode=yes",
                         "-o", "ConnectTimeout=5", f"ops@{host}", "ps -eww -o pid=,args="],
                        capture_output=True, text=True, timeout=30)
    if ps.returncode != 0:
        sys.exit("remote preflight failed: ssh ps unavailable")
    labels = sorted({r.split(": ", 1)[1].split(" (")[0] for r in mac_preflight.violations(ps.stdout, None)
                     if r.startswith("other model server resident: ")})
    if len(labels) > 1:
        sys.exit("remote preflight refused: more than one model-server kind resident: " + ", ".join(labels))
    condition["remotePreflight"] = {"serverKinds": labels}
if len(sys.argv) > 11:
    condition["responseModel"] = sys.argv[11]
open(out, "w").write(json.dumps(condition, indent=2) + "\n")
