"""Trusted sequential local window; preparation and grading stay outside the interval.

Executor-2 copy: task list from local_tasks.json; pre-existing non-benchmark containers are
admitted only as explicitly listed, verified-idle resident infrastructure (never started/stopped).
"""
import argparse
from datetime import datetime, timezone
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import subprocess
import time
import urllib.request

from benchmarks.michael.local_transport import local_trial
from benchmarks.michael.matrix import generate
from benchmarks.michael.replay_trial import api, curriculum as native


TASKS = tuple(json.loads((Path(__file__).parent / os.environ.get("MB_LOCAL_TASKS", "local_tasks.json")).read_text()))


def read(path):
    return json.loads(Path(path).read_bytes())


def persist(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with Path(path).open("xb") as output:
        output.write(data)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def task_size(name):
    return generate.size(name)


def size_order(name, sizes):
    row = sizes[name]
    changed = row.get("oracle_lines_changed")
    if changed is None:
        changed = row["oracle_lines_added"] + row["oracle_lines_removed"]
    return ("small", "medium", "large").index(row["tier"]), changed, row["files_to_read"], name


class Trend:
    """Keep the previous boundary across task-owner restarts."""

    def __init__(self):
        self.previous_swap = None
        self.growing = 0

    def observe(self, resources):
        state, swap = resources["memoryPressureState"], resources["swapUsedBytes"]
        if (state not in ("normal", "warning") or type(swap) not in (int, float) or
                not math.isfinite(swap) or swap < 0):
            raise api.TrialError("unknown or critical aggregate pressure")
        change = None if self.previous_swap is None else swap - self.previous_swap
        self.growing = self.growing + 1 if change is not None and change > 0 else 0
        self.previous_swap = swap
        if self.growing >= 2:
            raise api.TrialError("sustained cross-task swap growth")
        return {"swapUsedChangeBytes": change, "consecutiveGrowingBoundaries": self.growing}


def metadata():
    script = ("import {metadataSnapshot} from './benchmarks/michael/local_transport/local_window.mjs';"
              "console.log(JSON.stringify(metadataSnapshot()));")
    result = subprocess.run(["/opt/homebrew/bin/node", "--input-type=module", "-e", script],
                            cwd=api.packages.ROOT, capture_output=True, check=True, timeout=10)
    return json.loads(result.stdout)


def validate_condition(condition):
    script = ("import {readFileSync} from 'node:fs';"
              "import {validateLocalCondition} from './benchmarks/michael/local_transport/local_inference.mjs';"
              "validateLocalCondition(JSON.parse(readFileSync(0,'utf8')));")
    subprocess.run(["/opt/homebrew/bin/node", "--input-type=module", "-e", script],
                   cwd=api.packages.ROOT, input=json.dumps(condition).encode(),
                   capture_output=True, check=True, timeout=5)


def health(condition):
    if condition["endpoint"] != "http://127.0.0.1:8000/v1" or condition.get("synthetic"):
        raise api.TrialError("operational health route denied")
    request = urllib.request.Request("http://127.0.0.1:8000/health", method="GET")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise api.TrialError("health redirect denied before following")

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=2) as response:
        data = response.read(1048577)
        if len(data) > 1048576 or response.status != 200 or response.url != request.full_url:
            raise api.TrialError("health response overflow, status or redirect")
    value = json.loads(data)
    if value.get("ok") is not True or type(value.get("active_requests")) is not int or value["active_requests"] < 0:
        raise api.TrialError("health identity or count ambiguous")
    return {"ok": True, "activeRequests": value["active_requests"]}


def containers():
    """Metadata-only listing of running containers; never starts or stops anything."""
    result = subprocess.run(["/opt/homebrew/bin/docker", "ps", "--format", "{{.Names}}"],
                            capture_output=True, check=True, timeout=10, text=True)
    return sorted(line for line in result.stdout.split() if line)


def power_source():
    result = subprocess.run(["/usr/bin/pmset", "-g", "batt"], capture_output=True, timeout=5, text=True)
    return result.stdout.splitlines()[0].strip() if result.returncode == 0 and result.stdout else "unknown"


