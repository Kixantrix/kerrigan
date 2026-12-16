"""Remote home-lab window (home-strix): drive an already-running OpenAI-compatible endpoint on a dedicated box.

The bench never starts, stops or reconfigures the remote server; the Local AI setup lease/restore protocol does
not apply (coordinator, 2026-11-30). Concurrency 1, split-v1, the 22-task Mac Inkling split set, the same budgets,
native usage recorded, Docker grading on the Mac only after release. Any unexpected endpoint, probe or ssh error
stops the whole window (stop-on-ambiguous); unrun tasks stay queued.

Commands: prepare --root R --owned O --condition C --safety S | run --root R | release --root R | finalize --root R
| probe --endpoint URL --remote-host H  (read-only endpoint discovery for the smoke: models, probes, power, memory)
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

import local_window_controller as base
from local_window_controller import api, digest, local_trial, native, persist, read, stamp

NODE = "/opt/homebrew/bin/node"
MAC_SPLIT_SAMPLING = {"enable_thinking": True, "reasoning_effort": "medium"}  # mbr3-local-v16 condition


def node_json(script, payload=None):
    result = subprocess.run([NODE, "--input-type=module", "-e", script], cwd=api.packages.ROOT,
                            input=json.dumps(payload).encode() if payload is not None else None,
                            capture_output=True, timeout=20)
    if result.returncode != 0:
        raise api.TrialError("remote node helper failed: " + result.stderr.decode()[-300:])
    return json.loads(result.stdout or b"null")


def host_allowed(host):
    return node_json("import {remoteHostAllowed} from './benchmarks/michael/local_transport/local_inference.mjs';"
                     f"console.log(JSON.stringify(remoteHostAllowed({json.dumps(host)})));")


def get(condition, route, timeout=5):
    """Bounded, redirect-free GET to the validated remote endpoint (metadata only)."""
    base_url = condition["endpoint"].removesuffix("/v1")
    host = urllib.request.urlparse(base_url).hostname
    mac_local = condition.get("macLocalRuntime") in ("llama.cpp", "mtplx") and host == "127.0.0.1" and         urllib.request.urlparse(base_url).port not in (None, 8000)
    if not (host_allowed(host) or mac_local):
        raise api.TrialError("remote host denied")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise api.TrialError("remote redirect denied")

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(urllib.request.Request(base_url + route, method="GET"), timeout=timeout) as response:
        data = response.read(1048577)
        if len(data) > 1048576 or response.status != 200:
            raise api.TrialError("remote metadata overflow or status")
    return json.loads(data)


def quiescence(condition):
    probe = condition["quiescenceProbe"]
    if probe == "none":
        return {"ok": True, "activeRequests": None, "quiescence": "unobservable"}
    if probe == "props-load":
        load = get(condition, "/props").get("load") or {}
        if type(load.get("slots_busy")) is not int or type(load.get("waiting", 0)) is not int:
            raise api.TrialError("remote props load probe ambiguous")
        return {"ok": True, "activeRequests": load["slots_busy"] + load.get("waiting", 0), "quiescence": "props-load",
                "slots": load.get("slots")}
    if probe == "slots":
        value = get(condition, "/slots")
        if not isinstance(value, list) or not value or any(type(s.get("is_processing")) is not bool for s in value):
            raise api.TrialError("remote slots probe ambiguous")
        return {"ok": True, "activeRequests": sum(s["is_processing"] for s in value), "quiescence": "slots"}
    value = get(condition, "/health")
    if value.get("ok") is not True or type(value.get("active_requests")) is not int or value["active_requests"] < 0:
        raise api.TrialError("remote health identity or count ambiguous")
    return {"ok": True, "activeRequests": value["active_requests"], "quiescence": "health-active"}


def server_metadata(condition):
    if condition.get("macLocalRuntime") in ("llama.cpp", "mtplx") and condition.get("remoteHost") == "127.0.0.1":
        # v26 Mac-local llama.cpp: the client Mac's own snapshot (memory_pressure, swap, processes); energy unknown.
        snap = node_json("import {metadataSnapshot} from './benchmarks/michael/local_transport/local_window.mjs';"
                         "console.log(JSON.stringify(metadataSnapshot()));")
        if snap.get("memoryPressureState") == "critical":
            raise api.TrialError("mac memory pressure critical")
        return {**snap, "memAvailablePercent": snap["memoryPressureFreePercent"], "powerWatts": None,
                "metadataSource": "mac-local"}
    return node_json("import {remoteSnapshot} from './benchmarks/michael/local_transport/local_window.mjs';"
                     f"console.log(JSON.stringify(remoteSnapshot({json.dumps(condition['remoteHost'])}, "
                     f"{json.dumps(condition.get('sshIdentity') or os.path.expanduser('~/.ssh/homelab_ed25519'))})));")


class ServerTrend:
    def __init__(self):
        self.previous, self.growing = None, 0

    def observe(self, server):
        swap = server.get("swapUsedBytes")
        if type(swap) not in (int, float) or swap < 0:
            raise api.TrialError("remote swap metadata unavailable")
        change = None if self.previous is None else swap - self.previous
        self.growing = self.growing + 1 if change is not None and change > 0 else 0
        self.previous = swap
        if self.growing >= 2:
            raise api.TrialError("sustained remote swap growth")
        if not server.get("memAvailablePercent", 0) > 5:
            raise api.TrialError("remote memory resource pressure")
        return {"swapUsedChangeBytes": change, "consecutiveGrowingBoundaries": self.growing}


def boundary(root, condition, trend, label):
    try:
        models = get(condition, "/v1/models")
        state = quiescence(condition)
        server = server_metadata(condition)
    except (OSError, ValueError, urllib.error.URLError, api.TrialError) as error:
        raise api.TrialError(f"remote endpoint/metadata ambiguous at {label}: {error}")
    ids = [m.get("id") for m in models.get("data", [])] if isinstance(models, dict) else []
    row = {"at": stamp(), "atMs": time.time() * 1000, "label": label, "servedModels": ids,
           "server": server, "powerSource": base.power_source(), **state}
    path = root / "boundaries" / f"{time.time_ns()}.json"
    persist(path, row)
    persist(path.with_suffix(".trend.json"), trend.observe(server))
    if condition["model"] not in ids:
        raise api.TrialError("remote model identity ambiguous")
    if state["activeRequests"] is not None and state["activeRequests"] > condition.get("sweepStreams", 1) - 1:
        raise api.TrialError("remote endpoint is not quiescent; do not compete with another request")
    return row


def validate(condition):
    base.validate_condition(condition)
    if (condition.get("deployment") not in ("home-strix", "home-strix-fullctx") or condition.get("synthetic") or
            condition.get("windowApproved") is not True or condition.get("setupAcknowledged") is not True or
            condition.get("toolShape") != "split-v1" or condition.get("concurrency") != 1 or
            condition.get("postcommitRequired") is True or
            condition.get("grading") != "after-window-release" or
            not isinstance(condition.get("runtimeLabel"), str) or not condition["runtimeLabel"] or
            not isinstance(condition.get("quantDisclosure"), str) or not condition["quantDisclosure"]):
        raise api.TrialError("acknowledged home-strix split-v1 condition with runtime/quant disclosure required")
    # Thinking/reasoning must match the Mac Inkling split row exactly (coordinator); whether the runtime honours
    # them is evidence from the smoke (reasoningObserved), disclosed as a condition difference when not.
    sampling = dict(condition.get("sampling") or {})
    # A disclosed explicit temperature (e.g. T=0 to engage Lucebox DeepSeek DSpark) may be added; nothing else changes.
    if "temperature" in sampling and isinstance(condition.get("samplingDisclosure"), str) and condition["samplingDisclosure"]:
        sampling.pop("temperature")
    # A disclosed model-card sampling profile (Qwen thinking mode) may replace greedy decoding.
    if condition.get("samplingProfile") in ("qwen-recommended", "qwen-recommended-server-think-penalty", "deepseek-recommended") and condition.get("samplingDisclosure"):
        for key in ("top_p", "top_k", "min_p", "presence_penalty", "temperature"):
            sampling.pop(key, None)
    # A disclosed omission of reasoning_effort (template rejects the frozen value) leaves the template default.
    if "reasoning_effort" not in sampling and isinstance(condition.get("reasoningEffortOmittedDisclosure"), str)             and condition["reasoningEffortOmittedDisclosure"] and "reasoning_effort" in MAC_SPLIT_SAMPLING:
        sampling["reasoning_effort"] = MAC_SPLIT_SAMPLING["reasoning_effort"]
    if (sampling != MAC_SPLIT_SAMPLING or condition.get("thinkingHonored") not in (True, False, "unverified")
            or (condition["thinkingHonored"] is False and not condition.get("thinkingDisclosure"))
            or not isinstance(condition.get("sshIdentity"), str)):
        raise api.TrialError("Mac-identical thinking settings and an explicit honoured/disclosed state required")


def prepare(owned, root, condition_path, safety_path):
    if root.exists():
        raise api.TrialError("remote window directory already exists")
    condition, safety = read(condition_path), read(safety_path)
    validate(condition)
    if condition["windowStartMs"] <= time.time() * 1000:
        raise api.TrialError("future window start required")
    if safety.get("passed") is not True or safety.get("source") != native.sources():
        raise api.TrialError("fresh matching source proof required")
    root.mkdir()
    (root / "boundaries").mkdir()
    persist(root / "condition.json", condition)
    sizes = {name: base.task_size(name) for name in base.TASKS}
    ordered = sorted(base.TASKS, key=lambda name: base.size_order(name, sizes))
    schedule = [{"task": name, "size": sizes[name], "slot": f"trials/{name}/repeat-1"} for name in ordered]
    persist(root / "schedule.json", schedule)
    persist(root / "controller.json", {
        "sha256": digest(__file__), "baseControllerSha256": digest(base.__file__), "source": native.sources(),
        "order": "matrix size tier, oracle changed lines, files_to_read, task ID; smallest first",
        "safetySha256": digest(safety_path), "conditionSha256": digest(root / "condition.json"),
        "scheduleSha256": digest(root / "schedule.json")})
    for relative, expected in native.sources().items():
        data = (api.packages.ROOT / relative).read_bytes()
        if api.sha(data) != expected:
            raise api.TrialError("source changed during remote prefreeze")
        target = root / "source-snapshot" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    for name in (Path(__file__), Path(base.__file__)):
        target = root / "source-snapshot/controllers" / name.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(name.read_bytes())
    for row in schedule:
        if time.time() * 1000 >= condition["windowStartMs"]:
            raise api.TrialError("preparation reached start; no inference may start this window")
        local_trial.prepare(owned, root / row["slot"], row["task"], condition, safety)
    persist(root / "prepared.json", {"at": stamp(), "slots": len(schedule)})


def stop_guard(root, condition):
    previous = [-1e9]

    def check():
        reason = "external-stop-file" if (root / "stop.json").exists() else None
        if not reason and condition["quiescenceProbe"] != "none" and time.monotonic() - previous[0] >= 5:
            previous[0] = time.monotonic()
            try:
                if quiescence(condition)["activeRequests"] > 1:
                    reason = "competing-or-ambiguous-active-requests"
            except (OSError, ValueError, urllib.error.URLError, api.TrialError) as error:
                reason = "remote-observation-failed:" + str(error)
        if reason and not (root / "stop-observed.json").exists():
            persist(root / "stop-observed.json", {"at": stamp(), "reason": reason})
        return reason

    return check


def budget_abort(outcome, terminal, local):
    """A task hit its frozen active-time budget and the owner aborted its in-flight request: a task outcome, not an
    endpoint fault. Every other failed request or stop reason keeps the window-level stop."""
    failed = [e for e in local.get("events", []) if e["type"] == "local_request_failed"]
    return (terminal.get("stopReason") == "timeout" and terminal.get("partialBudgetExhausted") is True and
            outcome.get("quiescent") is True and not outcome.get("externalStopReason") and
            all(e.get("aborted") is True and e.get("httpStatus") is None for e in failed))


def wait_idle(root, condition, label, seconds=300):
    """Bounded wait for the aborted request to finish server-side: probe active 0 (or, with no probe, GPU busy 0 and
    power < 15 W on three consecutive 1 s samples). Not idle in time -> window stop."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if condition["quiescenceProbe"] != "none":
                idle = quiescence(condition)["activeRequests"] == 0
            else:
                out = subprocess.run([str(Path(__file__).parent / "home_idle_check.sh"), condition["remoteHost"]],
                                     capture_output=True, text=True, timeout=30).stdout.strip()
                idle = out == "idle"
        except (OSError, ValueError, urllib.error.URLError, api.TrialError, subprocess.SubprocessError):
            idle = False
        if idle:
            persist(root / f"idle-after-budget-{label}.json", {"at": stamp(), "waitedSeconds": round(seconds - (deadline - time.time()), 1),
                                                                "basis": condition["quiescenceProbe"] if condition["quiescenceProbe"] != "none" else "gpu-power-idle"})
            return True
        time.sleep(5)
    return False


