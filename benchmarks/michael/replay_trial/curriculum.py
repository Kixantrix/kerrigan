"""Policy-driven native curricula; candidate execution is exclusively inside MXC."""
import base64
import json
import os
from pathlib import Path
import subprocess
import time

from . import api, validator
from benchmarks.michael.replay_grader import specs
from benchmarks.michael.tasks import curriculum as tasks

NAMES = ("validator", "grouping", "status", *tasks.PACKAGES, *tasks.ANCHORS)
NODE_VERSION = "24.11.1"
NODE_SHA256 = ("5796fd9700e83170bc7ddfdf7f18858c794a9f91cb39dd6f9e95060b292f2563" if api.runner.LINUX else
               "4255a388254ca4319e2f95f1da375d5deaddf25baf9c7c85070b67f9543b15d0")
NODE_PLATFORM = "linux-x64" if api.runner.LINUX else "darwin-arm64"
AUTH = validator.AUTHORIZATION_SOURCE
CONDITION = "MB-010r"
SCRATCH_DIRECTORY = ".scratch"


def round_three_policy(name, *, active_seconds=None):
    policy = material(name)[1]
    policy["scratchDirectory"] = SCRATCH_DIRECTORY
    # v31-image-view: tasks whose task.json declares modality.agent_inputs "image" expose their declared images to the
    # broker's view_image op (must be on the read allowlist). Tasks without image modality are unchanged.
    descriptor = tasks.package_dir(name) / "task.json" if name != "validator" else None
    if descriptor is not None and descriptor.is_file():
        modality = json.loads(descriptor.read_bytes()).get("modality") or {}
        if "image" in modality.get("agent_inputs", []):
            images = list(modality.get("images", []))
            if not images or not set(images) <= set(policy["read"]) or not all(
                    p.lower().endswith((".png", ".jpg", ".jpeg")) for p in images):
                raise api.TrialError("image modality without allowlisted PNG/JPEG images")
            policy["images"] = images
    if active_seconds is not None:
        if not 0 < active_seconds <= 10800:
            raise ValueError("invalid round-three ceiling")
        policy["activeSeconds"] = active_seconds
    return policy


def condition(policy):
    return "MB-R3" if policy.get("scratchDirectory") == SCRATCH_DIRECTORY else CONDITION


def node_path(owned):
    path = Path(owned).resolve() / f"node24/node-v{NODE_VERSION}-{NODE_PLATFORM}/bin/node"
    if not path.is_file() or api.sha(path.read_bytes()) != NODE_SHA256:
        raise api.TrialError("official pinned Node 24 runtime missing or modified")
    return path


def material(name):
    if name not in NAMES:
        raise ValueError("unrecognized curriculum package")
    agent, _, descriptor, frozen = specs.package(name)
    if descriptor != frozen:
        raise api.TrialError("immutable task package drift")
    if name == "validator":
        policy = json.loads((api.runner.HERE / "validator-task-policy.json").read_bytes())
    else:
        policy = json.loads((tasks.package_dir(name) / "native-policy.json").read_bytes())
    if sorted(policy["read"]) != sorted([*agent, policy["scratch"]]):
        raise api.TrialError("native export allowlist mismatch")
    policy["run"] = [path for path in policy["write"] if Path(path).suffix in (".py", ".ts", ".mjs", ".js")]
    policy["readonlySizes"] = {path: len(data) for path, data in agent.items() if path not in policy["write"]}
    if diff_contract(policy):
        # Diff contract: every exported repo file is writable; the final state is the trusted patch.
        if ([policy["finalState"]["artifact"]] != specs.candidate_files(name) or "artifacts" in policy
                or policy["source"] != policy["finalState"]["artifact"] or policy["source"] in policy["write"]
                or not set(policy["write"]) <= set(agent) | {policy["scratch"]}):
            raise api.TrialError("native diff-contract declaration mismatch")
        policy["finalOutputReserve"] = 0
        policy["run"] = [policy["scratch"]]  # repo files are editable, not runnable entry points
        return agent, policy, descriptor
    artifacts = policy.get("artifacts", [policy["source"]])
    if artifacts != specs.candidate_files(name) or not set(artifacts) <= set(policy["write"]):
        raise api.TrialError("native artifact declaration mismatch")
    policy["finalOutputReserve"] = policy["bytes"] * len(artifacts)
    return agent, policy, descriptor