def boundary(root, condition, trend, label):
    resources, state = metadata(), health(condition)
    resources["powerSource"] = power_source()
    running = containers()
    resident = sorted(row["name"] for row in condition.get("residentInfrastructure", [])
                      if row.get("kind") == "container")
    row = {"at": stamp(), "atMs": time.time() * 1000, "label": label,
           "resources": resources, "runningContainers": running, **state}
    path = root / "boundaries" / f"{time.time_ns()}.json"
    persist(path, row)
    result = trend.observe(resources)
    persist(path.with_suffix(".trend.json"), result)
    if state["activeRequests"] != 0:
        raise api.TrialError("endpoint is not quiescent; do not cancel another request")
    if running != resident:
        raise api.TrialError("foreign container activity during inference window; stop admissions")
    if resources["memoryPressureState"] == "warning" and condition.get("allowWarning") is not True:
        raise api.TrialError("warning not admitted in frozen condition")
    return row


def prepare(owned, root, condition_path, safety_path, clearance_path):
    if root.exists():
        raise api.TrialError("local window directory already exists")
    if "stop_requested" not in inspect.signature(local_trial.execute).parameters:
        raise api.TrialError("cancellable native slot interface not integrated; offline draft only")
    condition, safety, clearance = map(read, (condition_path, safety_path, clearance_path))
    validate_condition(condition)
    if (condition.get("windowApproved") is not True or condition.get("setupAcknowledged") is not True or
            condition.get("synthetic") or condition.get("endpoint") != "http://127.0.0.1:8000/v1" or
            condition.get("model") not in ("mtplx-inkling-2-mini-optimized-quality", "mtplx-qwen38-27b-optimized-speed",
                                           "mtplx-bonsai-2-27b-optimized-speed") or
            condition.get("concurrency") != 1 or condition.get("grading") != "after-window-release" or
            condition["windowStartMs"] <= time.time() * 1000 or
            not 0 < condition["windowEndMs"] - condition["windowStartMs"] <= 10800000):
        raise api.TrialError("future acknowledged local condition required")
    resident = clearance.get("residentContainers")
    if (clearance.get("cloudStable") is not True or type(clearance.get("runningContainers")) is not int or
            not isinstance(resident, list) or clearance["runningContainers"] != len(resident) or
            any(row.get("ownedByBenchmark") is not False or row.get("idleVerified") is not True
                for row in resident) or
            clearance.get("gradingConversionBuildsQuiescent") is not True or
            clearance.get("residentVmIdleVerified") is not True):
        raise api.TrialError("explicit quiescent cloud and resident-VM clearance required")
    if safety.get("passed") is not True or safety.get("source") != native.sources():
        raise api.TrialError("fresh matching source proof required")
    root.mkdir()
    (root / "boundaries").mkdir()
    persist(root / "condition.json", condition)
    persist(root / "clearance.json", clearance)
    sizes = {name: task_size(name) for name in TASKS}
    ordered = sorted(TASKS, key=lambda name: size_order(name, sizes))
    schedule = [{"task": name, "size": sizes[name], "slot": f"trials/{name}/repeat-1"} for name in ordered]
    persist(root / "schedule.json", schedule)
    persist(root / "controller.json", {
        "sha256": digest(__file__), "source": native.sources(),
        "sizingSourceSha256": digest(generate.__file__),
        "order": "matrix size tier, oracle changed lines, files_to_read, task ID; smallest first",
        "safetySha256": digest(safety_path), "conditionSha256": digest(root / "condition.json"),
        "scheduleSha256": digest(root / "schedule.json"), "clearanceSha256": digest(root / "clearance.json")})
    for relative, expected in {
        **native.sources(), "benchmarks/michael/matrix/generate.py": digest(generate.__file__)
    }.items():
        data = (api.packages.ROOT / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise api.TrialError("source changed during local prefreeze")
        target = root / "source-snapshot" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(data)
    target = root / "source-snapshot/controllers/local_window_controller.py"
    target.parent.mkdir(parents=True)
    with target.open("xb") as output:
        output.write(Path(__file__).read_bytes())
    for row in schedule:
        if time.time() * 1000 >= condition["windowStartMs"]:
            raise api.TrialError("preparation reached start; no inference may start this window")
        local_trial.prepare(owned, root / row["slot"], row["task"], condition, safety)
    persist(root / "prepared.json", {"at": stamp(), "slots": len(schedule)})


def stop_guard(root, condition):
    previous_check, previous_pressure = -math.inf, None

    def check():
        nonlocal previous_check, previous_pressure
        reason = "external-stop-file" if (root / "stop.json").exists() else None
        if not reason and time.monotonic() - previous_check >= 1:
            previous_check = time.monotonic()
            try:
                result = subprocess.run(
                    ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                    capture_output=True, check=True, timeout=2, text=True)
                pressure = {"1": "normal", "2": "warning", "4": "critical"}.get(result.stdout.strip())
                if pressure != previous_pressure:
                    persist(root / "boundaries" / f"pressure-{time.time_ns()}.json",
                            {"at": stamp(), "memoryPressureState": pressure})
                    previous_pressure = pressure
                if pressure not in ("normal", "warning"):
                    reason = "critical-or-unknown-pressure"
                elif pressure == "warning" and condition.get("allowWarning") is not True:
                    reason = "warning-not-admitted"
                elif health(condition)["activeRequests"] > 1:
                    reason = "competing-or-ambiguous-active-requests"
            except (OSError, ValueError, api.TrialError, subprocess.SubprocessError) as error:
                reason = "active-resource-observation-failed:" + str(error)
        if reason and not (root / "stop-observed.json").exists():
            persist(root / "stop-observed.json", {"at": stamp(), "reason": reason})
        return reason

    return check


WINDOW_STOP_WORDS = ("ambiguous", "contention", "resource", "pressure", "window_closed", "metadata",
                     "health", "identity", "native_fit", "native_admission_stop", "admission_cutoff", "postcommit", "local_http", "deadline", "aborted", "external")


def native_admission_stop(local, condition):
    """Empirical conditions: a post-response native-count or ratio breach stops the WINDOW (Local AI setup)."""
    if not str(condition.get("inputBound") or "").startswith("empirical"):
        return False
    started = {e["requestId"]: e for e in local.get("events", []) if e["type"] == "local_request_started"}
    for event in local.get("events", []):
        if event["type"] != "local_request_finished":
            continue
        tokens, size = (event.get("usage") or {}).get("inputTokens"), started.get(event["requestId"], {}).get("inputBytes")
        advisory = condition.get("inputBound") == "empirical-v15"
        if tokens is None or not size or tokens > 172032 or (not advisory and tokens / size > 0.8742 * 1.1):
            return True
    return False


def window_stop(outcome, terminal, local, condition=None):
    """Stop admissions for ownership/resource/request failures; task-local model results continue."""
    reason = str(terminal.get("stopReason") or "")
    return (outcome["quiescent"] is not True or outcome["backendDrained"] is not True or
            native_admission_stop(local, condition or {}) or
            bool(outcome.get("externalStopReason")) or
            any(event["type"] == "local_request_failed" for event in local.get("events", [])) or
            any(word in reason for word in WINDOW_STOP_WORDS))


def admit_tasks(root, condition, schedule, executed, check, execute):
    """The admission loop: one task at a time; any window-level stop ends ALL further task admissions."""
    for row in schedule:
        if (root / "stop.json").exists() or time.time() * 1000 >= condition["windowEndMs"] - 15000:
            break
        if condition.get("lastTaskStartMs") and time.time() * 1000 >= condition["lastTaskStartMs"]:
            persist(root / "task-cutoff.json", {"at": stamp(), "nextTask": row["task"],
                                                 "lastTaskStartMs": condition["lastTaskStartMs"]})
            break
        check("before:" + row["task"])
        outcome = execute(root / row["slot"])
        executed.append(row["task"])
        persist(root / f"executed-{len(executed):02d}.json", {"task": row["task"], "outcome": outcome})
        check("after:" + row["task"])
        terminal = read(root / row["slot"] / condition["model"] / "receipt/terminal.json")
        local = terminal.get("localInference") or {}
        if window_stop(outcome, terminal, local, condition):
            break
    return executed


def run(root):
    condition, controller = read(root / "condition.json"), read(root / "controller.json")
    if (controller["sha256"] != digest(__file__) or controller["source"] != native.sources() or
            controller["sizingSourceSha256"] != digest(generate.__file__) or
            controller["conditionSha256"] != digest(root / "condition.json") or
            controller["scheduleSha256"] != digest(root / "schedule.json") or
            controller["clearanceSha256"] != digest(root / "clearance.json") or
            read(root / "prepared.json")["slots"] != len(TASKS)):
        raise api.TrialError("prepared local window changed")
    if (root / "started.json").exists():
        raise api.TrialError("window already started; no resume or retry")
    if condition.get("postcommitRequired") is True and (
            not (root / "lease-binding.json").exists() or
            read(root / "lease-binding.json").get("conditionSha256") != digest(root / "condition.json")):
        raise api.TrialError("required post-commit window needs a bound accepted lease before run")
    remaining = (condition["windowStartMs"] - time.time() * 1000) / 1000
    if not 0 <= remaining <= 900:
        raise api.TrialError("start must be upcoming within fifteen minutes")
    time.sleep(remaining)
    persist(root / "started.json", {"at": stamp(), "atMs": time.time() * 1000})
    # User-approved, unprivileged, process-scoped idle-sleep assertion for this window only.
    caffeinate = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    persist(root / "caffeinate-start.json", {"at": stamp(), "pid": caffeinate.pid, "driverPid": os.getpid(),
                                            "powerSource": power_source()})
    executed = []
    trend = Trend()
    stop_requested = stop_guard(root, condition)
    try:
        for sample in range(3):
            row = boundary(root, condition, trend, f"baseline-{sample + 1}")
            if sample and row["resources"]["swapUsedBytes"] > initial_swap:
                raise api.TrialError("baseline swap grew; no admission")
            initial_swap = row["resources"]["swapUsedBytes"]
            if sample < 2:
                time.sleep(1)
        admit_tasks(root, condition, read(root / "schedule.json"), executed,
                    lambda label: boundary(root, condition, trend, label),
                    lambda slot: local_trial.execute(slot, stop_requested=stop_requested))
    except (OSError, ValueError, api.TrialError, subprocess.SubprocessError) as error:
        persist(root / "stopped.json", {"at": stamp(), "reason": str(error), "executed": executed})
        raise
    finally:
        persist(root / "execution-ended.json", {"at": stamp(), "executed": executed})
        caffeinate.terminate()
        try:
            caffeinate.wait(timeout=5)
        except subprocess.TimeoutExpired:
            caffeinate.kill()
            caffeinate.wait(timeout=5)
        assertions = subprocess.run(["/usr/bin/pmset", "-g", "assertions"], capture_output=True, timeout=5,
                                    text=True).stdout
        persist(root / "caffeinate-end.json", {"at": stamp(), "pid": caffeinate.pid,
            "returncode": caffeinate.returncode, "assertionReleased": f"pid {caffeinate.pid}(caffeinate)" not in assertions,
            "powerSource": power_source()})
        release(root)
    return read(root / "release.json")


AWAITED = {"awaited_completed_or_documented_skip", "awaited_resource_fault", "awaited_harness_fault"}


def acknowledged_ids(events):
    """Required OWN-await: literal HTTP 200 whose post-commit outcome was positively awaited."""
    return {e["requestId"] for e in events if e.get("type") == "local_request_finished" and
            e.get("httpStatus") == 200 and e.get("postcommitAcknowledgement") in AWAITED}


def admissions_closed(root, schedule):
    """Positive closure: execution-ended.json lists exactly the slots that hold a ledger, in order."""
    if not (root / "execution-ended.json").exists():
        return False, None
    executed = read(root / "execution-ended.json").get("executed")
    if not isinstance(executed, list) or not all(isinstance(t, str) for t in executed):
        return False, None
    ledgers = [row["task"] for row in schedule if (root / row["slot"] / "ledger.jsonl").exists()]
    return ledgers == executed, executed


def release(root):
    condition = read(root / "condition.json")
    if (root / "release.json").exists():
        raise api.TrialError("release already sealed")
    ids, attempts, slots, unknown_completion = [], [], [], []
    proven = True
    for row in read(root / "schedule.json"):
        slot = root / row["slot"]
        if not (slot / "ledger.jsonl").exists():
            continue
        terminal_path = slot / condition["model"] / "receipt/terminal.json"
        outcome_path = slot / condition["model"] / "local-outcome.json"
        if not terminal_path.exists() or not outcome_path.exists():
            proven = False
            slots.append({"task": row["task"], "quiescent": False, "terminal": "missing"})
            continue
        terminal, outcome = read(terminal_path), read(outcome_path)
        local = terminal.get("localInference") or {}
        released = local.get("release") or {}
        events = local.get("events") or []
        own_ids = [event["requestId"] for event in events if event["type"] == "local_request_started"]
        if released.get("ownedRequestsDrained") is True and own_ids != released.get("ownRequestIds"):
            raise api.TrialError("per-owner request and release IDs differ")
        ids.extend(own_ids)
        attempts.extend(event for event in events if event["type"].startswith("local_request_"))
        # Required OWN-await: recompute completion from durable events, never from health idle alone.
        acknowledged = acknowledged_ids(events)
        missing = [i for i in own_ids if i not in acknowledged] if condition.get("postcommitRequired") is True else []
        unknown_completion.extend(missing)
        clean = (outcome["quiescent"] is True and released.get("ownedRequestsDrained") is True and not missing)
        proven = proven and clean
        slots.append({"task": row["task"], "quiescent": clean,
                      "terminalSha256": digest(terminal_path), "outcomeSha256": digest(outcome_path)})
    required = condition.get("postcommitRequired") is True
    closed, executed = admissions_closed(root, read(root / "schedule.json"))
    if required and not closed:
        proven = False
    if len(set(ids)) != len(ids) or any(
            not request_id.startswith("chatcmpl-" + condition["requestNamespace"] + "-") for request_id in ids):
        raise api.TrialError("global request identity collision or namespace mismatch")
    try:
        state = health(condition)
    except (OSError, ValueError, api.TrialError) as error:
        state = {"ok": False, "activeRequests": None, "error": str(error)}
    try:
        resources = metadata()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        resources = {"error": str(error)}
    receipt = {"released": proven and state["activeRequests"] == 0,
               "ownedRequestsDrained": proven and state["activeRequests"] == 0,
               "owningSession": condition["owningSession"], "requestNamespace": condition["requestNamespace"],
               "releasedAtMs": time.time() * 1000, "at": stamp(),
               "endpointIdle": state["activeRequests"] == 0, "ownRequestIds": ids,
               "attempts": attempts, "slots": slots, "finalResources": resources,
               "endpointObservation": state,
               "ownedCompletion": {"required": required, "ownedStarted": len(ids),
                                   "acknowledged": len(ids) - len(unknown_completion),
                                   "unacknowledged": unknown_completion,
                                   "admissionsClosed": closed, "executed": executed},
               "nativeRestoration": ("blocked_unknown_owned_completion"
                                     if unknown_completion or (required and not closed) else
                                     "observed_idle" if proven and state["activeRequests"] == 0 else "unknown"),
               # Unknown owned completion: grading and release stay blocked; restoration is left to Local AI
               # setup and the user (RESTORATION_BLOCKED). No termination or native-seal claim is made here.
               "windowStop": ("harness_fault:owned_completion_unknown"
                              if unknown_completion or (required and not closed) else None),
               "ownershipLimit": "Exact own response correlation plus observed health idle, not authenticated exclusivity.",
               "grading": "deferred until this complete release"}
    persist(root / "release.json", receipt)
    if receipt["released"] is not True:
        raise api.TrialError("release or backend drain remains unproven; no Docker grading")
    return receipt


def supervisor_release(root):
    """Supervisor release.json fields derived only from the sealed controller receipt (never health alone)."""
    receipt = read(root / "release.json")
    owned = receipt.get("ownedCompletion")
    typed = (isinstance(owned, dict) and type(owned.get("required")) is bool and
             type(owned.get("ownedStarted")) is int and type(owned.get("acknowledged")) is int and
             isinstance(owned.get("unacknowledged"), list) and type(owned.get("admissionsClosed")) is bool and
             owned["acknowledged"] + len(owned["unacknowledged"]) == owned["ownedStarted"])
    drained = (typed and receipt.get("released") is True and receipt.get("ownedRequestsDrained") is True and
               receipt.get("nativeRestoration") == "observed_idle" and not owned["unacknowledged"] and
               (owned["admissionsClosed"] or not owned["required"]))
    return {"complete_drain": drained,
            "native_restoration": "released_observed_idle" if drained else "RESTORATION_BLOCKED",
            "blocked_reason": None if drained else "malformed_completion_evidence" if not typed else
            receipt.get("nativeRestoration") or "unknown",
            "termination_authorized": False,
            "owned_completion_unacknowledged": owned["unacknowledged"] if typed else None,
            "controller_release_sha256": digest(root / "release.json")}


PACKET_KIND, PACKET_VERSION = "mb-owned-completion-packet", 1


def bind_lease(root, accepted_lease):
    """Bind the supervisor's accepted lease to this prepared window, once, before run."""
    if (root / "started.json").exists():
        raise api.TrialError("lease must be bound before the window starts")
    binding = {"at": stamp(), "acceptedLeaseSha256": digest(accepted_lease),
               "conditionSha256": digest(root / "condition.json"),
               "servingReceiptSha256": read(root / "condition.json").get("servingReceiptSha256")}
    persist(root / "lease-binding.json", binding)
    return binding


def completion_packet(root, serving_receipt, accepted_lease):
    """Owned-completion evidence for the supervisor's pre-SIGTERM guard, from durable records only.

    Absent evidence is null/UNKNOWN, never 0. Zero admissions is a positively proven branch:
    admissions closed (execution-ended.json) with an empty executed list and no slot ledger, or
    a never-started window (no started.json, no ledger). Counts are null when any admitted slot
    lacks its terminal record.
    """
    condition = read(root / "condition.json")
    controller = read(root / "controller.json")
    problems = []
    bindings = {"servingReceiptSha256": digest(serving_receipt), "acceptedLeaseSha256": digest(accepted_lease),
                "conditionSha256": digest(root / "condition.json"), "scheduleSha256": digest(root / "schedule.json"),
                "controllerJsonSha256": digest(root / "controller.json"), "controllerSha256": controller["sha256"],
                "liveControllerSha256": digest(__file__), "nativeSources": controller["source"],
                "requestNamespace": condition["requestNamespace"], "model": condition["model"],
                "postcommitRequired": condition.get("postcommitRequired") is True}
    if condition.get("servingReceiptSha256") != bindings["servingReceiptSha256"]:
        problems.append("servingReceiptSha256_mismatch")
    lease = read(root / "lease-binding.json") if (root / "lease-binding.json").exists() else {}
    if lease.get("acceptedLeaseSha256") != bindings["acceptedLeaseSha256"]:
        problems.append("acceptedLeaseSha256_mismatch")
    if bindings["controllerSha256"] != bindings["liveControllerSha256"]:
        problems.append("controller_epoch_mismatch")
    if native.sources() != controller["source"]:
        problems.append("native_source_epoch_mismatch")
    started, ended = (root / "started.json").exists(), (root / "execution-ended.json").exists()
    executed = read(root / "execution-ended.json")["executed"] if ended else None
    ledgers, started_ids, completed_ids, failed, missing_terminal = 0, [], set(), 0, []
    for row in read(root / "schedule.json"):
        slot = root / row["slot"]
        if not (slot / "ledger.jsonl").exists():
            continue
        ledgers += 1
        terminal = slot / condition["model"] / "receipt/terminal.json"
        if not terminal.exists():
            missing_terminal.append(row["task"])
            continue
        events = (read(terminal).get("localInference") or {}).get("events", [])
        started_ids += [e["requestId"] for e in events if e["type"] == "local_request_started"]
        completed_ids |= acknowledged_ids(events) if bindings["postcommitRequired"] else \
            {e["requestId"] for e in events if e["type"] == "local_request_finished"}
        failed += sum(e["type"] == "local_request_failed" for e in events)
    closed, _ = admissions_closed(root, read(root / "schedule.json"))
    if ended and not closed:
        problems.append("executed_ledger_mismatch")
    if any(not i.startswith("chatcmpl-" + condition["requestNamespace"] + "-") for i in started_ids) or \
            len(set(started_ids)) != len(started_ids):
        problems.append("request_namespace_or_identity_mismatch")
    zero = not problems and ((not started and ledgers == 0) or (closed and executed == [] and ledgers == 0))
    known = closed and not missing_terminal and not problems
    owned_started = len(started_ids) if known else None
    acknowledged = sum(i in completed_ids for i in started_ids) if known else None
    if zero:
        completion = "zero_admissions_proven"
    elif problems:
        completion = "blocked_binding_mismatch"
    elif not ended:
        completion = "unknown_admissions_open"
    elif not known:
        completion = "unknown_evidence_incomplete"
    elif acknowledged == owned_started:
        completion = "all_owned_acknowledged_http200"
    else:
        completion = "unknown_owned_completion"
    release_path = root / "release.json"
    phase = ("prepared" if not started else "admissions_open" if not ended else
             "admissions_closed" if not release_path.exists() else
             "released" if read(release_path).get("released") is True else "release_blocked")
    packet = {"kind": PACKET_KIND, "version": PACKET_VERSION, "at": stamp(), "atMs": time.time() * 1000,
              "window": root.name, "phase": phase, "bindings": bindings,
              "releaseSha256": digest(release_path) if release_path.exists() else None,
              "admissionsClosed": closed, "zeroAdmissionsProven": zero,
              "admittedSlots": ledgers, "executed": executed,
              "slotsMissingTerminal": missing_terminal,
              "ownedStarted": 0 if zero else owned_started,
              "ownedAcknowledgedHttp200": 0 if zero else acknowledged,
              "ownedUnknown": 0 if zero else (None if owned_started is None else owned_started - acknowledged),
              "ownedFailedEvents": 0 if zero else (failed if known else None),
              "unacknowledgedRequestIds": [] if zero else
              (sorted(i for i in started_ids if i not in completed_ids) if known else None),
              "completion": completion, "bindingProblems": problems,
              "scope": "HTTP 200 acknowledges callable completion (even with a PC fault); HTTP error/timeout/"
                       "invalid is UNKNOWN. Not authenticated exclusivity; nested session_commit undetectable."}
    return packet


def finalize(root):
    receipt, condition = read(root / "release.json"), read(root / "condition.json")
    if receipt["released"] is not True or receipt["ownedRequestsDrained"] is not True:
        raise api.TrialError("complete global release required")
    outcomes = []
    for row in read(root / "schedule.json"):
        slot = root / row["slot"]
        if (slot / condition["model"] / "local-outcome.json").exists():
            outcomes.append(local_trial.finalize(slot, receipt))
    persist(root / "finalized.json", {"at": stamp(), "outcomes": outcomes})
    return outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run", "release", "finalize", "completion-packet", "bind-lease"))
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--owned", type=Path)
    parser.add_argument("--condition", type=Path)
    parser.add_argument("--safety", type=Path)
    parser.add_argument("--clearance", type=Path)
    parser.add_argument("--serving-receipt", type=Path)
    parser.add_argument("--accepted-lease", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        if any(value is None for value in (args.owned, args.condition, args.safety, args.clearance)):
            parser.error("prepare requires owned, condition, safety and clearance")
        prepare(args.owned, args.root, args.condition, args.safety, args.clearance)
    elif args.command == "bind-lease":
        if args.accepted_lease is None:
            parser.error("bind-lease requires accepted-lease")
        print(json.dumps(bind_lease(args.root, args.accepted_lease)))
    elif args.command == "completion-packet":
        if args.serving_receipt is None or args.accepted_lease is None or args.out is None:
            parser.error("completion-packet requires serving-receipt, accepted-lease and out")
        packet = completion_packet(args.root, args.serving_receipt, args.accepted_lease)
        persist(args.out, packet)
        print(json.dumps({"out": str(args.out), "sha256": digest(args.out), "completion": packet["completion"]}))
    else:
        print(json.dumps(globals()[args.command](args.root), sort_keys=True))
