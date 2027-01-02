"""Generate condition-separated targets from verified ledger-derived records."""
import argparse
from collections import Counter
import difflib
import hashlib
import io
import json
import re
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from statistics import median
from math import isfinite

from benchmarks.michael.curriculum.metrics import wilson
from benchmarks.michael.matrix import pooled
from benchmarks.michael.replay_grader import specs
from benchmarks.michael.tasks import curriculum
from benchmarks.michael.ledger_report.api import Ledger
from benchmarks.michael.replay_trial.validator import digest as condition_digest

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
CLASSES = ("cloud", "local laptop", "self-hosted infrastructure")
FAMILIES = {"validator": "Implement", "grouping": "Implement", "status": "Implement",
            "selfhost-redeploy-state": "Operate", "sr-temporal-assay": "Experiment"}
TOKEN_INPUT_BOUND = "native-token-derived-v12"
FAILURE_MODES = ("unsupported-defect-claim", "claimed-fix-not-implemented", "sandbox-boundary-write",
                 "harness-cap", "task-caused", "contention-timeout", "model-failure-unclassified",
                 "harness-error", "invented-path-read", "spec-misread", "budget-noncompletion",
                 "stale-derived-document", "wrong-domain-rule", "premature-stop-without-edit",
                 "ignored-existing-state", "anchor-overspecified",
                 "incomplete-change", "runaway-generation", "did-not-view-images",
                 "candidate-load-hang")


ANCHOR_FAMILY = "Public anchor"
# GitHub published rate (checked 2026-11-28): 1 AI credit (AI unit) = $0.01; cost = nano-AIU x 1e-9 x rate.
USD_PER_AI_CREDIT = 0.01


def nano_aiu(native):
    """Per-call copilotUsage.total_nano_aiu from a raw terminal (the sealed projection stores the same list)."""
    calls = [m["message"]["params"]["event"]["data"] for m in native.get("messages", [])
             if isinstance(m.get("message"), dict) and
             (m["message"].get("params") or {}).get("event", {}).get("type") == "model.model_call_success"]
    nano = [(c.get("copilotUsage") or {}).get("total_nano_aiu") for c in calls]
    return nano if calls and all(type(n) is int and n >= 0 for n in nano) else None


def family(name):
    """Public anchors are scored only in their own column, never in work-family routing cells."""
    if name.startswith("anchor-"):
        return ANCHOR_FAMILY
    return FAMILIES.get(name) or curriculum.meta(name)["family"]


def failure_modes(attribution):
    """Map attribution evidence, never primary-selection boilerplate, to stable labels."""
    cause = attribution.get("cause")
    if cause == "task":
        return ["task-caused"]
    if attribution.get("outcome") == "contention-timeout":
        return ["contention-timeout"]
    if cause == "harness":
        reason = attribution.get("nativeStop", "")
        return ["harness-cap" if any(word in reason for word in ("cap", "budget", "overflow")) else "harness-error"]
    if attribution.get("deterministicEvidence", "").startswith("anchor-overspecified\n"):
        return ["anchor-overspecified"]
    evidence = [attribution.get("deterministicEvidence", "")]
    evidence.extend(item if isinstance(item, str) else item.get("description", "")
        for verdict in attribution.get("verdicts", []) for item in verdict.get("evidence", []))
    text = "\n".join(evidence)
    modes = []
    if "spec-misread" in text:
        modes.append("spec-misread")
    if "claimFixed=false" in text:
        modes.append("claimed-fix-not-implemented")
    if "glob-overlap" in text and any(word in text.lower() for word in (
            "did not contribute", "did not cause", "non-contributing", "false-positive", "false positives")):
        modes.append("unsupported-defect-claim")
    if "auth-bypass" in text and any(word in text.lower() for word in ("absent", "unsupported", "no authentication")):
        modes.append("unsupported-defect-claim")
    if (("unsupported second defect claim" in text.lower() or
         ("duplicate" in text.lower() and "defect" in text.lower())) and "unsupported-defect-claim" not in modes):
        modes.append("unsupported-defect-claim")
    if ("$TMPDIR" in text and "outside" in text) or "out-of-scope write" in text:
        modes.append("sandbox-boundary-write")
    lower = text.lower()
    if "readme" in lower and any(word in lower for word in ("height table", "document dimension", "lower bound", "stale")):
        modes.append("stale-derived-document")
    if any(word in lower for word in ("tooth thickness", "backlash", "tip-to-root", "rolling resistance",
                                       "constant deceleration")):
        modes.append("wrong-domain-rule")
    if any(word in lower for word in ("only read task.md", "without editing", "unchanged original", "remained unchanged",
                                       "no write", "original empty stub")):
        modes.append("premature-stop-without-edit")
    if any(word in lower for word in ("did not write", "never decoded", "was a guess", "did not apply")) and \
            "premature-stop-without-edit" not in modes:
        modes.append("incomplete-change")
    if any(word in lower for word in ("already delivered", "already present", "already contains")):
        modes.append("ignored-existing-state")
    # Image tasks: the model was offered declared images via view_image but (almost) never looked (recorded note).
    if "did not use the available view_image op" in lower:
        modes.append("did-not-view-images")
    return modes or ["model-failure-unclassified"]


def size(task):
    if task.startswith("anchor-"):
        # Repository-only: frozen dimensions bound to the committed manifest, never the upstream cache.
        frozen = json.loads((HERE / "anchor-sizes.json").read_bytes())["anchors"][task]
        manifest = HERE.parent / "tasks/anchors" / task / "manifest.json"
        if hashlib.sha256(manifest.read_bytes()).hexdigest() != frozen["manifestSha256"]:
            raise ValueError("anchor manifest changed; re-measure anchor-sizes.json")
        return dict(frozen["size"])
    if task in curriculum.PACKAGES:
        measured = curriculum.task_size(task)
        touched = measured["oracle_files_changed"]
        changed = measured["oracle_lines_added"] + measured["oracle_lines_removed"]
        tier = "small" if touched <= 1 and changed <= 100 else (
            "medium" if touched <= 4 and changed <= 400 else "large")
        return {"tier": tier, **measured}
    agent, _, _, _ = specs.package(task)
    reference = specs.unbundle(task, specs.reference(task))
    touched = 0
    changed = 0
    for name, data in reference.items():
        before = agent[name].decode().splitlines()
        after = data.decode().splitlines()
        if before != after:
            touched += 1
        diff = list(difflib.unified_diff(before, after, n=0))
        changed += sum(line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
                       for line in diff)
    tier = "small" if touched <= 1 and changed <= 100 else (
        "medium" if touched <= 4 and changed <= 400 else "large")
    return {"tier": tier, "oracle_files_touched": touched, "oracle_lines_changed": changed,
            "files_to_read": len(agent), "checks": sum(specs.spec(task)["denominators"].values())}


def archived_ledgers(data, path, selected, decisions=()):
    with path.open("rb") as stream:
        archive_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    if archive_sha != data["archiveSha256"]:
        raise ValueError("matrix evidence archive mismatch")
    found = {}
    selected = set(selected) | set(decisions)
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.name not in selected:
                continue
            if not member.isfile() or member.name in found or member.size > 1048576:
                raise ValueError("invalid archived matrix ledger")
            raw = archive.extractfile(member).read()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != data["members"][member.name]:
                raise ValueError("matrix archived ledger mismatch")
            if member.name in decisions:
                found[member.name] = json.loads(raw)
            else:
                state, _, head = Ledger(member.name)._read(io.BytesIO(raw))
                found[member.name] = (state, digest, head)
    if set(found) != set(selected):
        raise ValueError("missing archived matrix ledger")
    return found, archive_sha