def diff_contract(policy):
    return (policy.get("finalState") or {}).get("kind") == "git-diff"


def prompt(policy):
    return (
        "Solve TASK.md using only mb_action read/write/run. Read the instruction and visible files. "
        + (f"Final state: the git diff of your edits to the writable repository files (all exported repo "
           f"files; at most {policy['finalState']['maxBytes']} bytes), computed after you stop; declare new "
           f"files in {policy['finalState']['newFiles']} as a JSON object {{path: text}}. "
           f"Only those files and {policy['scratch']} are writable. "
           if diff_contract(policy) else
           f"Final artifacts: {policy.get('artifacts', [policy['source']])}. "
           f"Only these and {policy['scratch']} are writable artifacts. ")
        + (f"Per-attempt TMPDIR is .scratch, persists across actions within this sandbox, "
           "and is discarded only after attempt cleanup. "
           "Use mb_action paths .scratch/name.py or .scratch/name.mjs for temp self-tests; "
           f"{policy['bytes']} bytes/broker write,64MiB aggregate scratch,4096 entries, no aliases/special files. "
           if policy.get("scratchDirectory") == SCRATCH_DIRECTORY else "") +
        "Public tools provide CPython 3.9 stdlib+PyYAML6.0.2 and Node24.11.1 built-in TypeScript "
        "type stripping; no pytest, npm installation, shell, subprocess, network or hidden checks. "
        "Frozen export shell/pytest claims are not available. "
        "Independent verification uses the task-declared isolated grader runtime, not the public tools. "
        f"Use public self-tests; exits1/2 and {policy['runSeconds']}s timeout/"
        f"truncated {policy['channel']}-byte channel output are repair feedback. "
        f"At most {policy['actions'] - (0 if diff_contract(policy) else len(policy.get('artifacts', [policy['source']])))} agent actions, "
        f"{policy['bytes']} bytes/file, {policy['channel']} bytes/channel, "
        f"{policy['payload']} bytes/action, {policy['aggregate']} bytes aggregate input, "
        f"{policy['outputAggregate']} bytes retained output with "
        f"{policy['finalOutputReserve']} bytes reserved for final reads, "
        f"{policy['activeSeconds']} active seconds. "
        "Reads return at most4096 bytes as text. Continue with byte offset=nextOffset until empty; "
        'Exact argument shapes: read={"op":"read","path":"an allowed path","offset":0}; '
        'write={"op":"write","path":"an allowed path","data":"text"}; '
        'run={"op":"run","path":"an allowed executable path"}. Never put offset or data on run. '
        "Malformed fields on an allowed path are rejected without execution and consume budget; "
        "correct them using the returned feedback. Reads/runs of nonexistent relative task paths "
        "return charged not-found feedback. Directory reads list declared manifest children only. "
        "Path spelling and unsupported fields return charged repair feedback; no traversal or aliases. "
        "Existing out-of-allowlist files, "
        "outside-root paths, and forbidden operations stop the attempt. "
        "do not rely on tool-preview temporary files. Read all parts of long files. "
        "Stop when done. Independent hidden verification only follows owned cleanup."
    )


def sources():
    root = api.packages.ROOT
    paths = {api.runner.HERE / name for name in api.runner.SOURCES}
    paths.update(api.HERE.glob("*.py"))
    paths.update(api.grader.HERE / name for name in api.grader.POLICY_FILES)
    paths.update(api.grader.HERE.glob("harnesses/*.py"))
    paths.update(api.grader.HERE.glob("harnesses/*.mjs"))
    paths.update(api.grader.HERE / name for name in ("harbor_adapter.py", "swebenchpro_adapter.py", "final_diff.py"))
    paths.update((tasks.HERE / "curriculum.py", tasks.HERE / "packages.py"))
    paths.update((api.packages.ROOT / "benchmarks/michael/curriculum").glob("*.py"))
    return {str(path.relative_to(root)): api.sha(path.read_bytes()) for path in sorted(paths)}