def admit_tasks_continuing(root, condition, schedule, executed, check, execute):
    """base.admit_tasks, except a task-budget abort waits for verified idle and continues (disclosed in the condition)."""
    for row in schedule:
        if (root / "stop.json").exists() or time.time() * 1000 >= condition["windowEndMs"] - 15000:
            break
        if condition.get("lastTaskStartMs") and time.time() * 1000 >= condition["lastTaskStartMs"]:
            persist(root / "task-cutoff.json", {"at": stamp(), "nextTask": row["task"]})
            break
        check("before:" + row["task"])
        outcome = execute(root / row["slot"])
        executed.append(row["task"])
        persist(root / f"executed-{len(executed):02d}.json", {"task": row["task"], "outcome": outcome})
        check("after:" + row["task"])
        terminal = read(root / row["slot"] / condition["model"] / "receipt/terminal.json")
        local = terminal.get("localInference") or {}
        if base.window_stop(outcome, terminal, local, condition):
            if condition.get("continueAfterBudgetAbort") is True and budget_abort(outcome, terminal, local) and \
                    wait_idle(root, condition, row["task"]):
                continue
            break
    return executed


def run(root):
    condition, controller = read(root / "condition.json"), read(root / "controller.json")
    if (controller["sha256"] != digest(__file__) or controller["baseControllerSha256"] != digest(base.__file__) or
            controller["source"] != native.sources() or
            controller["conditionSha256"] != digest(root / "condition.json") or
            controller["scheduleSha256"] != digest(root / "schedule.json") or
            read(root / "prepared.json")["slots"] != len(read(root / "schedule.json"))):
        raise api.TrialError("prepared remote window changed")
    if (root / "started.json").exists():
        raise api.TrialError("window already started; no resume or retry")
    remaining = (condition["windowStartMs"] - time.time() * 1000) / 1000
    if not 0 <= remaining <= 900:
        raise api.TrialError("start must be upcoming within fifteen minutes")
    time.sleep(remaining)
    persist(root / "started.json", {"at": stamp(), "atMs": time.time() * 1000})
    # Process-scoped idle-sleep assertion on the client Mac for this window only (released below).
    caffeinate = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    executed, trend = [], ServerTrend()
    stop_requested = stop_guard(root, condition)
    try:
        boundary(root, condition, trend, "baseline")
        admit_tasks_continuing(root, condition, read(root / "schedule.json"), executed,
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
        persist(root / "caffeinate-end.json", {"at": stamp(), "pid": caffeinate.pid,
                                               "returncode": caffeinate.returncode})
        release(root)
    return read(root / "release.json")


def release(root):
    """Own-request release: every slot's adapter release drained and positively closed admissions."""
    condition = read(root / "condition.json")
    if (root / "release.json").exists():
        raise api.TrialError("release already sealed")
    schedule = read(root / "schedule.json")
    closed, executed = base.admissions_closed(root, schedule)
    ids, attempts, slots, proven = [], [], [], closed
    for row in schedule:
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
        own = [e["requestId"] for e in local.get("events", []) if e["type"] == "local_request_started"]
        ids.extend(own)
        attempts.extend(e for e in local.get("events", []) if e["type"].startswith("local_request_"))
        clean = outcome["quiescent"] is True and released.get("ownedRequestsDrained") is True
        proven = proven and clean
        slots.append({"task": row["task"], "quiescent": clean, "drainBasis": released.get("drainBasis"),
                      "terminalSha256": digest(terminal_path), "outcomeSha256": digest(outcome_path)})
    if len(set(ids)) != len(ids) or any(not i.startswith("chatcmpl-" + condition["requestNamespace"] + "-")
                                        for i in ids):
        raise api.TrialError("request identity collision or namespace mismatch")
    try:
        state = quiescence(condition)
    except (OSError, ValueError, urllib.error.URLError, api.TrialError) as error:
        state = {"ok": False, "activeRequests": None, "error": str(error)}
    idle = state.get("activeRequests") == 0 or (condition["quiescenceProbe"] == "none" and state.get("ok") is True)
    receipt = {"released": proven and idle, "ownedRequestsDrained": proven and idle,
               "owningSession": condition["owningSession"], "requestNamespace": condition["requestNamespace"],
               "releasedAtMs": time.time() * 1000, "at": stamp(), "deployment": condition["deployment"],
               "endpointObservation": state, "admissionsClosed": closed, "executed": executed,
               "ownRequestIds": ids, "attempts": attempts, "slots": slots,
               "drainBasis": "observed idle via " + condition["quiescenceProbe"]
               if condition["quiescenceProbe"] != "none" else "client-concluded owned requests; server unobservable",
               "serverRestoration": "not applicable (bench never manages the remote server)",
               "ownershipLimit": "Dedicated box, concurrency 1 and the frozen probe; not authenticated exclusivity.",
               "grading": "Docker on the client Mac after this release"}
    persist(root / "release.json", receipt)
    if receipt["released"] is not True:
        raise api.TrialError("remote release unproven; no Docker grading")
    return receipt


SAMPLER = ("D=; for d in /sys/class/drm/card*/device; do [ \"$(cat $d/vendor 2>/dev/null)\" = 0x1002 ] && D=$d && break; done; "
           "while :; do echo \"$(date +%s%N) $(cat $D/hwmon/hwmon*/power1_average 2>/dev/null | head -1) "
           "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)\"; sleep 1; done")


def level_sampler(condition, out):
    identity = condition.get("sshIdentity") or os.path.expanduser("~/.ssh/homelab_ed25519")
    known = identity.replace("homelab_ed25519", "known_hosts")
    return subprocess.Popen(["/usr/bin/ssh", "-F", "/dev/null", "-i", identity, "-o", f"UserKnownHostsFile={known}",
                             "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "IdentitiesOnly=yes",
                             f"ops@{condition['remoteHost']}", SAMPLER], stdout=open(out, "wb"), stderr=subprocess.DEVNULL)


def level_energy(path, start_ns, end_ns):
    rows = []
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            rows.append((int(parts[0]), int(parts[1]) / 1e6, int(parts[2]) * 1024))
    inside = [r for r in rows if start_ns <= r[0] <= end_ns]
    if len(inside) < 2:
        return {"energyJoules": None, "samples": len(inside)}
    joules = sum((a[1] + b[1]) / 2 * (b[0] - a[0]) / 1e9 for a, b in zip(inside, inside[1:]))
    return {"energyJoules": joules, "samples": len(inside), "meanWatts": joules / ((inside[-1][0] - inside[0][0]) / 1e9),
            "minMemAvailableBytes": min(r[2] for r in inside), "scope": "remote GPU package power over the level, remote clock"}


def run_parallel(root, streams):
    """One sweep level: N streams take tasks from the frozen schedule; a window-level stop ends new admissions."""
    import concurrent.futures, threading
    condition = read(root / "condition.json")
    if condition.get("sweepStreams") != streams or (root / "started.json").exists():
        raise api.TrialError("sweep level condition mismatch or already started")
    remaining = (condition["windowStartMs"] - time.time() * 1000) / 1000
    if not 0 <= remaining <= 900:
        raise api.TrialError("start must be upcoming within fifteen minutes")
    time.sleep(remaining)
    schedule = read(root / "schedule.json")
    trend, lock, stop, executed = ServerTrend(), threading.Lock(), threading.Event(), []
    stop_requested = stop_guard(root, condition)
    boundary(root, condition, trend, "baseline")
    persist(root / "started.json", {"at": stamp(), "atMs": time.time() * 1000, "streams": streams})
    sampler = level_sampler(condition, root / "level-power.txt")
    caffeinate = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    begin_ns = time.time_ns()
    queue = list(schedule)

    def worker():
        while not stop.is_set():
            with lock:
                if not queue or time.time() * 1000 >= condition["windowEndMs"] - 15000:
                    return
                row = queue.pop(0)
            try:
                with lock:
                    boundary(root, condition, trend, "before:" + row["task"])
                outcome = local_trial.execute(root / row["slot"], stop_requested=stop_requested)
            except (OSError, ValueError, api.TrialError, subprocess.SubprocessError) as error:
                persist(root / f"stream-error-{row['task']}.json", {"at": stamp(), "reason": str(error)})
                stop.set()
                return
            with lock:
                executed.append(row["task"])
                persist(root / f"executed-{len(executed):02d}.json", {"task": row["task"], "outcome": outcome})
            terminal = read(root / row["slot"] / condition["model"] / "receipt/terminal.json")
            if base.window_stop(outcome, terminal, terminal.get("localInference") or {}, condition):
                stop.set()

    try:
        with concurrent.futures.ThreadPoolExecutor(streams) as pool:
            for future in [pool.submit(worker) for _ in range(streams)]:
                future.result()
    finally:
        end_ns = time.time_ns()
        persist(root / "execution-ended.json", {"at": stamp(), "executed": [r["task"] for r in schedule
                                                                            if r["task"] in executed]})
        time.sleep(2)
        sampler.terminate()
        caffeinate.terminate()
        persist(root / "level-energy.json", {**level_energy(root / "level-power.txt", begin_ns, end_ns),
                                             "wallSeconds": (end_ns - begin_ns) / 1e9, "streams": streams})
        release(root)
    return read(root / "release.json")


def probe(endpoint, remote_host):
    """Read-only discovery for the smoke: served models, available probes, ssh metadata and power."""
    condition = {"endpoint": endpoint, "remoteHost": remote_host}
    out = {"at": stamp(), "endpoint": endpoint, "remoteHost": remote_host}
    for key, route in (("models", "/v1/models"), ("slots", "/slots"), ("health", "/health"), ("props", "/props")):
        try:
            value = get(condition, route)
            out[key] = value if key != "props" else {k: value.get(k) for k in ("n_ctx", "default_generation_settings",
                                                                               "total_slots", "build_info") if k in value}
        except Exception as error:  # discovery only: record, never act
            out[key] = {"unavailable": f"{type(error).__name__}: {str(error)[:200]}"}
    try:
        out["server"] = server_metadata(condition)
    except Exception as error:
        out["server"] = {"unavailable": str(error)[:300]}
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run", "release", "finalize", "probe", "run-parallel"))
    parser.add_argument("--streams", type=int)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--owned", type=Path)
    parser.add_argument("--condition", type=Path)
    parser.add_argument("--safety", type=Path)
    parser.add_argument("--endpoint")
    parser.add_argument("--remote-host")
    args = parser.parse_args()
    if args.command == "probe":
        print(json.dumps(probe(args.endpoint, args.remote_host), indent=1, sort_keys=True))
    elif args.command == "run-parallel":
        print(json.dumps(run_parallel(args.root, args.streams), sort_keys=True))
    elif args.command == "prepare":
        prepare(args.owned, args.root, args.condition, args.safety)
    elif args.command == "finalize":
        # Docker grading never overlaps a Mac native window: wait (bounded) while its marker exists.
        marker = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc/mac-window-active.json")
        waited = 0
        while marker.exists() and waited < 8 * 3600:
            time.sleep(60)
            waited += 60
        if marker.exists():
            raise api.TrialError("Mac native window still active; Docker grading deferred")
        print(json.dumps(base.finalize(args.root), sort_keys=True))
    else:
        print(json.dumps(globals()[args.command](args.root), sort_keys=True))