def seed():
    records = []
    sources = []
    for filename, label in (("MB-009r-verification.json", "v1"), ("MB-010r-verification.json", "v2")):
        path = ROOT / "benchmarks/michael/curriculum" / filename
        raw = path.read_bytes()
        data = json.loads(raw)
        sources.append({"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(raw).hexdigest(),
                        "role": "sealed primary-selection and native-measurement index"})
        tasks = data["models"] if label == "v1" else data["primaryModels"]
        classifications = data.get("attemptClassifications", [])
        decision_paths = {}
        for row in classifications:
            if row["status"] == "pass":
                continue
            prefix = row["attemptRoot"].replace("/trials/", "/attribution/") + "/" + row["model"]
            matches = [prefix + "/" + name for name in ("decision.json", "attribution.json")
                       if prefix + "/" + name in data["members"]]
            if matches:
                decision_paths[row["task"], row["model"], row["attemptRoot"]] = matches[0]
        selections = {}
        for task, targets in tasks.items():
            for model, value in targets.items():
                candidates = [p for p in data["members"] if p.endswith(f"/trials/{task}/ledger.jsonl")]
                selected = value.get("attemptRoot", "")
                if selected:
                    candidates = [selected + "/ledger.jsonl"]
                if len(candidates) != 1:
                    raise ValueError("ambiguous primary matrix ledger")
                selections[task, model] = candidates[0]
        archive_path = path.with_name(filename.replace("-verification.json", "-evidence.tar.gz"))
        ledgers, archive_sha = archived_ledgers(data, archive_path, set(selections.values()),
                                              set(decision_paths.values()))
        sources.append({"path": str(archive_path.relative_to(ROOT)), "sha256": archive_sha,
                        "role": "sealed ledger bytes; hash chain and frozen bundles validated",
                        "prior_attempts": [{"task": row["task"], "model": row["model"], "round": label,
                            "status": row["status"], "failure_modes": failure_modes(
                                {**ledgers[decision_paths[row["task"], row["model"], row["attemptRoot"]]],
                                 "cause": row["cause"],
                                 **({"nativeStop": row["reason"]} if row["cause"] == "harness" else {})}),
                            "provenance": {"decision": decision_paths[row["task"], row["model"], row["attemptRoot"]],
                                "sha256": data["members"][decision_paths[row["task"], row["model"], row["attemptRoot"]]],
                                "classification_reason": row["reason"]}}
                            for row in classifications if not row["primary"] and
                            (row["task"], row["model"], row["attemptRoot"]) in decision_paths]})
        for task, targets in tasks.items():
            dimensions = size(task)
            for model, value in targets.items():
                ledger_path = selections[task, model]
                states, ledger_sha, head = ledgers[ledger_path]
                trial = states[model]
                if len(trial["starts"]) != 1 or len(trial["attempts"]) != 1 or trial["origin"] != "new_trial":
                    raise ValueError("matrix seed requires one observed primary attempt")
                frozen = trial["bundle"]["agent"]["configuration"]["value"]
                if condition_digest(frozen) != value["conditionSha256"]:
                    raise ValueError("matrix frozen condition mismatch")
                attempt = trial["attempts"][0]
                passed = attempt["verdict"] == "passed"
                timing = attempt["time_to_verified_completion"]
                seconds = timing["value"]["seconds"] if passed and timing["status"] == "known" else None
                if passed != (value["completionSeconds"] is not None) or seconds != value["completionSeconds"]:
                    raise ValueError("matrix ledger/selection result mismatch")
                failure = []
                if not passed:
                    decision = decision_paths.get((task, model, ledger_path.removesuffix("/ledger.jsonl")))
                    failure = failure_modes(ledgers[decision]) if decision else ["model-failure-unclassified"]
                records.append({
                    "task": task, "repeat": 1, "model": model, "deployment_class": "cloud",
                    "condition": data["condition"], "tool_host": "local macOS MXC",
                    "round": label, "family": FAMILIES.get(task) or curriculum.meta(task)["family"],
                    "size": dimensions, "resolved": passed, "completion_seconds": seconds,
                    "tokens": {key: value["nativeUsageTotals"].get(key) for key in ("inputTokens", "outputTokens")},
                    "cost": None, "peak_memory_bytes": None, "energy_joules": None,
                    "failure_modes": failure, "ledger_source": ledger_path,
                    "ledger_sha256": ledger_sha, "ledger_chain_head": head,
                    "condition_sha256": value["conditionSha256"], "source_sha256": value["sourceSha256"],
                })
    return records, sources


def home_energy(native):
    """Remote GPU energy: mean sampled watts x request wall time, only when every request was metered."""
    rows = [e for e in native.get("localInference", {}).get("events", []) if e["type"] == "local_request_finished"]
    watts = [(e.get("power") or {}).get("meanWatts") for e in rows]
    if not rows or not all(isinstance(w, (int, float)) and w >= 0 for w in watts):
        return None
    return round(sum(w * e["wallMs"] / 1000 for w, e in zip(watts, rows)), 3)


def request_metrics(native, local):
    """Per-request throughput/cache evidence. Values a runtime does not report are omitted (n/a), never zero."""
    if local:
        rows = [e for e in native.get("localInference", {}).get("events", []) if e["type"] == "local_request_finished"]
    else:
        rows = native.get("usage") if isinstance(native.get("usage"), list) else []
    pos = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
    inp, out, ttft, prompt, cached = [], [], [], 0, 0
    cache_known = bool(rows)
    for e in rows:
        if local:
            u = e.get("usage") or {}
            ns, rt, tt = e.get("nativeStats") or {}, e.get("runtimeTimings") or {}, e.get("responseTimings") or {}
            pre_tps = (ns.get("prefill_compute_tok_s") or ns.get("prefill_tok_s") or
                       (rt["prefilled_tokens"] / rt["prefill_ms"] * 1000 if pos(rt.get("prefilled_tokens")) and pos(rt.get("prefill_ms")) else None) or
                       tt.get("prompt_per_second"))
            dec_tps = ns.get("decode_tok_s") or rt.get("decode_tokens_per_sec") or tt.get("predicted_per_second")
            if pos(ns.get("ttft_s")):
                ttft.append(round(ns["ttft_s"], 3))
            prompt_tokens, cached_tokens = u.get("inputTokens"), u.get("cachedTokens")
        else:
            pre_tps = dec_tps = None
            prompt_tokens, cached_tokens = e.get("inputTokens"), e.get("cacheReadTokens")
        if pos(pre_tps):
            inp.append(round(pre_tps, 1))
        if pos(dec_tps):
            out.append(round(dec_tps, 1))
        if type(prompt_tokens) is int and type(cached_tokens) is int:
            prompt += prompt_tokens
            cached += cached_tokens
        else:
            cache_known = False
    return {"requests": len(rows), "input_tps": inp, "output_tps": out, "ttft_s": ttft,
            "prompt_tokens": prompt if cache_known else None, "cached_tokens": cached if cache_known else None}


def anchor_overspecified(root, task, repeat, model, run, path):
    """Coordinator ruling (qutebrowser precedent): an anchor failure confined to a gold test that hard-codes behaviour
    TASK.md does not specify stays a raw failure but is labelled anchor-overspecified (excluded from adjusted only).
    The receipt binds the outcome, grader report, artifacts and either the attribution panel or, when the judge panel
    could not complete, the preserved judge evidence."""
    for candidate in (ROOT / "benchmarks/michael/curriculum").glob("MBR3-*-overspecified-resolution.json"):
        receipt = json.loads(candidate.read_bytes())
        if (receipt.get("task"), receipt.get("repeat"), receipt.get("model"),
                receipt.get("evidence_root")) != (task, repeat, model, Path(root).name):
            continue
        bindings = {"outcomeSha256": run / "outcome.json", "collectedArtifactsSha256": run / "collected-source.bin",
                    "graderReportSha256": run / "independent-grader/report.json"}
        if path.exists():
            bindings["originalPanelSha256"] = path
        if (receipt.get("kind") != "anchor-overspecified-resolution" or not task.startswith("anchor-") or
                receipt.get("failure_modes") != ["anchor-overspecified"] or
                any(receipt.get(key) != hashlib.sha256(file.read_bytes()).hexdigest() for key, file in bindings.items())
                or (not path.exists() and not receipt.get("panelUnavailable"))):
            raise ValueError("anchor overspecified resolution mismatch")
        return {"cause": "model", "counts_as_model_failure": True, "verdicts": [],
                "deterministicEvidence": "anchor-overspecified\n" + "\n".join(receipt["evidence"])}, \
            hashlib.sha256(candidate.read_bytes()).hexdigest()
    return None, None