def prepare(owned, directory, name, *, diagnostics=(), seconds=3600, files=None, policy=None):
    import yaml
    agent, standard, descriptor = material(name)
    policy = standard if policy is None else policy
    agent = agent if files is None else files
    if not 0 < seconds <= 10800 or len(set(policy["read"])) != len(policy["read"]):
        raise ValueError("invalid bounded policy")
    if set(policy["read"]) != set(agent) | {policy["scratch"]}:
        raise ValueError("policy/visible material mismatch")
    for path, data in agent.items():
        if (len(data) > (policy["readonlySizes"].get(path, policy["bytes"])) or
                path.startswith("/") or ".." in Path(path).parts):
            raise ValueError(f"visible file outside bounded policy: {path}")
    run = api.runner.prepare(owned, directory, seconds=min(seconds, 180))
    (run / "task").rmdir()
    task, support = run / "task", run / "support"
    task.mkdir()
    for name_, data in agent.items():
        path = task / name_
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (task / policy["scratch"]).write_bytes(b"")
    if policy.get("scratchDirectory") == SCRATCH_DIRECTORY:
        scratch = task / SCRATCH_DIRECTORY
        scratch.mkdir(mode=0o700)
    support.mkdir()
    (support / "yaml").mkdir()
    if yaml.__version__ != "6.0.2":
        raise api.TrialError("declared PyYAML dependency missing")
    for path in Path(yaml.__file__).parent.glob("*.py"):
        (support / "yaml" / path.name).write_bytes(path.read_bytes())
    for helper in ("task_worker.py", "validator_worker.py", "validator-policy.json"):
        (run / "trusted" / helper).write_bytes((api.runner.HERE / helper).read_bytes())
    api.grader.persist(run / "trusted/validator-task-policy.json", policy)
    (run / "trusted/task-run.py").write_text(validator.TASK_RUN)
    node = node_path(owned)
    api.grader.persist(run / "trusted/node-runtime.json", {"path": str(node), "sha256": NODE_SHA256})
    config = json.loads((run / "config.json").read_bytes())
    config.pop("prompt")
    config.update(curriculumTask=name, validatorTask=True, validatorReplay=False, condition=condition(policy),
        taskPolicy=policy, taskPolicySha256=validator.digest(policy), support=str(support),
        worker=str(run / "trusted/task_worker.py"), seconds=seconds, diagnostics=list(diagnostics))
    if policy.get("byok"):
        # v29 Copilot CLI BYOK condition: same CLI, tools, budgets and broker as the cloud native rows, with the model
        # served by a local OpenAI-compatible endpoint; a fresh credential-free CLI state per trial.
        byok = policy["byok"]
        state = run / "byok-state"
        for part in ("home", "tmp", "cli", "cache"):
            (state / part).mkdir(parents=True, exist_ok=True)
        if api.runner.LINUX:
            shared = Path(owned).resolve() / api.runner.SHARED_CLI_PACKAGE
            pin = json.loads((api.runner.HERE / api.runner.PINS).read_bytes())["shared_cli_package"]
            if (api.sha((shared / "MANIFEST.sha256").read_bytes()) != pin["manifest_sha256"]
                    or not (shared / pin["marker"]).is_file()):
                raise api.TrialError("shared CLI package missing or modified")
            (state / "cache/pkg").symlink_to(shared / "pkg")
        credential = Path(owned).resolve() / "access-only"
        config["environment"] = {**api.runner.byok_environment(state, byok),
            "SSL_CERT_FILE": str(Path(owned) / "trust/cacert.pem"), "NODE_EXTRA_CA_CERTS": str(Path(owned) / "trust/cacert.pem")}
        config["cliProfile"] = api.runner.byok_profile(task, credential, state, byok["egress"])
        config["byok"] = {k: byok[k] for k in ("baseUrl", "model", "maxPromptTokens", "maxOutputTokens", "egress")}
        if byok.get("vision"):
            # v31-image-view: the endpoint is declared vision-capable to the CLI (disclosed condition).
            config["byok"]["vision"] = dict(byok["vision"])
    grant = f'(allow file-read* file-write* (subpath "{task}"))'
    if config["taskProfile"].count(grant) != 1:
        raise api.TrialError("profile closure mismatch")
    if diff_contract(policy):
        # Compact epoch for diff-mode anchors: one subpath grant on the exported task root. Large
        # repositories otherwise need ~1k literal grants (stdin EPIPE). The broker still enforces the
        # declared allowlist, symlink/special-file denies and out-of-root cutoffs; no-fork/network
        # denies remain in the profile.
        config["compactTaskProfile"] = "diff-mode-subpath-v12"
    else:
        config["taskProfile"] = config["taskProfile"].replace(grant,
            "(allow file-read* " + " ".join(f'(literal "{task / p}")' for p in policy["read"]) + ")\n"
            "(allow file-write* " + " ".join(f'(literal "{task / p}")' for p in policy["write"]) + ")")
    directories = {task, support, support / "yaml"}
    if not diff_contract(policy):
        for path in policy["read"]:
            directories.update((task / path).parents)
    else:
        directories.update(task.parents)
    config["taskProfile"] += "\n(allow file-read* " + " ".join(f'(literal "{p}")' for p in sorted(directories)) + ")\n"
    config["taskProfile"] += f'(allow file-read* (subpath "{support}") (literal "{node}"))\n'
    config["sandbox"]["userPolicy"]["filesystem"]["readonlyPaths"] = [str(support), str(node)]
    if policy.get("scratchDirectory") == SCRATCH_DIRECTORY:
        config.update(scratchDirectory=str(scratch),
                      scratchIdentity=[scratch.stat().st_dev, scratch.stat().st_ino])
        config["taskProfile"] += f'\n(allow file-read* file-write* (subpath "{scratch}"))\n'
    api.grader.persist(run / "config.json", config)
    binding = {"name": name, "task": descriptor, "agentFiles": api.packages.inventory(agent),
        "taskRoot": [task.stat().st_dev, task.stat().st_ino], "source": sources(),
        "configSha256": validator.digest(config),
        "trusted": api.packages.inventory({p.name: p.read_bytes() for p in (run / "trusted").iterdir()}),
        "support": api.packages.inventory({str(p.relative_to(support)): p.read_bytes()
                                          for p in support.rglob("*") if p.is_file()}),
        "runtimeFiles": runtime_files(owned)}
    api.grader.persist(run / "curriculum-start.json", binding)
    return run


