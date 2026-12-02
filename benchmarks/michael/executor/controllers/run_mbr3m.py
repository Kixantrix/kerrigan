"""MB-R3M: additional cloud models on the admitted latest-version task set (screen, then fill)."""
import json
import sys
from pathlib import Path

REPO = Path("/Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma")
OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
sys.path.insert(0, str(REPO))
from benchmarks.michael.replay_trial import api, curriculum as native  # noqa: E402
from benchmarks.michael.curriculum import admit, live, metrics  # noqa: E402
from benchmarks.michael.tasks import curriculum as tasks  # noqa: E402

HERE = Path(__file__).parent
MODELS = ("claude-opus-5.5", "gpt-6.2-sol", "gpt-6.2-astra", "gemini-4-neon", "gpt-5.6-sol")
FAMILY = {"claude-sonnet-5.5": "anthropic", "mai-code-2": "microsoft", "claude-opus-5.5": "anthropic", "gpt-6.2-sol": "openai", "gpt-6.2-astra": "openai",
          "gemini-4-neon": "google", "gpt-5.6-sol": "openai"}
JUDGES = {"anthropic": (("gpt-5.6-sol", "openai"), ("gemini-4-neon", "google")),
          "openai": (("claude-sonnet-5.5", "anthropic"), ("gemini-4-neon", "google")),
          "google": (("claude-sonnet-5.5", "anthropic"), ("gpt-5.6-sol", "openai")),
          "microsoft": (("claude-sonnet-5.5", "anthropic"), ("gpt-5.6-sol", "openai"))}
TASKS = tuple(json.loads((HERE / "local_tasks.json").read_text()))
PHASES = {"screen": ("mbr3-models-screen-v11", (1,)), "screen12": ("mbr3-models-screen-v12b", (1,)),
          "fill": ("mbr3-models-fill-v13", (2, 3)), "anchors": ("mbr3-anchors-v13", (1, 2, 3)),
          "anchors-exception": ("mbr3-anchors-exception-v13", (1, 2, 3)),
          # Disclosed harness rerun: the v13 fill sealed each task/repeat with the 5-model group first, so the
          # Sonnet/MAI slots sharing that root were refused before inference ("frozen condition cannot be replaced").
          "fill-earlier": ("mbr3-models-fill-earlier-v13b", (2, 3)),
          # Disclosed rerun of the MAI ansible r1 slot aborted by an executor pause for a local maintenance window.
          "anchors-exception-rerun": ("mbr3-anchors-exception-rerun-v13c", (4,)),
          # Disclosed reruns of two qutebrowser slots whose verifier test.sh timed out at 90 s (harness grading fault).
          "anchors-exception-rerun2": ("mbr3-anchors-exception-rerun-v13d", (5,)),
          "round4": ("mbr4-round4-v18", (1, 2, 3)),
          "split-control": ("mbr4-split-control-v19", (1,)),
          # Round-4 continuation on the merged parent (618affc): foal-v3 admission rerun (disclosed abort at the
          # 06:38Z drain), successor re-admissions, then 3 order-balanced repeats x 7 for every admitted package.
          "round4b": ("mbr4-round4b-v19", (1, 2, 3)),
          # Disclosed harness rerun: an executor parent merge (ec21d4b, ~10:16-10:17Z) changed native sources
          # under the running round4b driver for ~1 min; 25 slots were refused before inference and one
          # (serverless-v3 r1 gpt-6.2-sol) failed the post-run source check. Same pinned sources (mbr4b-safety).
          "round4b-rerun": ("mbr4-round4b-rerun-v19b", None),
          # Disclosed rerun of a provider-side failure: foal-v3 r1 gemini-4-neon stopped on
          # native_model_failure:model.call_failure after 902.6 s (unscored, not a model result).
          "round4b-rerun2": ("mbr4-round4b-rerun-v19c", None),
          # Final round-4 attempt for the needs_fix successors (curriculum 5cbafea via parent ec21d4b).
          "round4c": ("mbr4-round4c-v20", (1, 2, 3)),
          # Disclosed continuation after the user-travel stop (2026-11-29 16:43Z): 17 unrun slots plus the
          # harness-interrupted sl-possession-v3 r3 gemini-4-neon slot; fresh proof on a7bea12 sources.
          "round4c-cont": ("mbr4-round4c-cont-v21", None),
          # Round 5 (parent 820dddc): admission, then 3 order-balanced repeats x 7 models for admitted packages.
          "round5": ("mbr5-round5-v22", (1, 2, 3)),
          # element-web + tutanota anchors, unblocked by the Rosetta mbench grading host (proof mbr5-grader-mbench-rosetta).
          "anchors-ewtt": ("mbr5-anchors-ewtt-v22", (1, 2, 3)),
          # Disclosed rerun: serverless-v4 r1 gemini-4-neon stopped on transport_probe_failed after 6.8 s (harness).
          "round5-rerun": ("mbr5-round5-rerun-v22b", None),
          # element-web under the coordinator's public-anchor-as-is exception (3 x 7), plus the disclosed rerun of
          # tutanota r3 claude-opus-5.5 (transport_probe_failed after 6.8 s, harness).
          "anchors-ewtt-b": ("mbr5-anchors-ewtt-b-v22c", (1, 2, 3))}
