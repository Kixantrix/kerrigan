"""Copilot CLI BYOK -> local endpoint condition (client/native epoch v29): the cloud native route (pinned CLI + MXC,
mb_action broker, same tasks/budgets/grading) with the model served by a local OpenAI-compatible endpoint.

usage: byok_cohort.py ROOT_ALIAS MODEL BASE_URL|- EGRESS|- TASKS_JSON [--defer] [--max-prompt N] [--max-output N] [--vision MAX_IMAGES]
                     [--repeat N] [--repeats K]
--repeat N is the first physical repeat (batch dir repeat-N, default 1); --repeats K runs K repeats N..N+K-1 in one root,
repeat-major (all tasks for repeat N, then N+1) so repeats stay order-balanced. Both default to 1 (unchanged layout).
ROOT_ALIAS under the owned dir; MODEL is the provider's model id; EGRESS is the seatbelt remote (e.g. '*:18080' or
'localhost:8092'); BASE_URL '-' runs the cloud native route (GitHub-routed model). One fresh session per task, sequential, frozen order from TASKS_JSON.
"""
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(os.environ.get("MB_BYOK_REPO", "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/native-conc-v26"))
OWNED = Path(os.environ.get("MB_OWNED", "/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc"))
sys.path.insert(0, str(REPO))
from benchmarks.michael.replay_trial import api, curriculum as native  # noqa: E402
from benchmarks.michael.tasks import curriculum as tasks  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
alias, model, base_url, egress, task_file = args[:5]
defer = "--defer" in sys.argv
opt = lambda name, default: int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default
max_prompt, max_output = opt("--max-prompt", 229376), opt("--max-output", 32768)
vision_images = opt("--vision", 0)
first_repeat, repeat_count = opt("--repeat", 1), opt("--repeats", 1)
if first_repeat < 1 or repeat_count < 1:
    sys.exit("--repeat and --repeats must be >= 1")
repeats = list(range(first_repeat, first_repeat + repeat_count))
# Shared work queue (coordinator, 2026-12-30): N workers each claim the next unclaimed task from an ordered list
# (longest-expected-first from the model's own prior per-task times) instead of pre-split lanes.
queue_file = sys.argv[sys.argv.index("--queue") + 1] if "--queue" in sys.argv else None
# Cross-host queue (2026-12-30): workers on either harness host claim from one queue server (queue_server.py).
queue_url = sys.argv[sys.argv.index("--queue-url") + 1] if "--queue-url" in sys.argv else None
if (queue_file or queue_url) and repeat_count > 1:
    sys.exit("--repeats > 1 is not supported with a shared queue (run one queue per repeat with --repeat N)")
harness_host = os.environ.get("MB_HARNESS_HOST") or os.uname().nodename
root = OWNED / alias
root.mkdir(exist_ok=True)
proof = json.loads((OWNED / os.environ.get("MB_BYOK_SAFETY", "mbr5-v29-byok-safety") / "safety.json").read_bytes())
names = json.loads(Path(task_file).read_text())
log = (root / (f"cohort-{os.environ.get('MB_HARNESS_HOST') or os.uname().nodename}.log" if "--queue-url" in sys.argv else "cohort.log")).open("a")


def say(*a):
    line = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " " + " ".join(str(x) for x in a)
    print(line, file=log, flush=True)
    print(line, flush=True)


def policy(name):
    p = native.round_three_policy(name, active_seconds=10800 if name in tasks.PACKAGES and tasks.meta(name).get("long_horizon") else 3600)
    if "--no-images" in sys.argv:  # v31-image-view control: image modality withheld (no view_image op)
        p.pop("images", None)
    if base_url == "-":  # cloud native row (no BYOK provider), e.g. the v30 parallel-tools anchor rerun
        return p
    p["byok"] = {"baseUrl": base_url, "model": model, "maxPromptTokens": max_prompt, "maxOutputTokens": max_output,
                 "egress": egress}
    if vision_images:  # v31-image-view: declare the endpoint vision-capable (engine's real per-request image limit)
        p["byok"]["vision"] = {"supported_media_types": ["image/png", "image/jpeg"], "max_prompt_images": vision_images,
                               "max_prompt_image_size": 4194304}
    return p


def sleep_asserted():
    """Standing preflight (Dec 17): on macOS the driver must hold an idle-sleep assertion (caffeinate -i) in its own
    process chain; a sleeping executor stalls sessions to timeout (environment abort, never a model result)."""
    if sys.platform != "darwin":
        return True
    import subprocess
    chain, pid = set(), os.getpid()
    while pid > 1:
        chain.add(pid)
        pid = int(subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True).stdout or 1)
    out = subprocess.run(["pmset", "-g", "assertions"], capture_output=True, text=True).stdout
    import re
    # `caffeinate -i <utility>` runs the utility at caffeinate's original pid and keeps a holder process whose parent
    # is that utility; the holder owns the PreventUserIdleSystemSleep assertion.
    holders = {int(m) for m in re.findall(r"pid (\d+)\(caffeinate\): \S+ \S+ PreventUserIdleSystemSleep", out)}
    parent = lambda p: int(subprocess.run(["ps", "-o", "ppid=", "-p", str(p)], capture_output=True, text=True).stdout or 0)
    return any(parent(h) in chain for h in holders)