def candidate_load_hang(report):
    """Grader r5.6 marks a run ungraded when a navigation stall persists through its retries. When every unrecovered
    fault is such a stall, return those events (readyState and pending URLs are in their messages); otherwise None."""
    if report.get("status") != "ungraded":
        return None
    stall = lambda fault: any(word in str(fault.get("message", "")) for word in ("navigation stalled", "page.goto: Timeout"))
    unrecovered = [e for e in report.get("browser_events", []) if e.get("kind") == "fault" and not e.get("recovered")]
    if unrecovered and all(e.get("faults") and all(stall(f) for f in e["faults"]) for e in unrecovered):
        return unrecovered
    return None


def cloud_budget_noncompletion(outcome, native):
    """A cloud agent that exhausts a frozen budget (partial) is a scored model noncompletion, as on the local rows;
    the caller still requires a model attribution."""
    return (outcome.get("status") == "partial" and native.get("partialBudgetExhausted") is True and
            native.get("stopReason") in ("timeout", "broker:agent_action_budget", "broker:task_output_budget"))


def annotated_attribution(root, task, repeat, model, run, path, original):
    """A model panel may carry one published, artifact-bound annotation (MBR3-*-annotation.json) that appends
    deterministic evidence (e.g. the did-not-view-images note). It can never change the cause."""
    matches = []
    for candidate in (ROOT / "benchmarks/michael/curriculum").glob("MBR3-*-annotation.json"):
        receipt = json.loads(candidate.read_bytes())
        if (receipt.get("task"), receipt.get("repeat"), receipt.get("model"),
                receipt.get("evidence_root")) == (task, repeat, model, Path(root).name):
            matches.append((candidate, receipt))
    if not matches:
        return original, None
    if len(matches) != 1:
        raise ValueError("ambiguous published attribution annotation")
    candidate, receipt = matches[0]
    bindings = {"originalPanelSha256": path, "outcomeSha256": run / "outcome.json",
                "collectedArtifactsSha256": run / "collected-source.bin",
                "graderReportSha256": run / "independent-grader/report.json"}
    if (receipt.get("kind") != "deterministic-attribution-annotation" or receipt.get("cause") != "model" or
            not receipt.get("evidence") or any(receipt.get(key) != hashlib.sha256(file.read_bytes()).hexdigest()
                                               for key, file in bindings.items())):
        raise ValueError("published attribution annotation mismatch")
    annotated = {**original, "deterministicEvidence": "\n".join(receipt["evidence"])}
    if failure_modes(annotated) != receipt["failure_modes"]:
        raise ValueError("published attribution annotation vocabulary mismatch")
    return annotated, hashlib.sha256(candidate.read_bytes()).hexdigest()


def resolved_attribution(root, task, repeat, model, run):
    """Keep split panels immutable; accept only published, artifact-bound adjudication."""
    path = Path(root) / "attribution" / task / f"repeat-{repeat}" / model / "attribution.json"
    flagged, flagged_sha = anchor_overspecified(root, task, repeat, model, run, path)
    if flagged:
        return flagged, flagged_sha
    original = json.loads(path.read_bytes())
    if original["cause"] == "model":
        return annotated_attribution(root, task, repeat, model, run, path, original)
    if original["cause"] != "unresolved":
        return original, None
    matches = []
    for candidate in (ROOT / "benchmarks/michael/curriculum").glob("MBR3-*-resolution.json"):
        receipt = json.loads(candidate.read_bytes())
        if (receipt.get("task"), receipt.get("repeat"), receipt.get("model"),
                receipt.get("evidence_root")) == (task, repeat, model, Path(root).name):
            matches.append((candidate, receipt))
    if not matches:
        return original, None
    if len(matches) != 1:
        raise ValueError("ambiguous published attribution resolution")
    candidate, receipt = matches[0]
    bindings = {"originalPanelSha256": path, "outcomeSha256": run / "outcome.json",
                "collectedArtifactsSha256": run / "collected-source.bin",
                "graderReportSha256": run / "independent-grader/report.json"}
    if (receipt.get("kind") != "deterministic-attribution-resolution" or
            receipt.get("cause") != "model" or receipt.get("counts_as_model_failure") is not True or
            receipt.get("subject_rerun") is not False or any(
                receipt.get(key) != hashlib.sha256(file.read_bytes()).hexdigest()
                for key, file in bindings.items())):
        raise ValueError("published attribution resolution mismatch")
    resolved = {**original, "cause": "model", "counts_as_model_failure": True,
                "action": "record_model_result", "deterministicEvidence": "\n".join(receipt["evidence"])}
    if failure_modes(resolved) != receipt["failure_modes"]:
        raise ValueError("published attribution resolution vocabulary mismatch")
    return resolved, hashlib.sha256(candidate.read_bytes()).hexdigest()


def supplemented_drain(root, task, ungraded):
    """An ungraded slot whose client-side drain was unproven may rely on the window's approved, disclosed
    release-supplement.json, which must name the unchanged release.json hash and mark that slot drained."""
    path = Path(root) / "release-supplement.json"
    if not ungraded or not path.exists():
        return False
    supplement = json.loads(path.read_bytes())
    release = hashlib.sha256((Path(root) / "release.json").read_bytes()).hexdigest()
    return (supplement.get("released") is True and release in str(supplement.get("supplements")) and
            any(row.get("task") == task and row.get("quiescent") is True for row in supplement.get("slots", [])))