ANCHORS_EWTT = ("anchor-swepro-element-web", "anchor-swepro-tutanota")
ROUND5 = ("research-serverless-cost-v4", "sl-possession-model-v4", "ga2-palette-conformance-v4",
          "orchestrate-voice-integration-v6")
ROUND4C = ("sl-possession-model-v3", "ga2-palette-conformance-v3", "research-cs-speech-stack-v4")
ROUND4 = ("sl-possession-model", "voxel-tuning-swipe", "ga2-palette-conformance", "plan-pa-wave2-ownership",
          "yv-relevance-instrument-v5", "research-cs-speech-stack-v2", "research-serverless-cost-v3",
          "foal-meadow-regression-review-v3")
ANCHORS = ("anchor-tb-fix-git", "anchor-tb-nginx-request-logging", "anchor-swepro-ansible",
           "anchor-swepro-openlibrary", "anchor-swepro-qutebrowser")

EARLIER = ("claude-sonnet-5.5", "mai-code-2")
ROUND12 = ("validator", "grouping", "status", "selfhost-redeploy-state", "sr-temporal-assay",
           "plan-dashboard-waves-v2", "research-serverless-cost-v2")
DEFER = __import__("os").environ.get("MB_DEFER_GRADING") == "1"
read = lambda path: json.loads(Path(path).read_bytes())


def policy(name):
    return native.round_three_policy(name, active_seconds=10800 if name in tasks.PACKAGES and tasks.meta(name).get("long_horizon") else 3600)


def rotated(index, repeat):
    shift = (index + repeat - 1) % len(MODELS)
    return list(MODELS[shift:] + MODELS[:shift])


def persist(path, value):
    if path.exists():
        assert read(path) == value, f"immutable record differs: {path}"
    else:
        api.grader.persist(path, value)


