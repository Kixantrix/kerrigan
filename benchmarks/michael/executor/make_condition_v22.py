"""Write the frozen local condition and clearance for an announced window."""
import json, sys, time
start_ms, end_ms, out, ack = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4] == "ack"
condition = {
    "endpoint": "http://127.0.0.1:8000/v1", "model": "mtplx-inkling-2-mini-optimized-quality",
    "limits": {"inputTokens": 212992, "contextTokens": 262144, "outputTokens": 32768}, "outputCap": 32768,
    "requestSeconds": 600, "windowStartMs": start_ms, "windowEndMs": end_ms, "concurrency": 1,
    "grading": "after-window-release", "windowApproved": True, "setupAcknowledged": ack,
    "owningSession": "michael-bench-local-executor-2:f3284f00-0ec2-41ea-8ea3-5c5da68d4c96",
    "requestNamespace": "mbr3-local-v22-ex2", "allowWarning": True, "synthetic": False,
    "exploratoryInputTokensAbove": 131072,
    "runtime": {"server": sys.argv[6] if len(sys.argv) > 6 else "MTPLX (version from fresh readiness)", "hardware": "Apple M5 Max (Mac17,11), 64 GiB unified memory"},
    "residentInfrastructure": [
        {"name": "colima default VM", "kind": "vm", "startedByBenchmark": False,
         "note": "already running; no VM/container starts during inference"},
        {"name": "pa-dev-postgres", "kind": "container", "startedByBenchmark": False,
         "note": "pre-existing user container, idle; not touched"}],
    "energy": "unknown (no privileged power sampling)",
    "sampling": {"reasoning_effort": "medium", "enable_thinking": True}, "toolCallRecovery": False,
    "outputCapDisclosure": "Temporary disclosed 32,768 per-request output condition: the native server cap is raised by a GLOBAL live setting (POST /v1/mtplx/settings max_response_tokens 32768, owned and restored to 16384 by Local AI setup/prep), not a per-request override; every response must report server_max_response_tokens 32768 or the window stops. Input guardrail reduced to 212,992. A 32,768 cap hit counts as runaway generation (model failure).",
    "adapterEpoch": "v22 (v21 + 32,768 output cap; based on df66361 (v18 2dc3429 lineage + native-token-v19 admission replacing the 192 KiB input-JSON cap; postcommitRequired false = stock async comparator)",
    "admissionDisclosure": "Pre-request native-count estimate (first request bytes/2+256; then previous native input x byte growth x 1.1) is a heuristic, not a proven bound; post-response native input > 229,376 is detection and stops; total <= 262,144 and max_tokens 16,384 retained.",
    "releaseScope": "Release proves owner quiescence plus observed /health active 0 at release; it does NOT prove stock async post-commit completion, and is not authenticated exclusivity.",
    "serverConfigLabel": sys.argv[5],
    "inputBound": "native-token-v19", "toolShape": "split-v1",
    "coTenancy": "home-lab remote windows run concurrently on separate machines; their Docker grading is deferred and never overlaps this window",
    "sleepPrevention": "process-scoped caffeinate -i -w <driver pid>, user-approved",
}
json.dump(condition, open(out, "w"), indent=2, sort_keys=True)