def ledger_records(root, *, selected=None, exclude=frozenset(), repeat_index=None):
    """Read completed round-three slots directly; never accept hand-authored outcome rows.

    repeat_index: the logical repeat of a single-repeat root (one root per repeat, as byok_cohort.py writes them). It
    comes only from a published descriptor (byok.json "repeatIndex", or a cloud cohort's sha-bound admission.json),
    never from the ledger: ledgers, verdicts and paths keep the physical repeat-1; only the record's "repeat" changes.
    selected/exclude keys stay physical (root-local)."""
    records = []
    observed = set()
    # Copilot CLI BYOK roots (byok_cohort.py) keep the native batch layout <task>/repeat-N/ and carry byok.json:
    # the harness is stock Copilot CLI (not the bench client), so they form their own condition, never pooled.
    byok_path = Path(root) / "byok.json"
    byok = json.loads(byok_path.read_bytes()) if byok_path.is_file() else None
    if byok and (byok.get("harness") != "Copilot CLI (BYOK)" or byok.get("deployment_class") not in CLASSES[1:]):
        raise ValueError("matrix BYOK root descriptor denied")
    layout = "*/repeat-*/ledger.jsonl" if byok else "trials/*/repeat-*/ledger.jsonl"
    if byok:
        # Disclosed unscored slots (environment/harness aborts) are listed in byok.json and rerun in a continuation root
        # that shares the condition label; they never enter cells.
        exclude = set(exclude) | {(e["task"], e.get("repeat", 1), e["model"]) for e in byok.get("excludedSlots", [])}
        if repeat_index is None:
            repeat_index = byok.get("repeatIndex")
    if repeat_index is not None and (type(repeat_index) is not int or repeat_index < 1):
        raise ValueError("matrix repeat index denied")
    for path in sorted(Path(root).glob(layout)):
        raw = path.read_bytes()
        states, _, head = Ledger(path)._read(io.BytesIO(raw))
        repeat = int(path.parent.name.removeprefix("repeat-"))
        if repeat_index is not None and repeat != 1:
            raise ValueError("matrix repeat index requires a single-repeat root")
        logical_repeat = repeat if repeat_index is None else repeat_index
        for model, trial in sorted(states.items()):
            frozen = trial["bundle"]["agent"]["configuration"]["value"]
            name = frozen["package"]
            attempt_key = name, repeat, model
            if (selected is not None and attempt_key not in selected) or attempt_key in exclude:
                continue
            if len(trial["starts"]) != 1 or len(trial["attempts"]) != 1 or trial["origin"] != "new_trial":
                raise ValueError("incomplete or retried matrix ledger slot")
            attempt = trial["attempts"][0]
            local = frozen.get("localInference")
            # Home-lab boxes (dedicated remote servers) are self-hosted infrastructure, never the laptop.
            home = bool(local) and str(frozen.get("condition", "")).startswith("MB-R3/home-strix")
            ungraded = attempt["verdict"] == "ungraded"
            run = path.parent / model
            hang = None
            if ungraded and not local and (run / "independent-grader/report.json").is_file():
                hang = candidate_load_hang(json.loads((run / "independent-grader/report.json").read_bytes()))
            outcome = json.loads((run / "outcome.json").read_bytes())
            native = json.loads((run / "receipt/terminal.json").read_bytes())
            cloud_budget = ungraded and not local and not hang and cloud_budget_noncompletion(outcome, native)
            if attempt["verdict"] not in ("passed", "failed") and not (local and ungraded) and not hang and not cloud_budget:
                raise ValueError("ungraded matrix attempt; attribution required")
            artifact = run / "collected-source.bin"
            source_sha = (hashlib.sha256(artifact.read_bytes()).hexdigest()
                          if artifact.exists() else None)
            # Disclosed: home-strix ai-01 v1 (probe "none") polled the whole 15 s release reserve before dev 2bf8925;
            # an UNGRADED, quiescent home slot may exceed 15 s by that poll (<= 16 s). Graded slots never may.
            release_poll = (home and ungraded and local.get("quiescenceProbe") == "none" and
                            native["cleanupSeconds"] <= 16)
            if (outcome["conditionSha256"] != condition_digest(frozen) or
                    outcome["sourceSha256"] != source_sha or native["wholeProcessQuiescent"] is not True or
                    (native["cleanupSeconds"] > 15 and not release_poll) or (not ungraded and source_sha is None)):
                raise ValueError("matrix native condition/artifact/cleanup mismatch")
            passed = attempt["verdict"] == "passed"
            timing = attempt["time_to_verified_completion"]
            seconds = timing["value"]["seconds"] if passed and timing["status"] == "known" else None
            if passed != (outcome["status"] == "pass") or seconds != outcome["completionSeconds"]:
                raise ValueError("matrix ledger/native result mismatch")
            failures = []
            resolution_sha = None
            if hang:
                # Coordinator ruling (2027-01-02, grader r5.6): a candidate page that hangs its own load stays ungraded
                # after retries; on a sealed host (reference passed in the same seal) it scores as a fail, not missing.
                ungraded, failures = False, ["candidate-load-hang"]
            elif cloud_budget:
                attribution, resolution_sha = resolved_attribution(root, name, repeat, model, run)
                if attribution["cause"] != "model":
                    raise ValueError("non-model matrix failure requires corrected primary attempt")
                ungraded = False
                failures = ["budget-noncompletion"] + [m for m in failure_modes(attribution)
                                                       if m not in ("budget-noncompletion", "model-failure-unclassified")]
            elif not passed and not ungraded:
                attribution, resolution_sha = resolved_attribution(root, name, repeat, model, run)
                if attribution["cause"] != "model":
                    raise ValueError("non-model matrix failure requires corrected primary attempt")
                failures = failure_modes(attribution)
            if local and ((native.get("localInference", {}).get("release") or {}).get(
                    "ownedRequestsDrained") is not True and not supplemented_drain(root, name, ungraded) or
                    native["nativePrompts"] != 0 or
                    native.get("localInference", {}).get("synthetic") is True or
                    (ungraded and native.get("localInference", {}).get("synthetic") is not False)):
                raise ValueError("matrix local backend drain/prompt mismatch")
            local_state = {}
            if ungraded:
                budget = (native.get("partialBudgetExhausted") is True and
                    native["localInference"].get("attempts", 0) > 0 and native.get("stopReason") in (
                        "timeout", "broker:agent_action_budget", "broker:task_output_budget", "local_output_cap"))
                if budget:
                    failures = ["budget-noncompletion"]
                stop = str(native.get("stopReason"))
                slept = (outcome.get("hostSleepSuspectedSeconds") or 0) > 1
                reason = outcome.get("externalStopReason") or stop
                if stop == "runtime:local_output_cap" or native.get("stopReason") == "local_output_cap":
                    # Coordinator: the 16,384 output cap is our policy, not a model outcome -> unscored; under the
                    # disclosed 32,768-output condition a cap hit is runaway generation, a model failure.
                    if local.get("outputCap") == 32768:
                        budget, reason = True, "runaway generation: 32,768-token output cap reached"
                        failures = ["runaway-generation"]
                    else:
                        budget, reason = False, "output-cap policy: 16,384-token per-request output cap reached"
                elif local.get("inputBound") == "server-context-v20" and stop in (
                        "runtime:local_context_budget_token_guardrail", "runtime:local_native_context_budget"):
                    # Coordinator: a guardrail hit means the task does not fit; unscored (budget is the 1 h task budget).
                    budget, reason = False, (f"does not fit: served-context input guardrail reached "
                                             f"({local['serverContextTokens']} context - 16,384 output tokens)")
                elif local.get("inputBound") == "native-token-v19" and stop in (
                        "runtime:local_context_budget_token_guardrail", "runtime:local_native_context_budget"):
                    # home-strix-fullctx: no byte cap; the agreed native 229,376-token guardrail is a real budget.
                    budget, reason = False, "does not fit: native input-token guardrail reached (229,376; full-context condition)"
                elif stop == "runtime:local_context_budget" and local.get("inputBound") == TOKEN_INPUT_BOUND:
                    # The agreed 229,376-token input guardrail itself: a real budget noncompletion.
                    budget, reason = True, "local input-token guardrail reached (229,376 tokens)"
                    failures = ["budget-noncompletion"]
                elif stop == "runtime:local_context_budget" and home:
                    budget, reason = False, ("harness-cap: input-admission unavailable (192 KiB input-JSON cap "
                                             "frozen from the Mac split row), not a model budget")
                    if native["cleanupSeconds"] > 15:
                        reason += "; cleanup 15.2 s from the disclosed probe-none release poll (fixed 2bf8925)"
                elif stop == "runtime:local_context_budget":
                    # Harness limit (64 KiB JSON heuristic), far below the agreed token guardrail.
                    budget, reason = False, ("harness-cap: input-admission unavailable "
                                             "(64 KiB input-JSON cap), not a model budget")
                elif slept:
                    reason = f"environment: host sleep during inference ({stop})"
                local_state = {"outcome_state": "budget-censored" if budget else (
                    "environment-abort" if slept or (native.get("stopReason") == "external_cancel" and
                    outcome.get("externalStopReason")) else "unscored"),
                    "eligible": budget, "noncompletion_reason": reason}
            usage = ([event.get("usage") for event in native["localInference"]["events"]
                      if event["type"] == "local_request_finished"] if local else native["usage"])
            tokens = {}
            for key in ("inputTokens", "outputTokens"):
                values = [value.get(key) if isinstance(value, dict) else None
                          for value in usage] if isinstance(usage, list) else []
                tokens[key] = sum(values) if values and all(type(v) is int for v in values) else None
            nano = native.get("nanoAiu", nano_aiu(native))
            usage_rows = native["usage"] if isinstance(native.get("usage"), list) else None
            cost = (sum(nano) * 1e-9 * USD_PER_AI_CREDIT if not local and isinstance(nano, list) and nano and
                    usage_rows is not None and len(nano) == len(usage_rows) else None)
            breakdown = None
            if not local and isinstance(native.get("usage"), list) and native["usage"]:
                keys = ("inputTokens", "outputTokens", "cacheReadTokens", "cacheWriteTokens", "reasoningTokens")
                if all(type(row.get(key, 0)) is int for row in native["usage"] for key in keys):
                    total = lambda key: sum(row.get(key, 0) for row in native["usage"])
                    breakdown = {"uncached_input": total("inputTokens") - total("cacheReadTokens") - total("cacheWriteTokens"),
                                 "cache_read": total("cacheReadTokens"), "cache_write": total("cacheWriteTokens"),
                                 "output": total("outputTokens"), "reasoning": total("reasoningTokens")}
            records.append({"task": name, "repeat": logical_repeat, "model": model,
                **({"physical_repeat": repeat} if logical_repeat != repeat else {}),
                "deployment_class": byok["deployment_class"] if byok else
                    "self-hosted infrastructure" if home else "local laptop" if local else "cloud",
                **({"token_breakdown": breakdown} if breakdown else {}),
                "condition": frozen["condition"] + ("/byok/" + byok.get("condition", Path(root).name.removeprefix("mbr3-byok-")) if byok
                    else "") + ("/" + Path(root).name.removeprefix("mbr3-local-").removeprefix("mbr3-home-")
                    if local else "") + ("/split-v1" if not local and trial["bundle"]["agent"]["configuration"][
                    "value"].get("toolShape") == "split-v1" else ""), "tool_host": "local macOS MXC", "round": "v3",
                "family": family(name),
                "size": size(name), "resolved": passed,
                "completion_seconds": seconds, "tokens": tokens, "cost": 0.0 if local or byok else cost,
                **({"harness": byok["harness"], "parallel_tools": byok["parallelTools"]} if byok else {}),
                "peak_memory_bytes": None, "energy_joules": home_energy(native) if home else None,
                "request_metrics": request_metrics(native, local),
                "failure_modes": failures,
                **local_state,
                **({"tool_call_recovered": outcome["strict"]["recovered"]["status"] == "pass"}
                   if local and outcome.get("toolCallRecovered") else {}),
                **({"timing_excluded": "host-sleep"} if local and passed and
                   (outcome.get("hostSleepSuspectedSeconds") or 0) > 1 else {}),
                "ledger_source": str(Path(Path(root).name) / path.relative_to(root)),
                "ledger_sha256": hashlib.sha256(raw).hexdigest(),
                "ledger_chain_head": head, "condition_sha256": outcome["conditionSha256"],
                "source_sha256": source_sha,
                **({"attribution_resolution_sha256": resolution_sha} if resolution_sha else {}),
                "transport_source_sha256": condition_digest(frozen["source"]),
                "transport_owner_sha256": frozen["source"]["benchmarks/michael/local_transport/owner.mjs"]})
            observed.add(attempt_key)
    if selected is not None and observed != selected:
        raise ValueError("incomplete selected round-three cohort")
    if not records:
        raise ValueError("no completed round-three ledger records")
    return records