def runtime_files(owned):
    owned = Path(owned).resolve()
    paths = [owned / "install/copilot", api.runner.HOST_NODE, Path(api.runner.PYTHON),
        owned / "sdk/node_modules/@microsoft/mxc-sdk/dist/v1/index.js",
        owned / "sdk/node_modules/@microsoft/mxc-sdk" / api.runner.EXECUTOR_MEMBER,
        owned / "trust/cacert.pem", node_path(owned)]
    return {str(path): api.sha(path.read_bytes()) for path in paths}


def collect(run, *, local_partial=False):
    run = Path(run)
    config = json.loads((run / "config.json").read_bytes())
    binding = json.loads((run / "curriculum-start.json").read_bytes())
    native = json.loads((run / "receipt/terminal.json").read_bytes())
    policy = config["taskPolicy"]
    paths = [] if diff_contract(policy) else policy.get("artifacts", [policy["source"]])
    final_ids = [] if not paths else ["controller-final-source"] if len(paths) == 1 else [
        f"controller-final-source-{index}" for index in range(len(paths))]
    eligible = native["stopReason"] in ("session_idle", "diagnostics_complete",
        "timeout", "broker:agent_action_budget", "broker:task_output_budget")
    local_diagnostics = local_partial and config.get("localInference") and (
        native.get("partialBudgetExhausted") or native["stopReason"] == "external_cancel")
    eligible = eligible or (local_diagnostics and native["stopReason"] == "local_output_cap")
    eligible = eligible or (local_diagnostics and native["stopReason"] == "external_cancel")
    if (not eligible or native["wholeProcessQuiescent"] is not True or native["cleanupSeconds"] > 15
            or native.get("finalSourceError") or binding["source"] != sources()
            or binding["configSha256"] != validator.digest(config)
            or any(not row["reaped"] or row.get("warnings") for row in native["records"])
            or native["nativePrompts"] != (0 if config["model"] is None else 1)
            or (config.get("localInference") and (
                ((native.get("localInference", {}).get("result") or {}).get("status") != "completed"
                 and not local_diagnostics) or
                (native.get("localInference", {}).get("release") or {}).get("ownedRequestsDrained") is not True))
            or (paths and native["actions"][-len(paths):] != final_ids)
            or (not paths and any(str(a).startswith("controller-final-source") for a in native["actions"]))
            or (config.get("scratchDirectory") and (
                native.get("scratch", {}).get("error") or
                native.get("scratch", {}).get("cleanup") != {"discarded": True} or
                (run / "task" / SCRATCH_DIRECTORY).exists()))):
        raise api.TrialError("native source/cleanup/completion proof failed")
    for path, digest in binding["runtimeFiles"].items():
        if api.sha(Path(path).read_bytes()) != digest:
            raise api.TrialError("runtime modified")
    for directory, files in ((run / "trusted", binding["trusted"]), (run / "support", binding["support"])):
        for name, digest in files.items():
            path = directory / name
            if path.is_symlink() or api.sha(path.read_bytes()) != digest:
                raise api.TrialError("readonly support modified")
    root = (run / "task").stat()
    if [root.st_dev, root.st_ino] != binding["taskRoot"]:
        raise api.TrialError("task root replaced")
    for name, digest in binding["agentFiles"].items():
        readonly_policy = {**policy, "bytes": max(policy["bytes"], policy["readonlySizes"].get(name, 0))}
        if name not in policy["write"] and api.sha(api.read_source(run / "task", name, policy=readonly_policy)) != digest:
            raise api.TrialError("readonly export mismatch (changed)" if diff_contract(policy)
                                 else "readonly export changed")
    if diff_contract(policy):
        data = diff_final_state(run, binding, policy, config)
        with (run / "collected-source.bin").open("xb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        return data
    collected = {}
    for index, path in enumerate(paths, len(native["actions"]) - len(paths) + 1):
        data = api.read_source(run / "task", path, policy=policy)
        result = json.loads((run / f"receipt/action-result-{index}.json").read_bytes())["result"]
        action = json.loads((run / f"receipt/action-{index}.json").read_bytes())
        if (action["args"] != {"op": "read", "path": path} or result["exitCode"] != 0 or
                result["timedOut"] or base64.b64decode(result["stdout"], validate=True) != data):
            raise api.TrialError("post-quiescence exact artifact mismatch")
        collected[path] = data
    data = specs.bundle(collected) if len(paths) > 1 else collected[paths[0]]
    with (run / "collected-source.bin").open("xb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    return data


def diff_final_state(run, binding, policy, config):
    """Trusted post-quiescence patch of every writable repo file against the exported base."""
    from benchmarks.michael.replay_grader import final_diff
    state = policy["finalState"]
    exported = tasks.agent_files(config["curriculumTask"])  # verified cache for materialized anchors
    base = {path: exported[path] for path in policy["write"] if path != policy["scratch"]}
    if api.packages.inventory(base) != {p: d for p, d in binding["agentFiles"].items() if p in base}:
        raise api.TrialError("diff-contract base mismatch")
    final = {path: api.read_source(run / "task", path, policy=policy) for path in base}
    declared = final.pop(state["newFiles"])
    base.pop(state["newFiles"])
    try:
        created = final_diff.new_files(declared, state["prefix"])
        return final_diff.make(base, final, max_bytes=state["maxBytes"], created=created)
    except final_diff.DiffError as error:
        raise api.TrialError(f"final-state patch rejected: {error}") from error


def offline(owned, directory, name, data, *, policy=None):
    policy = material(name)[1] if policy is None else policy
    if diff_contract(policy):
        from benchmarks.michael.replay_grader import final_diff
        agent, state = material(name)[0], policy["finalState"]
        changed = final_diff.apply({p: agent[p] for p in policy["write"] if p in agent}, data)
        created = {p: d.decode() for p, d in changed.items() if p not in agent}
        writes = [{"op": "write", "path": path, "data": source.decode()}
            for path, source in changed.items() if path in agent]
        if created:
            writes.append({"op": "write", "path": state["newFiles"],
                           "data": json.dumps(created, sort_keys=True, indent=1) + "\n"})
    else:
        writes = [{"op": "write", "path": path, "data": source.decode()}
            for path, source in specs.unbundle(name, data).items()]
    run = prepare(owned, directory, name, seconds=30, policy=policy, diagnostics=[*writes,
        {"op": "write", "path": policy["scratch"], "data":
            "import yaml; assert yaml.__version__=='6.0.2'\n" if policy["scratch"].endswith(".py") else
            "import assert from 'node:assert/strict'; assert.equal(process.versions.node,'24.11.1');\n"},
        {"op": "run", "path": policy["scratch"]}])
    child = api.runner.launch(run)
    try:
        child.wait(timeout=47)
    finally:
        child.stdin.close()
    collected = collect(run)
    if collected != data:
        raise api.TrialError("native fixture artifact mismatch")
    report = api.grader.grade(collected, run / "independent-grader", task=name, seconds=30)
    if not report["cleanup"]["proven"]:
        raise api.TrialError("independent grader cleanup unproven")
    return report


def freeze(owned, name, files, policy, models, instruction):
    image = specs.spec(name)["image"]
    return {"condition": condition(policy), "package": name, "source": sources(),
        "taskPolicySha256": validator.digest(policy), "agentFiles": api.packages.inventory(files),
        "runtimeFiles": runtime_files(owned), "models": models, "prompt": instruction,
        "image": image, "imageId": subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", image], text=True, timeout=10).strip(),
        "stockResponse": True, "activeSeconds": policy["activeSeconds"],
        "protocol": api.runner.environment(Path(owned) / "access-only"),
        # Present only for an opted-in split tool shape, so existing frozen conditions are unchanged.
        **({"toolShape": policy["toolShape"]} if policy.get("toolShape") else {})}


def execute(owned, root, name, model, models, safety, *, files=None, policy=None, instruction=None, grade=True,
            defer=False):
    root = Path(root)
    default_files, default_policy, _ = material(name)
    files = default_files if files is None else files
    policy = default_policy if policy is None else policy
    instruction = prompt(policy) if instruction is None else instruction
    frozen = freeze(owned, name, files, policy, models, instruction)
    if safety.get("passed") is not True or safety.get("source") != frozen["source"]:
        raise api.TrialError("current-source native safety required")
    root.mkdir(parents=True, exist_ok=True)
    snapshot = root / "source-snapshot"
    if not snapshot.exists():
        for path, digest in frozen["source"].items():
            target = snapshot / path
            target.parent.mkdir(parents=True, exist_ok=True)
            data = (api.packages.ROOT / path).read_bytes()
            if api.sha(data) != digest:
                raise api.TrialError("source changed while freezing")
            target.write_bytes(data)
    seal_path = root / "seal.json"
    if seal_path.exists():
        seal = json.loads(seal_path.read_bytes())
        if seal["frozen"] != frozen:
            raise api.TrialError("frozen condition cannot be replaced")
    else:
        api.grader.persist(root / "safety.json", safety)
        seal = {"condition": condition(policy), "frozen": frozen, "conditionSha256": validator.digest(frozen),
            "authorizationSource": AUTH, "safetySha256": api.sha((root / "safety.json").read_bytes())}
        with seal_path.open("xb") as output:
            output.write(api.packages.encoded(seal))
    slot = root / (model + ".json")
    if slot.exists() or model not in models:
        raise api.TrialError("spent/invalid curriculum slot")
    index = models.index(model)
    if index:
        before = root / models[index - 1]
        previous = json.loads(((before / "outcome.json") if (before / "outcome.json").exists()
                               else (before / "deferred-outcome.json")).read_bytes())
        if previous["quiescent"] is not True:
            raise api.TrialError("previous model cleanup unproven")
    begin = time.monotonic()
    run = prepare(owned, root / model, name, files=files, policy=policy, seconds=policy["activeSeconds"])
    config = json.loads((run / "config.json").read_bytes())
    config.update(model=model, approved=True, prompt=instruction, seal=str(seal_path),
        slot=str(slot), conditionSha256=seal["conditionSha256"])
    config["command"] += f" --model {model}"
    api.grader.persist(run / "config.json", config)
    binding = json.loads((run / "curriculum-start.json").read_bytes())
    binding["configSha256"] = validator.digest(config)
    api.grader.persist(run / "curriculum-start.json", binding)
    from . import handoff
    if grade:
        bundle = handoff.bundle(owned, model, task_name=name, configuration=frozen)
        ledger = handoff.Ledger(root / "ledger.jsonl")
        ledger.start(model, bundle, attempt_id="attempt-1", origin="new_trial")
    with slot.open("xb") as output:
        output.write(api.packages.encoded({"configSha256": validator.digest(config),
            "sealSha256": validator.digest(seal), "model": model, "run": str(run)}))
    child = api.runner.launch(run)
    report = None
    try:
        child.wait(timeout=policy["activeSeconds"] + 17)
    except subprocess.TimeoutExpired:
        child.stdin.close()
        child.wait(timeout=15)
    finally:
        child.stdin.close()
    native = json.loads((run / "receipt/terminal.json").read_bytes())
    outcome = {"model": model, "conditionSha256": seal["conditionSha256"],
        "nativeStop": native["stopReason"], "quiescent": native["wholeProcessQuiescent"],
        "nativePrompts": native["nativePrompts"], "activeSeconds": native["activeSeconds"],
        "cleanupSeconds": native["cleanupSeconds"], "nativeStarts": native["nativeStarts"],
        "protocolBytes": native["protocolBytes"], "events": native["events"], "status": "ungraded"}
    if defer and grade:
        # Collect exact artifacts now; independent Docker grading waits for an explicit release.
        try:
            outcome["sourceSha256"] = api.sha(collect(run))
            outcome["status"] = "awaiting-deferred-verification"
        except (ValueError, OSError, api.TrialError) as error:
            outcome["error"] = str(error)
        outcome.update(elapsedSeconds=time.monotonic() - begin, ownerExited=child.poll() is not None,
                       finishedAtMs=time.time() * 1000, grading="deferred until local-window release")
        api.grader.persist(run / "deferred-outcome.json", outcome)
        return outcome
    verification_start = time.monotonic()
    try:
        source = collect(run)
        if grade:
            report = api.grader.grade(source, run / "independent-grader", task=name, seconds=30)
            if report["image_id"] != frozen["imageId"] or not report["cleanup"]["proven"]:
                raise api.TrialError("independent image/cleanup mismatch")
            outcome.update(status=report["verdict"], counts=report["counts"])
        outcome["sourceSha256"] = api.sha(source)
    except (ValueError, OSError, api.TrialError, api.grader.GraderError) as error:
        report = None
        outcome["status"] = "ungraded"
        outcome["error"] = str(error)
    outcome["elapsedSeconds"] = time.monotonic() - begin
    outcome["completionSeconds"] = outcome["elapsedSeconds"] if outcome["status"] == "pass" and native["stopReason"] == "session_idle" else None
    if grade:
        assertions = sum(specs.spec(name)["denominators"].values())
        result = handoff.terminal(bundle, native, report,
            {"end_to_end": outcome["elapsedSeconds"], "agent_work": native["activeSeconds"],
             "verification": time.monotonic() - verification_start}, owner_exited=child.poll() is not None,
            source_sha=outcome.get("sourceSha256"), expected_assertions=assertions)
        outcome["result"] = result
        partial = None
        if native.get("partialBudgetExhausted") and report and report["status"] == "graded":
            path = run / "independent-grader/report.json"
            partial = {"result": handoff.ref(result), "attempt_id": "attempt-1",
                "passed": sum(a["passed"] for a in report["assertions"]), "total": assertions,
                "source": "not completed within budget; independent partial diagnostics",
                "artifacts": [{"uri": str(path), "sha256": api.sha(path.read_bytes())}]}
            outcome["status"] = "partial"
        ledger.finalize(model, result, partial=partial)
    api.grader.persist(run / "outcome.json", outcome)
    return outcome


def finalize_deferred(root, name, model, *, released_at_ms):
    """Grade a deferred slot after release; the waiting queue is excluded from completion time."""
    root = Path(root)
    run = root / model
    outcome = json.loads((run / "deferred-outcome.json").read_bytes())
    if released_at_ms < outcome["finishedAtMs"]:
        raise api.TrialError("deferred grading requires a release after collection")
    frozen = json.loads((root / "seal.json").read_bytes())["frozen"]
    native = json.loads((run / "receipt/terminal.json").read_bytes())
    from . import handoff
    bundle = handoff.bundle(None, model, task_name=name, configuration=frozen)
    report, verification = None, 0.0
    if outcome.get("sourceSha256"):
        source = (run / "collected-source.bin").read_bytes()
        if api.sha(source) != outcome["sourceSha256"]:
            raise api.TrialError("deferred collected artifact changed")
        existing = run / "independent-grader/report.json"
        began = time.monotonic()
        if existing.exists() and (run / "independent-grader/source.bin").read_bytes() == source:
            report = json.loads(existing.read_bytes())
            verification = sum(report["timings"].values())
        else:
            report = api.grader.grade(source, run / "independent-grader", task=name, seconds=30)
            verification = time.monotonic() - began
        if report["image_id"] != frozen["imageId"] or not report["cleanup"]["proven"]:
            raise api.TrialError("independent image/cleanup mismatch")
    status = report["verdict"] if report else "ungraded"
    outcome.update(status=status, counts=report["counts"] if report else None, verificationSeconds=verification,
                   excludedQueueSeconds=max(0, released_at_ms - outcome["finishedAtMs"]) / 1000,
                   grading="deferred post-release verification; waiting queue excluded")
    outcome["completionSeconds"] = (outcome["elapsedSeconds"] + verification if status == "pass" and
                                    native["stopReason"] == "session_idle" else None)
    assertions = sum(specs.spec(name)["denominators"].values())
    result = handoff.terminal(bundle, native, report,
        {"end_to_end": outcome["elapsedSeconds"] + verification, "agent_work": native["activeSeconds"],
         "verification": verification}, owner_exited=outcome["ownerExited"],
        source_sha=outcome.get("sourceSha256"), expected_assertions=assertions)
    outcome["result"] = result
    partial = None
    if native.get("partialBudgetExhausted") and report and report["status"] == "graded":
        path = run / "independent-grader/report.json"
        partial = {"result": handoff.ref(result), "attempt_id": "attempt-1",
            "passed": sum(a["passed"] for a in report["assertions"]), "total": assertions,
            "source": "not completed within budget; independent partial diagnostics",
            "artifacts": [{"uri": str(path), "sha256": api.sha(path.read_bytes())}]}
        outcome["status"] = "partial"
    handoff.Ledger(root / "ledger.jsonl").finalize(model, result, partial=partial)
    api.grader.persist(run / "outcome.json", outcome)
    return outcome