def power_refusal():
    """Standing preflight (Dec 18): refuse with the lid closed (clamshell sleep cannot be held off) or on battery
    below 50%."""
    if sys.platform != "darwin":
        return None
    import re, subprocess
    lid = subprocess.run(["ioreg", "-r", "-k", "AppleClamshellState", "-d", "4"], capture_output=True, text=True).stdout
    if re.search(r'"AppleClamshellState" = Yes', lid):
        return "lid closed (AppleClamshellState = Yes)"
    batt = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
    level = re.search(r"(\d+)%", batt)
    if "Battery Power" in batt and level and int(level.group(1)) < 50:
        return f"on battery at {level.group(1)}% (< 50%)"
    return None


refusal = power_refusal()
if refusal:
    print("refusing to start:", refusal, file=sys.stderr)
    sys.exit(5)
if not any(sleep_asserted() or time.sleep(1) for _ in range(5)):  # the assertion registers ~1 s after launch
    print("refusing to start: no caffeinate -i idle-sleep assertion in this driver's process chain", file=sys.stderr)
    sys.exit(4)
say("byok cohort start", alias, model, base_url, egress, "tasks", len(names), "defer", defer, "queue", bool(queue_file),
    "queue_url", queue_url, "harness_host", harness_host)
if queue_file:
    schedule = root / "schedule-queue.json"
    if not schedule.exists():
        schedule.write_text(json.dumps({"mode": "shared-queue", "order": json.loads(Path(queue_file).read_text()),
            "basis": os.environ.get("MB_QUEUE_BASIS", "unspecified"), "workers": os.environ.get("MB_QUEUE_WORKERS")}, indent=1))


def claimed():
    import fcntl
    order = json.loads(Path(queue_file).read_text())
    with (root / "queue.lock").open("a+") as lock:
        while True:
            fcntl.flock(lock, fcntl.LOCK_EX)
            claims = (root / "queue.claims").read_text().split() if (root / "queue.claims").exists() else []
            nxt = next((n for n in order if n not in claims), None)
            if nxt:
                with (root / "queue.claims").open("a") as f: f.write(nxt + "\n")
            fcntl.flock(lock, fcntl.LOCK_UN)
            if nxt is None:
                return
            say("claimed", nxt)
            yield nxt
cloud = base_url == "-"
if cloud:  # cloud native layout (publish_cloud_v3): trials/<task>/repeat-N, schedule.json and safety.json at the root
    (root / "schedule.json").write_text(json.dumps([{"task": n, "repeat": r, "models": [model]} for r in repeats for n in names]))
    (root / "safety.json").write_bytes(json.dumps(proof).encode())
def claimed_remote():
    import urllib.request, urllib.parse
    worker = os.environ.get("MB_QUEUE_WORKER", str(os.getpid()))
    while True:
        u = queue_url + "?" + urllib.parse.urlencode({"alias": alias, "host": harness_host, "worker": worker})
        with urllib.request.urlopen(u, timeout=30) as r:
            if r.status == 204:
                return
            nxt = r.read().decode()
        say("claimed", nxt, "from", queue_url, "host", harness_host)
        yield nxt


# Queue claims stay lazy (one claim per finished slot); a fixed list runs repeat-major.
slots = (((first_repeat, n) for n in (claimed_remote() if queue_url else claimed())) if queue_url or queue_file
         else [(r, n) for r in repeats for n in names])
for index, (repeat, name) in enumerate(slots):
    batch = (root / "trials" if cloud else root) / name / f"repeat-{repeat}"
    if (batch / model / "outcome.json").exists() or (batch / model / "deferred-outcome.json").exists():
        say("skip done", name)
        continue
    if (root / "STOP").exists():
        say("stop file; leaving", len(names) - index, "unrun")
        break
    wall, mono = time.time(), time.monotonic()
    try:
        outcome = native.execute(OWNED, batch, name, model, [model], proof, policy=policy(name),
                                 **({"defer": True} if defer else {}))
        say("done", index + 1, name, *(["repeat", repeat] if repeat_count > 1 or first_repeat != 1 else []), outcome.get("status"), outcome.get("nativeStop"), round(outcome.get("elapsedSeconds", 0)),
            outcome.get("counts"))
    except (api.TrialError, FileNotFoundError) as error:
        say("slot-error", name, error)
    # macOS monotonic time stops while the host sleeps: a gap means the executor slept during this slot (lid close
    # or idle sleep). Mark it an environment abort and stop rather than burn the remaining tasks.
    slept = (time.time() - wall) - (time.monotonic() - mono)
    if slept > 60:
        (batch / model / "host-sleep.json").write_text(json.dumps({"hostSleepSeconds": round(slept, 1),
            "status": "environment abort: executor host slept during the slot; unscored; rerun as a disclosed attempt"}))
        say("HOST SLEEP", name, round(slept), "s; stopping cohort,", len(names) - index - 1, "unrun")
        break
say("byok cohort end")