def anchors(phase="anchors"):
    """Certify (containment proof), admit, then 3 order-balanced repeats for all 7 cloud models."""
    alias, repeats = PHASES[phase]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    source_root = OWNED / __import__("os").environ.get("MB_SAFETY_ROOT", "mbr3-v13-safety")
    proof = {**read(source_root / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    containment = read(source_root / "harbor-containment-proof.json")
    wanted = ANCHORS_EWTT if phase == "anchors-ewtt" else ANCHORS
    assert containment["passed"] and containment["source"] == proof["source"] and set(containment["tasks"]) == set(wanted)
    persist(root / "harbor-containment-proof.json", containment)
    log = (root / "progress.log").open("a")
    admitted = []
    for task in (ANCHORS_EWTT if phase == "anchors-ewtt" else ANCHORS if phase == "anchors" else ("anchor-swepro-ansible",) if phase == "anchors-exception-rerun"
                 else ("anchor-swepro-qutebrowser",) if phase == "anchors-exception-rerun2"
                 else ("anchor-swepro-ansible", "anchor-swepro-qutebrowser")):
        exception = REPO / "benchmarks/michael/curriculum" / f"MBR3-{task}-admission-exception.json"
        if phase not in ("anchors", "anchors-ewtt"):
            # Coordinator exception: reuse the original admission receipt, never re-admit.
            original = OWNED / PHASES["anchors"][0] / "admission" / task / "admission.json"
            value = read(exception)
            import hashlib
            assert value["exception"] == "public-anchor-as-is" and value["admissionReceiptSha256"] == \
                hashlib.sha256(original.read_bytes()).hexdigest()
            persist(root / f"admission-exception-{task}.json", value)
            admitted.append(task)
            print("admission-exception", task, value["exception"], file=log, flush=True)
            continue
        where = root / "admission" / task
        admit.AUDITORS = (("claude-sonnet-5.5", "anthropic"), ("gpt-5.6-sol", "openai"))
        result = read(where / "admission.json") if (where / "admission.json").exists() else live.admission(
            OWNED, where, task, proof, active_seconds=policy(task)["activeSeconds"])
        print("admission", task, json.dumps(result["decision"])[:300], file=log, flush=True)
        if result["decision"]["state"] in ("admitted", "admitted_with_findings"):
            admitted.append(task)
    models = ("claude-sonnet-5.5", "mai-code-2") + MODELS
    schedule = []
    for repeat in repeats:
        for index, task in enumerate(admitted):
            shift = (index + repeat - 1) % len(models)
            schedule.append({"task": task, "repeat": repeat, "models": list(models[shift:] + models[:shift])})
    if phase == "anchors-exception-rerun":
        schedule = [{"task": "anchor-swepro-ansible", "repeat": 4, "models": ["mai-code-2"],
                     "rerunOf": "mbr3-anchors-exception-v13/trials/anchor-swepro-ansible/repeat-1/mai-code-2 (harness-abort)"}]
    if phase == "anchors-exception-rerun2":
        schedule = [{"task": "anchor-swepro-qutebrowser", "repeat": 5, "models": ["claude-opus-5.5", "gpt-6.2-sol"],
                     "rerunOf": "mbr3-anchors-exception-v13 qutebrowser r1 claude-opus-5.5 and r3 gpt-6.2-sol (verifier test.sh 90 s timeout)"}]
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


ROUND4B = ("foal-meadow-regression-review-v3", "sl-possession-model-v2", "ga2-palette-conformance-v2",
           "research-cs-speech-stack-v3")


def round4b():
    alias, repeats = PHASES["round4b"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / __import__("os").environ.get("MB_SAFETY_ROOT", "mbr4b-safety") / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    admitted = [t for t in ROUND4 if (OWNED / PHASES["round4"][0] / "admission" / t / "admission.json").exists() and
                read(OWNED / PHASES["round4"][0] / "admission" / t / "admission.json")["decision"]["state"]
                in ("admitted", "admitted_with_findings")]
    for task in ROUND4B:
        if (root / "pause.json").exists():
            print("paused-at-admission-boundary", task, file=log, flush=True)
            return
        where = root / "admission" / task
        admit.AUDITORS = (("claude-sonnet-5.5", "anthropic"), ("gpt-5.6-sol", "openai"))
        try:
            result = read(where / "admission.json") if (where / "admission.json").exists() else live.admission(
                OWNED, where, task, proof, active_seconds=policy(task)["activeSeconds"])
        except Exception as error:
            print("admission-error", task, error, file=log, flush=True)
            continue
        print("admission", task, json.dumps(result["decision"])[:300], file=log, flush=True)
        if result["decision"]["state"] in ("admitted", "admitted_with_findings"):
            admitted.append(task)
    models = ("claude-sonnet-5.5", "mai-code-2") + MODELS
    schedule = []
    for repeat in repeats:
        for index, task in enumerate(admitted):
            shift = (index + repeat - 1) % len(models)
            schedule.append({"task": task, "repeat": repeat, "models": list(models[shift:] + models[:shift])})
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def round4():
    """Admit round-4 packages (blind solve + two cross-family audits), then 3 order-balanced repeats x 7 models."""
    alias, repeats = PHASES["round4"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / __import__("os").environ.get("MB_SAFETY_ROOT", "mbr4-safety") / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    admitted = []
    for task in ROUND4:
        if (root / "pause.json").exists():
            print("paused-at-admission-boundary", task, file=log, flush=True)
            return
        where = root / "admission" / task
        admit.AUDITORS = (("claude-sonnet-5.5", "anthropic"), ("gpt-5.6-sol", "openai"))
        try:
            result = read(where / "admission.json") if (where / "admission.json").exists() else live.admission(
                OWNED, where, task, proof, active_seconds=policy(task)["activeSeconds"])
        except Exception as error:  # preserve; a failed admission is reported, never retried silently
            print("admission-error", task, error, file=log, flush=True)
            continue
        print("admission", task, json.dumps(result["decision"])[:300], file=log, flush=True)
        if result["decision"]["state"] in ("admitted", "admitted_with_findings"):
            admitted.append(task)
    models = ("claude-sonnet-5.5", "mai-code-2") + MODELS
    schedule = []
    for repeat in repeats:
        for index, task in enumerate(admitted):
            shift = (index + repeat - 1) % len(models)
            schedule.append({"task": task, "repeat": repeat, "models": list(models[shift:] + models[:shift])})
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def round4b_rerun():
    alias, _ = PHASES["round4b-rerun"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / "mbr4b-safety" / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    # Every round4b slot without a recorded outcome (refused during the exposure, or never reached because
    # the driver then crashed on the poisoned plan-pa r2 batch), plus the one post-check-failed slot.
    # Models keep their original relative order; each rerun batch starts fresh in this root.
    source = OWNED / PHASES["round4b"][0]
    schedule = []
    for item in read(source / "schedule.json"):
        batch = source / "trials" / item["task"] / f"repeat-{item['repeat']}"
        missing = [m for m in item["models"] if not (batch / m / "outcome.json").exists() and
                   not (batch / m / "deferred-outcome.json").exists() or
                   (item["task"], item["repeat"], m) == ("research-serverless-cost-v3", 1, "gpt-6.2-sol")]
        if missing:
            schedule.append({"task": item["task"], "repeat": item["repeat"], "models": missing,
                             "rerunOf": source.name})
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def round4c(phase="round4c", packages=ROUND4C, safety="mbr4c-safety"):
    """Admit the final-attempt successors, then 3 order-balanced repeats x 7 models for the admitted ones."""
    alias, repeats = PHASES[phase]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / safety / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    admitted = []
    for task in packages:
        if (root / "pause.json").exists():
            print("paused-at-admission-boundary", task, file=log, flush=True)
            return
        where = root / "admission" / task
        admit.AUDITORS = (("claude-sonnet-5.5", "anthropic"), ("gpt-5.6-sol", "openai"))
        try:
            result = read(where / "admission.json") if (where / "admission.json").exists() else live.admission(
                OWNED, where, task, proof, active_seconds=policy(task)["activeSeconds"])
        except Exception as error:  # preserved and reported, never retried silently
            print("admission-error", task, error, file=log, flush=True)
            continue
        print("admission", task, json.dumps(result["decision"])[:300], file=log, flush=True)
        if result["decision"]["state"] in ("admitted", "admitted_with_findings"):
            admitted.append(task)
    models = ("claude-sonnet-5.5", "mai-code-2") + MODELS
    schedule = [{"task": task, "repeat": repeat,
                 "models": list(models[(index + repeat - 1) % len(models):] + models[:(index + repeat - 1) % len(models)])}
                for repeat in repeats for index, task in enumerate(admitted)]
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def round4c_cont():
    alias, _ = PHASES["round4c-cont"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / "mbr4d-safety" / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    source = OWNED / PHASES["round4c"][0]
    interrupted = {(r["task"], r["repeat"], r["model"]) for r in read(source / "stop-receipt.json")["interrupted"]}
    schedule = []
    for item in read(source / "schedule.json"):
        batch = source / "trials" / item["task"] / f"repeat-{item['repeat']}"
        missing = [m for m in item["models"] if (item["task"], item["repeat"], m) in interrupted or
                   not (batch / m / "outcome.json").exists() and not (batch / m / "deferred-outcome.json").exists()]
        if missing:
            schedule.append({"task": item["task"], "repeat": item["repeat"], "models": missing, "rerunOf": source.name})
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def round5_rerun():
    alias, _ = PHASES["round5-rerun"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / "mbr5-grader-mbench-rosetta" / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    schedule = [{"task": "research-serverless-cost-v4", "repeat": 1, "models": ["gemini-4-neon"],
                 "rerunOf": PHASES["round5"][0]}]
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def anchors_ewtt_b():
    import hashlib
    alias, repeats = PHASES["anchors-ewtt-b"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    source = OWNED / PHASES["anchors-ewtt"][0]
    proof = {**read(OWNED / "mbr5-grader-mbench-rosetta" / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    containment = read(source / "harbor-containment-proof.json")
    assert containment["passed"] and containment["source"] == proof["source"]
    persist(root / "harbor-containment-proof.json", containment)
    log = (root / "progress.log").open("a")
    task = "anchor-swepro-element-web"
    value = read(REPO / "benchmarks/michael/curriculum" / f"MBR3-{task}-admission-exception.json")
    assert value["exception"] == "public-anchor-as-is" and value["admissionReceiptSha256"] == \
        hashlib.sha256((source / "admission" / task / "admission.json").read_bytes()).hexdigest()
    persist(root / f"admission-exception-{task}.json", value)
    print("admission-exception", task, value["exception"], file=log, flush=True)
    models = ("claude-sonnet-5.5", "mai-code-2") + MODELS
    schedule = [{"task": task, "repeat": r, "models": list(models[(r - 1) % 7:] + models[:(r - 1) % 7])} for r in repeats]
    schedule.append({"task": "anchor-swepro-tutanota", "repeat": 4, "models": ["claude-opus-5.5"],
                     "rerunOf": source.name + "/trials/anchor-swepro-tutanota/repeat-3/claude-opus-5.5 (transport_probe_failed, harness)"})
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def round4b_rerun2():
    alias, _ = PHASES["round4b-rerun2"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / "mbr4b-safety" / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    schedule = [{"task": "foal-meadow-regression-review-v3", "repeat": 1, "models": ["gemini-4-neon"],
                 "rerunOf": PHASES["round4b-rerun"][0]}]
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log)


def split_control():
    """Cloud control for the split tool shape: Sonnet and MAI, 22 latest tasks, one repeat."""
    alias, _ = PHASES["split-control"]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = {**read(OWNED / __import__("os").environ.get("MB_SAFETY_ROOT", "mbr4-safety") / "safety.json"), "condition": "MB-R3"}
    assert proof["passed"] and proof["source"] == native.sources()
    persist(root / "safety.json", proof)
    log = (root / "progress.log").open("a")
    schedule = [{"task": name, "repeat": 1, "models": list(EARLIER if index % 2 else reversed(EARLIER)),
                 "toolShape": "split-v1"} for index, name in enumerate(TASKS)]
    persist(root / "schedule.json", schedule)
    run_schedule(root, schedule, proof, log, tool_shape="split-v1")


def run_schedule(root, schedule, proof, log, tool_shape=None):
    for item in schedule:
        name, repeat, order = item["task"], item["repeat"], item["models"]
        batch = root / "trials" / name / f"repeat-{repeat}"
        for model in order:
            if (root / "pause.json").exists():
                print("paused-at-boundary", name, repeat, model, file=log, flush=True)
                return
            run = batch / model
            if (run / "outcome.json").exists() or (run / "deferred-outcome.json").exists():
                continue
            if (batch / (model + ".json")).exists():
                print("spent-unfinished", name, repeat, model, file=log, flush=True)
                continue
            # Chain guard: the native chain check needs the previous model's outcome. A missing one (a refused
            # or poisoned predecessor) is a slot error for this batch, never a crash of the whole cohort.
            index = order.index(model)
            if index and not any((batch / order[index - 1] / f).exists()
                                 for f in ("outcome.json", "deferred-outcome.json")):
                print("slot-error", name, repeat, model, "previous model outcome missing", file=log, flush=True)
                continue
            try:
                outcome = native.execute(OWNED, batch, name, model, order, proof,
                                         policy={**policy(name), **({"toolShape": tool_shape} if tool_shape else {})},
                                         **({"defer": True} if DEFER else {}))
            except (api.TrialError, FileNotFoundError) as error:
                print("slot-error", name, repeat, model, f"{type(error).__name__}: {error}", file=log, flush=True)
                continue
            print("subject", name, repeat, model, outcome["status"], round(outcome["elapsedSeconds"], 1),
                  outcome.get("counts"), file=log, flush=True)
    print("phase-complete", root.name, file=log, flush=True)


def main(phase):
    if phase in ("anchors", "anchors-exception", "anchors-exception-rerun", "anchors-exception-rerun2", "anchors-ewtt"):
        return anchors(phase)
    if phase == "round4":
        return round4()
    if phase == "round4b":
        return round4b()
    if phase == "split-control":
        return split_control()
    if phase == "round4b-rerun":
        return round4b_rerun()
    if phase == "round4b-rerun2":
        return round4b_rerun2()
    if phase == "round4c":
        return round4c()
    if phase == "round4c-cont":
        return round4c_cont()
    if phase == "round5":
        return round4c("round5", ROUND5, "mbr5-safety")
    if phase == "round5-rerun":
        return round5_rerun()
    if phase == "anchors-ewtt-b":
        return anchors_ewtt_b()
    alias, repeats = PHASES[phase]
    root = OWNED / alias
    root.mkdir(exist_ok=True)
    proof = read(OWNED / __import__("os").environ.get("MB_SAFETY_ROOT", "mbr3-models-safety-v11") / "safety.json")
    assert proof["passed"] and proof["source"] == native.sources(), "fresh current-source safety required"
    persist(root / "safety.json", proof)
    schedule = [] if phase == "fill-earlier" else [{"task": name, "repeat": repeat, "models": rotated(index, repeat)}
                for repeat in repeats for index, name in enumerate(TASKS)]
    if phase == "screen12":
        # Remaining screen slots after the v11 driver was stopped at a slot boundary for the v12 epoch.
        done = OWNED / PHASES["screen"][0]
        schedule = [{**item, "models": [m for m in item["models"] if not
                     (done / "trials" / item["task"] / "repeat-1" / m / "outcome.json").exists()]}
                    for item in schedule]
        schedule = [item for item in schedule if item["models"]]
    if phase == "fill-earlier":
        for repeat in (2, 3):
            for index, name in enumerate(ROUND12):
                pair = list(EARLIER if (index + repeat) % 2 else reversed(EARLIER))
                schedule.append({"task": name, "repeat": repeat, "models": pair,
                                 "rerunOf": f"{PHASES['fill'][0]}/trials/{name}/repeat-{repeat} (slot-error, no inference)"})
    if phase == "fill":
        # Sonnet/MAI ran round-1/2 tasks once (older epochs); bring them to 3 under the current epoch.
        for repeat in (2, 3):
            for index, name in enumerate(ROUND12):
                pair = list(EARLIER if (index + repeat) % 2 else reversed(EARLIER))
                schedule.append({"task": name, "repeat": repeat, "models": pair})
        # Disclosed reruns of screen slots that ended in a harness/environment fault.
        adjudicated = {(v["task"], v["model"]) for v in (read(c) for c in
                       (REPO / "benchmarks/michael/curriculum").glob("MBR3-*-task-adjudication.json"))}
        paths = [p for alias in (PHASES["screen"][0], PHASES["screen12"][0])
                 for p in sorted((OWNED / alias).glob("attribution/*/repeat-1/*/attribution.json"))]
        for path in paths:
            if read(path)["cause"] != "model" and (path.parts[-4], path.parts[-2]) not in adjudicated:
                schedule.append({"task": path.parts[-4], "repeat": 4, "models": [path.parts[-2]],
                                 "rerunOf": str(path.relative_to(OWNED))})
    persist(root / "schedule.json", schedule)
    log = (root / "progress.log").open("a")
    for item in schedule:
        name, repeat, order = item["task"], item["repeat"], item["models"]
        batch = root / "trials" / name / f"repeat-{repeat}"
        for model in order:
            run = batch / model
            if (run / "outcome.json").exists():
                outcome = read(run / "outcome.json")
            elif (run / "deferred-outcome.json").exists():
                continue
            elif (batch / (model + ".json")).exists():
                print("spent-unfinished", name, repeat, model, file=log, flush=True)
                continue
            else:
                try:
                    outcome = native.execute(OWNED, batch, name, model, order, proof, policy=policy(name),
                                             **({"defer": True} if DEFER else {}))
                except api.TrialError as error:
                    print("slot-error", name, repeat, model, error, file=log, flush=True)
                    continue
            print("subject", name, repeat, model, outcome["status"], round(outcome["elapsedSeconds"], 1),
                  outcome.get("counts"), file=log, flush=True)
            if outcome["status"] == "awaiting-deferred-verification":
                continue
            if outcome["status"] != "pass":
                where = root / "attribution" / name / f"repeat-{repeat}" / model
                if not (where / "attribution.json").exists():
                    admit.AUDITORS = JUDGES[FAMILY[model]]
                    try:
                        live.attribution(OWNED, where, name, run, proof)
                    except Exception as error:  # preserve the slot; attribution can be resumed
                        print("attribution-error", name, repeat, model, error, file=log, flush=True)
                        continue
                attribution = read(where / "attribution.json")
                print("nonpass", name, repeat, model, attribution["cause"], file=log, flush=True)
    rows = []
    for item in schedule:
        for position, model in enumerate(item["models"]):
            path = root / "trials" / item["task"] / f"repeat-{item['repeat']}" / model / "outcome.json"
            if path.exists():
                outcome = read(path)
                rows.append({"task": item["task"], "repeat": item["repeat"], "model": model, "order": position,
                             "resolved": outcome["status"] == "pass", "completion_seconds": outcome["completionSeconds"]})
    try:
        summary = metrics.repeated(rows)
    except (KeyError, ValueError, ZeroDivisionError, AssertionError) as error:
        summary = {"rows": rows, "summaryError": str(error)}
    (root / "repeated-summary.json").write_text(json.dumps(summary, sort_keys=True, indent=1))
    print("phase-complete", phase, len(rows), file=log, flush=True)


def finalize(phase, released_at_ms):
    """After the local window releases: grade deferred slots, then attribute non-passes."""
    alias, _ = PHASES[phase]
    root = OWNED / alias
    proof = read(root / "safety.json")
    # Judges need a proof matching the CURRENT sources; grading itself is bound to each slot's collected source.
    override = __import__("os").environ.get("MB_ATTR_SAFETY")
    if override:
        proof = {**read(OWNED / override / "safety.json"), "condition": "MB-R3"}
        assert proof["passed"] and proof["source"] == native.sources()
    log = (root / "progress.log").open("a")
    import threading
    from concurrent.futures import ThreadPoolExecutor
    lock = threading.Lock()
    schedule = read(root / "schedule.json")

    def grade_batch(item):
        # Models in one batch share its ledger, so a batch grades sequentially; batches run in parallel
        # (MB_GRADE_JOBS, default 1). Each grading container keeps its own frozen CPU/memory limits.
        batch = root / "trials" / item["task"] / f"repeat-{item['repeat']}"
        for model in item["models"]:
            run = batch / model
            if not (run / "deferred-outcome.json").exists():
                continue
            try:
                outcome = read(run / "outcome.json") if (run / "outcome.json").exists() else \
                    native.finalize_deferred(batch, item["task"], model, released_at_ms=released_at_ms)
            except Exception as error:  # preserved and reported; one slot never stops the cohort's grading
                with lock:
                    print("grading-error", item["task"], item["repeat"], model, f"{type(error).__name__}: {error}",
                          file=log, flush=True)
                continue
            with lock:
                print("graded", item["task"], item["repeat"], model, outcome["status"], outcome.get("counts"),
                      file=log, flush=True)

    with ThreadPoolExecutor(max_workers=int(__import__("os").environ.get("MB_GRADE_JOBS", "1"))) as pool:
        list(pool.map(grade_batch, schedule))
    # Attribution stays sequential: the judge pair is a module-level setting chosen per model family.
    for item in schedule:
        batch = root / "trials" / item["task"] / f"repeat-{item['repeat']}"
        for model in item["models"]:
            run = batch / model
            if not (run / "outcome.json").exists():
                continue
            outcome = read(run / "outcome.json")
            where = root / "attribution" / item["task"] / f"repeat-{item['repeat']}" / model
            if outcome["status"] != "pass" and not (where / "attribution.json").exists():
                admit.AUDITORS = JUDGES[FAMILY.get(model, "openai")]
                try:
                    live.attribution(OWNED, where, item["task"], run, proof)
                except Exception as error:
                    print("attribution-error", item["task"], item["repeat"], model, error, file=log, flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "finalize" and sys.argv[2] == "anchors":
        PHASES["anchors_finalize"] = PHASES["anchors"]
    if sys.argv[1] == "finalize":
        finalize(sys.argv[2], float(sys.argv[3]))
    else:
        main(sys.argv[1])