def variant_key(item):
    """Slot variant: a tool shape (split-v1) or a native-epoch variant (e.g. parallel-tools-v30); None is stock."""
    return item.get("toolShape") or item.get("variant")


def scheduled_attempts(parent, cohorts, aliases):
    """Expand published cohort schedules into logical attempt keys (task, repeat, model, variant).

    A single-repeat root (byok_cohort.py) may publish its logical repeat, slot variant and superseded slots in an
    admission.json bound by sha in its cohort entry; ledgers, verdicts and paths keep the physical repeat. Two roots claiming the same
    logical (task, repeat, model, variant) raise, unless the later cohort is a declared continuation."""
    alias_repeat, superseded_slots, expected = {}, [], set()
    for cohort in cohorts:
        alias = cohort["evidence_root"]
        if not isinstance(alias, str) or not re.fullmatch(r"mbr[3-7]-[a-z0-9.-]+", alias):
            raise ValueError("source epoch cohort alias denied")
        aliases.add(alias)
        raw = (parent / alias / "schedule.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != cohort["sha256"]:
            raise ValueError("source epoch cohort schedule mismatch")
        admission = {}
        if "admission" in cohort:
            admission_raw = (parent / alias / "admission.json").read_bytes()
            if hashlib.sha256(admission_raw).hexdigest() != cohort["admission"]["sha256"]:
                raise ValueError("source epoch cohort admission mismatch")
            admission = json.loads(admission_raw)
            if "repeatIndex" in admission:
                if type(admission["repeatIndex"]) is not int or admission["repeatIndex"] < 1:
                    raise ValueError("source epoch cohort repeat index denied")
                alias_repeat[alias] = admission["repeatIndex"]
        dropped = {(e["task"], e["repeat"], e["model"]) for e in admission.get("supersededSlots", [])}
        superseded_slots.extend({**e, "evidence_root": alias} for e in admission.get("supersededSlots", []))
        cohort_keys = set()
        for item in json.loads(raw):
            for model in item["models"]:
                if (item["task"], item["repeat"], model) in dropped:
                    continue  # disclosed: superseded by a successor-version rerun in another cohort
                if alias in alias_repeat and item["repeat"] != 1:
                    raise ValueError("source epoch repeat index requires a single-repeat cohort")
                # A tool-shape variant (split-v1) or a native-epoch variant (parallel-tools-v30) is a separate
                # condition, never a duplicate of the stock slot. Two roots claiming the same logical repeat collide.
                key = (item["task"], alias_repeat.get(alias, item["repeat"]), model,
                       variant_key(item) or admission.get("variant"))
                if key in cohort_keys or (key in expected and not cohort.get("continues")):
                    raise ValueError("duplicate source epoch scheduled attempt")
                cohort_keys.add(key)
        if cohort.get("continues") and not cohort_keys <= expected:
            raise ValueError("continuation cohort adds unscheduled attempts")
        expected |= cohort_keys
    return alias_repeat, superseded_slots, expected


def epoch_records(plan_path):
    """Resolve only the published recovery plan; outcomes still come from verified ledgers."""
    plan = json.loads(Path(plan_path).read_bytes())
    paths = [ROOT / "benchmarks/michael/local_transport" / name for name in (
        "mbr3-tooltip-verification.json", "mbr3-parity-verification.json",
        "mbr3-discovery-verification.json", "mbr3-expanded-verification.json",
        "mbr3-cloud-verification.json", "mbr3-final-verification.json", "mbr3-cloud-v2-verification.json",
        "mbr3-cloud-v3-verification.json")]
    matches = [path for path in paths if path.is_file() and
               json.loads(path.read_bytes()).get("primaryPlan") == plan]
    if len(matches) != 1:
        raise ValueError("source epoch plan differs from published verification")
    verification_path = matches[0]
    if "paritySweepSha256" in plan:
        sweep = verification_path.with_name("mbr3-discovery-parity.json")
        if hashlib.sha256(sweep.read_bytes()).hexdigest() != plan["paritySweepSha256"]:
            raise ValueError("source epoch parity sweep mismatch")
    parent = Path(plan_path).parent.parent
    if hashlib.sha256((parent / "mbr3-v1/schedule.json").read_bytes()).hexdigest() != plan["scheduleSha256"]:
        raise ValueError("source epoch schedule mismatch")
    selections = {}
    labels = {}
    alias_variant = {}
    aliases = {"mbr3-v1", "mbr3-tooltip-v2", "mbr3-parity-v3", "mbr3-discovery-v4"}
    alias_repeat, superseded_slots, expected = scheduled_attempts(parent, plan.get("cohortSchedules", []), aliases)
    for row in plan["attempts"]:
        alias = row["evidence_root"]
        if alias not in aliases:
            raise ValueError("source epoch evidence alias denied")
        key = row["task"], row["repeat"], row["model"], variant_key(row)
        alias_variant[alias] = row.get("variant")
        if key in labels:
            raise ValueError("duplicate source epoch attempt")
        # Selections are root-local (physical repeat); labels are logical.
        selections.setdefault(alias, set()).add((row["task"], 1 if alias in alias_repeat else row["repeat"], row["model"]))
        labels[key] = row["source_epoch"]
    priors = plan.get("excluded_priors", [plan["excluded_prior"]] if "excluded_prior" in plan else [])
    # A scheduled slot is complete when it is a primary attempt or a disclosed, attributed exclusion.
    excluded_keys = {(p["task"], p["repeat"], p["model"], variant_key(p)) for p in priors
                     if p.get("closesScheduledSlot")}
    if "cohortSchedules" in plan and (set(labels) | excluded_keys != expected or set(labels) & excluded_keys):
        raise ValueError("incomplete source epoch cohort selection")
    safe_priors = []
    for prior in priors:
        alias = prior.get("evidence_root", "mbr3-v1")
        if alias not in aliases:
            raise ValueError("source epoch prior alias denied")
        prior_root = parent / alias
        physical = prior.get("physicalRepeat", prior["repeat"])
        outcome_path = prior_root / "trials" / prior["task"] / f"repeat-{physical}" / prior["model"] / "outcome.json"
        attribution_path = prior_root / "attribution" / prior["task"] / f"repeat-{physical}" / prior["model"] / "attribution.json"
        cause = json.loads(attribution_path.read_bytes())["cause"]
        if cause == "unresolved" and prior.get("taskAdjudication"):
            adjudication_path = ROOT / "benchmarks/michael/curriculum" / prior["taskAdjudication"]["file"]
            adjudication = json.loads(adjudication_path.read_bytes())
            if (hashlib.sha256(adjudication_path.read_bytes()).hexdigest() != prior["taskAdjudication"]["sha256"] or
                    adjudication.get("cause") != "task" or adjudication.get("originalPanelSha256") !=
                    prior["attributionSha256"] or adjudication.get("outcomeSha256") != prior["outcomeSha256"]):
                raise ValueError("source epoch task adjudication mismatch")
            cause = "task"
        allowed = ("harness", "task", "unresolved") if prior.get("closesScheduledSlot") else ("harness",)
        # A superseded ungraded attempt (rerun in a continuing cohort) never carries a grade, so an
        # unresolved panel on it cannot hide a model result.
        superseded = (not prior.get("closesScheduledSlot") and prior.get("supersededBy") in aliases and
                      json.loads(outcome_path.read_bytes()).get("status") == "ungraded")
        if superseded and cause == "unresolved":
            cause = "harness"
        if (hashlib.sha256(outcome_path.read_bytes()).hexdigest() != prior["outcomeSha256"] or
                hashlib.sha256(attribution_path.read_bytes()).hexdigest() != prior["attributionSha256"] or
                cause not in allowed or (cause == "unresolved" and not prior.get("pendingAdjudication"))):
            raise ValueError("source epoch prior attribution mismatch")
        safe_priors.append({
            "task": prior["task"], "model": prior["model"], "round": "v3",
            "status": {"harness": "ungraded", "task": "task-caused"}.get(cause, "excluded-pending-adjudication"),
            "closes_scheduled_slot": bool(prior.get("closesScheduledSlot")),
            "failure_modes": prior.get("failure_modes", ["harness-error"]),
            "provenance": {"attribution_sha256": prior["attributionSha256"],
                           "outcome_sha256": prior["outcomeSha256"],
                           "cutoff": prior.get("cutoff", "harness"),
                           "excluded_from_task_failures": True},
        })
    records = []
    for alias, selected in selections.items():
        safety_path = parent / alias / "safety.json"
        safety_bytes = safety_path.read_bytes()
        safety = json.loads(safety_bytes)
        for row in ledger_records(parent / alias, selected=selected,
                                  **({"repeat_index": alias_repeat[alias]} if alias in alias_repeat else {})):
            epoch = labels[row["task"], row["repeat"], row["model"],
                           "split-v1" if row["condition"].endswith("/split-v1") else alias_variant.get(alias)]
            if row["transport_owner_sha256"] != plan["source_epochs"][epoch]["ownerSha256"]:
                raise ValueError("source epoch native owner mismatch")
            if (hashlib.sha256(safety_bytes).hexdigest() != plan["source_epochs"][epoch]["safetySha256"] or
                    safety.get("passed") is not True or
                    row["transport_source_sha256"] != condition_digest(safety["source"])):
                raise ValueError("source epoch full native source/safety mismatch")
            row["condition"] += "/" + epoch
            records.append(row)
    source = {"path": str(verification_path.relative_to(ROOT)),
              "sha256": hashlib.sha256(verification_path.read_bytes()).hexdigest(),
              "role": "Published native source epochs and complete logical-attempt selection",
              "prior_attempts": safe_priors,
              **({"superseded_slots": superseded_slots} if superseded_slots else {})}
    return records, source


def sealed_epoch_records(path):
    """Reproduce published cohorts without depending on the executor's owned state."""
    data = json.loads(path.read_bytes())
    filename = data["archiveFile"]
    if Path(filename).name != filename or not filename.endswith(".tar.gz"):
        raise ValueError("matrix archive filename denied")
    archive_path = path.with_name(filename)
    with archive_path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != data["archiveSha256"]:
            raise ValueError("matrix epoch archive mismatch")
    found, total = set(), 0
    with tempfile.TemporaryDirectory(prefix="michael-matrix-") as directory:
        root = Path(directory)
        with tarfile.open(archive_path, "r|gz") as archive:
            for member in archive:
                relative = PurePosixPath(member.name)
                total += member.size
                if (not relative.parts or relative.is_absolute() or ".." in relative.parts or "\\" in member.name or
                        str(relative) != member.name or not member.isfile() or member.name in found or
                        member.name not in data["members"] or not 0 <= member.size <= 16777216 or total > 1073741824):
                    raise ValueError("matrix epoch archive member denied")
                raw = archive.extractfile(member).read()
                if hashlib.sha256(raw).hexdigest() != data["members"][member.name]:
                    raise ValueError("matrix epoch archived member mismatch")
                target = root.joinpath(*relative.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                found.add(member.name)
        if found != set(data["members"]) or data["primaryPlanPath"] not in found:
            raise ValueError("matrix epoch archive incomplete")
        records, epoch_source = epoch_records(root / data["primaryPlanPath"])
        for alias in data.get("localRunRoots", []):
            if Path(alias).name != alias or not alias.startswith(("mbr3-local-", "mbr3-home-")):
                raise ValueError("matrix local archive alias denied")
            local = ledger_records(root / alias)
            if any(row["deployment_class"] != ("self-hosted infrastructure" if alias.startswith("mbr3-home-")
                                               else "local laptop") for row in local):
                raise ValueError("matrix local archive condition mismatch")
            records.extend(local)
    sources = [epoch_source, {"path": str(path.relative_to(ROOT)),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "role": "Sealed round-three ledger/artifact/native-metadata archive index"},
        {"path": str(archive_path.relative_to(ROOT)), "sha256": data["archiveSha256"],
         "role": "Validated ledger chains and exact artifacts; native terminal is an explicit safe projection"}]
    return records, sources


def unique_logical_attempts(records):
    """One logical attempt per (task, repeat, model, condition) across roots."""
    keys = [(row["task"], row["repeat"], row["model"], row["condition"]) for row in records]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate logical attempt across roots")
    return records


def sealed_local_records(path):
    """Local-laptop windows sealed separately; never mixed into cloud cells."""
    data = json.loads(path.read_bytes())
    archive_path = path.with_name(data["archiveFile"])
    if Path(data["archiveFile"]).name != data["archiveFile"]:
        raise ValueError("matrix archive filename denied")
    with archive_path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != data["archiveSha256"]:
            raise ValueError("matrix local archive mismatch")
    records = []
    with tempfile.TemporaryDirectory(prefix="michael-local-") as directory:
        root = Path(directory)
        found = set()
        with tarfile.open(archive_path, "r|gz") as archive:
            for member in archive:
                relative = PurePosixPath(member.name)
                if (relative.is_absolute() or ".." in relative.parts or not member.isfile() or
                        member.name not in data["members"] or member.name in found):
                    raise ValueError("matrix local archive member denied")
                raw = archive.extractfile(member).read()
                if hashlib.sha256(raw).hexdigest() != data["members"][member.name]:
                    raise ValueError("matrix local archived member mismatch")
                target = root.joinpath(*relative.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                found.add(member.name)
        if found != set(data["members"]):
            raise ValueError("matrix local archive incomplete")
        excluded = []
        for alias in data["localRunRoots"]:
            # A Copilot CLI BYOK root is identified by its sealed descriptor (later epochs use mbr6-/mbr7- aliases).
            byok_alias = alias.startswith("mbr3-byok-") or f"{alias}/byok.json" in data["members"]
            if Path(alias).name != alias or not (alias.startswith(("mbr3-local-", "mbr3-home-")) or byok_alias):
                raise ValueError("matrix local archive alias denied")
            exclude = set()
            for candidate in sorted((ROOT / "benchmarks/michael/curriculum").glob("MBR3-*-task-adjudication.json")):
                receipt = json.loads(candidate.read_bytes())
                if receipt.get("evidence_root") != alias:
                    continue
                # BYOK roots keep the native batch layout <task>/repeat-N/<model> (no trials/ level).
                run = (root / alias / ("" if byok_alias else "trials") / receipt["task"] / f"repeat-{receipt['repeat']}" /
                       receipt["model"])
                if (receipt.get("cause") != "task" or receipt.get("counts_as_model_failure") is not False or
                        receipt.get("outcomeSha256") != hashlib.sha256((run / "outcome.json").read_bytes()).hexdigest() or
                        receipt.get("graderReportSha256") != hashlib.sha256(
                            (run / "independent-grader/report.json").read_bytes()).hexdigest()):
                    raise ValueError("local task adjudication mismatch")
                exclude.add((receipt["task"], receipt["repeat"], receipt["model"]))
                states = Ledger(run.parent / "ledger.jsonl")._read(io.BytesIO((run.parent / "ledger.jsonl").read_bytes()))[0]
                frozen = states[receipt["model"]]["bundle"]["agent"]["configuration"]["value"]["condition"]
                excluded.append({"task": receipt["task"], "model": receipt["model"], "round": alias,
                                 "condition": frozen + ("/byok/" + json.loads((root / alias / "byok.json").read_bytes()).get(
                                     "condition", alias.removeprefix("mbr3-byok-")) if byok_alias else
                                     "/" + alias.removeprefix("mbr3-local-").removeprefix("mbr3-home-")),
                                 "status": "task-caused", "closes_scheduled_slot": True, "failure_modes": ["task-caused"],
                                 "label": receipt.get("label"), "adjudication": candidate.name,
                                 "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest()})
            local = ledger_records(root / alias, exclude=exclude)
            if byok_alias:
                expected = json.loads((root / alias / "byok.json").read_bytes())["deployment_class"]
            else:
                expected = "self-hosted infrastructure" if alias.startswith("mbr3-home-") else "local laptop"
            if any(row["deployment_class"] != expected or byok_alias != ("harness" in row)
                   for row in local):
                raise ValueError("matrix local archive condition mismatch")
            records.extend(local)
    # One logical attempt per (task, repeat, model, condition): single-repeat roots that share a condition must publish
    # distinct repeat indexes (byok.json "repeatIndex").
    unique_logical_attempts(records)
    return records, [{"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "role": "Sealed local-laptop windows (metadata-only terminal projection)",
                      **({"prior_attempts": excluded} if excluded else {})},
                     {"path": str(archive_path.relative_to(ROOT)), "sha256": data["archiveSha256"],
                      "role": "Local ledgers, artifacts, post-release reports and attributions"}]


def default_records():
    records, sources = seed()
    for name in ("MBR3-cloud-v3-verification.json", "MBR3-cloud-v2-verification.json", "MBR3-verification.json", "MBR3-cloud-verification.json",
                 "MBR3-core-verification.json"):
        path = ROOT / "benchmarks/michael/curriculum" / name
        if path.is_file():
            additional, evidence = sealed_epoch_records(path)
            records.extend(additional)
            sources.extend(evidence)
            break
    local = ROOT / "benchmarks/michael/curriculum/MBR3-local-verification.json"
    if local.is_file():
        additional, evidence = sealed_local_records(local)
        records.extend(additional)
        sources.extend(evidence)
    return records, sources


def build(records, *, threshold=0.8, minimum_n=5, objective="fastest"):
    if not 0 < threshold < 1 or minimum_n < 1 or objective not in ("fastest", "cheapest"):
        raise ValueError("invalid declared routing policy")
    groups = {}
    targets = {}
    columns = set()
    seen = set()
    seen_ledgers = set()
    unscored = []
    for row in records:
        key = row["condition"], row["model"], row["task"], row["repeat"]
        if key in seen or type(row["resolved"]) is not bool or row["deployment_class"] not in CLASSES:
            raise ValueError("duplicate/invalid observed record")
        if any(v is not None and (type(v) not in (int, float) or not isfinite(v) or v < 0)
               for v in (row["cost"], row["peak_memory_bytes"], row["energy_joules"])):
            raise ValueError("invalid observed measurement")
        if any(v is not None and (type(v) is not int or v < 0) for v in row["tokens"].values()):
            raise ValueError("invalid observed tokens")
        if any(mode not in FAILURE_MODES for mode in row["failure_modes"]):
            raise ValueError("invalid controlled failure mode")
        seen.add(key)
        if row.get("ledger_sha256"):
            identity = row["ledger_sha256"], row["model"], row["task"], row["repeat"]
            if identity in seen_ledgers:
                raise ValueError("duplicate matrix ledger slot across conditions")
            seen_ledgers.add(identity)
        target = row["condition"] + ":" + row["model"]
        info = {"model": row["model"], "deployment_class": row["deployment_class"],
                "condition": row["condition"], "tool_host": row["tool_host"]}
        if target in targets and targets[target] != info:
            raise ValueError("target deployment changed within condition")
        targets[target] = info
        column = row["family"] + " × " + row["size"]["tier"]
        if row["size"]["tier"] not in ("small", "medium", "large"):
            raise ValueError("invalid agent-native size tier")
        columns.add(column)
        if row.get("eligible") is False:
            if row["resolved"] or row["completion_seconds"] is not None or row.get(
                    "outcome_state") not in ("environment-abort", "unscored"):
                raise ValueError("invalid unscored physical attempt")
            unscored.append(row)
            continue
        groups.setdefault((target, column), []).append(row)
    cells = {target: {} for target in sorted(targets)}
    for (target, column), rows in sorted(groups.items()):
        successes = sum(r["resolved"] for r in rows)
        times = [r["completion_seconds"] for r in rows if r["resolved"] and not r.get("timing_excluded")]
        excluded_times = sum(1 for r in rows if r["resolved"] and r.get("timing_excluded"))
        if any(r.get("timing_excluded") and (not r["resolved"] or r["completion_seconds"] is None) for r in rows):
            raise ValueError("timing exclusion requires a verified success")
        if any(type(t) not in (int, float) or not isfinite(t) or t < 0 for t in times):
            raise ValueError("success without verified completion")
        def measured(key):
            values = [r[key] for r in rows]
            return {"status": "unknown", "value": None} if any(v is None for v in values) else {
                "status": "known", "value": max(values) if key == "peak_memory_bytes" else sum(values)}
        tokens = {}
        for key in ("inputTokens", "outputTokens"):
            values = [r["tokens"][key] for r in rows]
            tokens[key] = None if any(v is None for v in values) else sum(values)
        cells.setdefault(target, {})[column] = {
            "n": len(rows), "tasks": len({r["task"] for r in rows}), "successes": successes,
            "success_rate": successes / len(rows), "wilson_ci95": list(wilson(successes, len(rows))),
            "verified_time_n": len(times), "median_verified_seconds": median(times) if times else None,
            **({"timing_excluded_n": excluded_times} if excluded_times else {}),
            "tokens": tokens, "cost": measured("cost"), "peak_memory_bytes": measured("peak_memory_bytes"),
            "energy_joules": measured("energy_joules"),
            "failure_modes": dict(sorted(Counter(mode for r in rows for mode in set(r["failure_modes"])).items())),
            "provenance": [{"task": r["task"], "repeat": r["repeat"], "round": r["round"],
                "condition_sha256": r["condition_sha256"], "source_sha256": r["source_sha256"],
                "ledger_source": r["ledger_source"], "ledger_sha256": r.get("ledger_sha256"),
                "ledger_chain_head": r.get("ledger_chain_head"), "size": r["size"],
                **({"attribution_resolution_sha256": r["attribution_resolution_sha256"]}
                   if "attribution_resolution_sha256" in r else {}),
                **({key: r[key] for key in ("outcome_state", "noncompletion_reason")}
                   if "outcome_state" in r else {})} for r in rows],
        }
    recommendations = {}
    for column in sorted(columns):
        if column.startswith(ANCHOR_FAMILY):
            recommendations[column] = {"status": "not routed (public anchor)", "target": None,
                                       "provisional": {"status": "not routed (public anchor)", "target": None}}
            continue
        eligible = []
        for target, target_cells in cells.items():
            cell = target_cells.get(column)
            if not cell or cell["n"] < minimum_n or cell["wilson_ci95"][0] < threshold:
                continue
            score = cell["median_verified_seconds"] if objective == "fastest" else (
                cell["cost"]["value"] / cell["n"] if cell["cost"]["status"] == "known" else None)
            if score is not None:
                eligible.append((score, target))
        recommendations[column] = {"status": "recommended" if eligible else "insufficient evidence",
            "target": min(eligible)[1] if eligible else None,
            "provisional": pooled.provisional([(target, target_cells[column])
                for target, target_cells in cells.items() if column in target_cells])}
    return {"schema_version": 1, "targets": targets, "columns": sorted(columns), "cells": cells,
        **({"unscored_attempts": unscored} if unscored else {}),
        "routing_policy": {"objective": objective, "minimum_n": minimum_n, "lower_ci_threshold": threshold,
                           "provisional": pooled.PROVISIONAL},
        "recommendations": recommendations,
        "size_policy": {"small": "oracle diff <=1 file and <=100 changed lines",
            "medium": "oracle diff <=4 files and <=400 changed lines", "large": "otherwise",
            "limits": "Declared heuristic, not measured human effort; base/oracle only, not subject outcome."},
        "limits": "Condition-separated retrospective cells; repeated tasks are correlated. "
            "Cloud denotes inference deployment, not tool execution location. Unknown cost/energy/memory are not zero."}


def validate(value):
    required = json.loads((HERE / "schema.json").read_text())["required"]
    if not set(required) <= set(value) <= set(required) | {"unscored_attempts", "pooled_routing"} or value["schema_version"] != 1:
        raise ValueError("matrix schema fields")
    if set(value["targets"]) != set(value["cells"]) or sorted(value["recommendations"]) != value["columns"]:
        raise ValueError("matrix schema target/column alignment")
    for target in value["targets"].values():
        if target["deployment_class"] not in CLASSES:
            raise ValueError("matrix schema deployment")
    for row in value.get("unscored_attempts", []):
        if (row.get("eligible") is not False or row.get("resolved") is not False or
                row.get("completion_seconds") is not None or row.get("outcome_state") not in (
                    "environment-abort", "unscored")):
            raise ValueError("matrix schema unscored physical attempt")
    for target_cells in value["cells"].values():
        for column, cell in target_cells.items():
            if column not in value["columns"] or type(cell["n"]) is not int or cell["n"] < 1:
                raise ValueError("matrix schema sample count")
            if not 0 <= cell["successes"] <= cell["n"] or not 0 <= cell["wilson_ci95"][0] <= cell["wilson_ci95"][1] <= 1:
                raise ValueError("matrix schema rates")
            if cell["success_rate"] != cell["successes"] / cell["n"] or len(cell["provenance"]) != cell["n"]:
                raise ValueError("matrix schema observed counts")
            for key in ("cost", "peak_memory_bytes", "energy_joules"):
                measured = cell[key]
                if measured["status"] not in ("known", "unknown") or (
                    measured["status"] == "unknown" and measured["value"] is not None) or (
                    measured["status"] == "known" and (type(measured["value"]) not in (int, float) or
                        not isfinite(measured["value"]) or measured["value"] < 0)):
                    raise ValueError("matrix schema unknown measurement")
            if cell["verified_time_n"] + cell.get("timing_excluded_n", 0) != cell["successes"] or (
                cell["verified_time_n"] == 0 and cell["median_verified_seconds"] is not None):
                raise ValueError("matrix schema verification time")
            if any(mode not in FAILURE_MODES or type(n) is not int or not 1 <= n <= cell["n"]
                   for mode, n in cell["failure_modes"].items()):
                raise ValueError("matrix schema failure modes")


def markdown(value):
    lines = ["# Delegation matrix", "", "Generated from verified ledger-derived records; do not hand-edit.",
        "Rows are inference targets and frozen conditions. Tools remain on the indicated host.",
        "Unobserved deployment classes have no invented cells. Repeated exposure and sparse samples limit routing.", "",
        "| Target / condition | Deployment | Family × size | n | Success (95% Wilson) | Median verified s | Input / output tokens | Cost; peak memory; energy | Failure modes |",
        "|---|---|---|---:|---|---:|---:|---|---|"]
    for target, cells in value["cells"].items():
        for column, cell in cells.items():
            info = value["targets"][target]
            lo, hi = cell["wilson_ci95"]
            tokens = " / ".join("unknown" if v is None else f"{v:,}" for v in cell["tokens"].values())
            measured = "; ".join(str(cell[k]["value"]) if cell[k]["status"] == "known" else "unknown"
                for k in ("cost", "peak_memory_bytes", "energy_joules"))
            time = "unknown" if cell["median_verified_seconds"] is None else f"{cell['median_verified_seconds']:.2f}"
            if cell.get("timing_excluded_n"):
                time += f" ({cell['timing_excluded_n']} host-sleep timing excluded)"
            failures = "; ".join(f"{mode} ×{n}" for mode, n in cell["failure_modes"].items()) or "none observed"
            lines.append(f"| {target} | {info['deployment_class']} | {column} | {cell['n']} | "
                f"{cell['successes']}/{cell['n']} ({lo:.1%}–{hi:.1%}) | {time} | {tokens} | {measured} | {failures} |")
    policy = value["routing_policy"]
    lines += ["", "## Derived routing", "",
        f"Objective: {policy['objective']}; minimum n={policy['minimum_n']}; "
        f"95% lower bound ≥{policy['lower_ci_threshold']:.0%}. No fallback model is invented.",
        "Provisional tier (weaker, not established): n≥6 across ≥2 tasks, point success ≥90%, "
        "95% lower bound ≥50%; fastest, reliability-first tie-break.",
        "", "| Family × size | Established | Provisional |", "|---|---|---|"]
    for column, recommendation in value["recommendations"].items():
        provisional = recommendation["provisional"]
        lines.append(f"| {column} | {recommendation['target'] or recommendation['status']} | "
                     f"{provisional['target'] or provisional['status']} |")
    if value.get("unscored_attempts"):
        lines += ["", "## Unscored physical attempts", "",
            "Retained but excluded from success denominators and routing. Budget-censored "
            "noncompletion instead counts in its condition's denominator, never as verified completion.",
            "", "| Target / condition | Task | Outcome | Reason |",
            "|---|---|---|---|"]
        for row in value["unscored_attempts"]:
            reason = str(row["noncompletion_reason"]).replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {row['condition']}:{row['model']} | {row['task']} | "
                         f"{row['outcome_state']} | {reason} |")
    lines += ["", "## Provenance and prior attempts", "",
        "Selection/provenance is not a failure mode. Per-cell JSON provenance binds the exact ledger, "
        "chain head, frozen condition and artifact hashes. Native measurements come from the sealed index.",
        "The following deterministically attributed prior attempts are excluded from primary cell denominators.",
        "", "| Task | Target | Round | Status | Failure modes |", "|---|---|---|---|---|"]
    for source in value.get("sources", []):
        for row in source.get("prior_attempts", []):
            modes = "; ".join(f"{mode} ×1" for mode in row["failure_modes"])
            lines.append(f"| {row['task']} | {row['model']} | {row['round']} | {row['status']} | {modes} |")
    if value.get("pooled_routing"):
        lines += pooled.markdown(value["pooled_routing"])
    lines += ["", "## Size and limits", "", json.dumps(value["size_policy"], sort_keys=True), "", value["limits"], ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, action="append", default=[],
                        help="Round-three evidence root containing trials/*/repeat-*/ledger.jsonl")
    parser.add_argument("--source-epoch-plan", type=Path,
                        help="Published tooltip-recovery primary-plan.json; requires complete selected slots")
    args = parser.parse_args()
    records, sources = seed() if args.run_root or args.source_epoch_plan else default_records()
    for root in args.run_root:
        records.extend(ledger_records(root))
    if args.source_epoch_plan:
        selected, source = epoch_records(args.source_epoch_plan)
        records.extend(selected)
        sources.append(source)
    value = build(records)
    value["pooled_routing"] = pooled.pooled(records)
    value["sources"] = sources
    validate(value)
    (HERE / "matrix.json").write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
    (HERE / "matrix.md").write_text(markdown(value))


if __name__ == "__main__":
    main()
