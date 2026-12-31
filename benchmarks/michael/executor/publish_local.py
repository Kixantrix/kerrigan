"""Seal local-laptop windows: ledgers, artifacts, reports, attributions and a metadata-only terminal projection."""
import gzip, hashlib, io, json, sys, tarfile
from pathlib import Path
sys.path.insert(0, "/Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma")
from benchmarks.michael.matrix import generate
OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
DEST = generate.ROOT / "benchmarks/michael/curriculum"
ALIASES = sys.argv[1:]
sha = lambda b: hashlib.sha256(b).hexdigest()
enc = lambda v: (json.dumps(v, sort_keys=True, separators=(",", ":")) + "\n").encode()
members, projections = {}, []
KEEP = ("stopReason", "activeSeconds", "partialBudgetExhausted", "cleanupSeconds", "wholeProcessQuiescent",
        "nativePrompts", "nativeStarts", "requestedModel", "observedModel", "actionBytes", "scratch", "localInference")
BYOK_KEEP = ("/ledger.jsonl", "/seal.json", "/safety.json", "/outcome.json", "/collected-source.bin",
             "/independent-grader/report.json")


def byok_root(alias):
    """Copilot CLI BYOK cohort (byok_cohort.py): native batch layout <task>/repeat-N/<model>; byok.json describes the
    harness. Terminals are projected like cloud native ones (usage rows kept; messages/requests excluded)."""
    root = OWNED / alias
    members[f"{alias}/byok.json"] = (root / "byok.json").read_bytes()
    members[f"{alias}/cohort.log"] = (root / "cohort.log").read_bytes()
    for name in ("schedule-queue.json", "queue.claims"):  # shared work-queue scheduling record, when used
        if (root / name).exists():
            members[f"{alias}/{name}"] = (root / name).read_bytes()
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if not path.is_file() or "/source-snapshot/" in rel or rel.startswith("STOP"):
            continue
        judged = rel.split("/")[0].startswith("attribution")  # attribution/ plus preserved attempts (attribution-aN-*)
        if judged and not rel.endswith(("/attribution.json", "/judge-panel.json")):
            continue  # judge sessions' internals stay in the owned state; the verdict file is the evidence
        if judged and rel.endswith(("/attribution.json", "/judge-panel.json")) or \
                rel.endswith(BYOK_KEEP) or rel.endswith("/host-sleep.json"):
            members[f"{alias}/{rel}"] = path.read_bytes()
        elif rel.endswith("/receipt/terminal.json"):
            raw = path.read_bytes(); value = json.loads(raw)
            projection = {k: value[k] for k in KEEP if k in value}
            counters = ("model", "inputTokens", "outputTokens", "reasoningTokens", "cacheReadTokens", "cacheWriteTokens")
            projection["usage"] = [{k: row[k] for k in counters if k in row} for row in value["usage"]] \
                if isinstance(value.get("usage"), list) else "unknown"
            projection.update(projection="Metadata allowlist; messages/requests/raw streams excluded.", rawTerminalSha256=sha(raw))
            members[f"{alias}/{rel}"] = enc(projection)
            projections.append({"path": f"{alias}/{rel}", "rawSha256": sha(raw), "projectionSha256": sha(members[f"{alias}/{rel}"])})
        elif rel.endswith("/config.json") and "/byok-state/" not in rel:
            # Run config minus host paths/secrets: only the BYOK provider block and the policy digest.
            value = json.loads(path.read_bytes())
            members[f"{alias}/{rel}"] = enc({"byok": value.get("byok"), "taskPolicySha256": value.get("taskPolicySha256"),
                                              "model": value.get("model")})


for alias in ALIASES:
    root = OWNED / alias
    if alias.startswith("mbr3-byok-") or (root / "byok.json").exists():  # BYOK roots carry their descriptor
        byok_root(alias)
        continue
    for name in ("condition.json", "schedule.json", "release.json", "controller.json"):
        members[f"{alias}/{name}"] = (root / name).read_bytes()
    if (root / "clearance.json").exists() or not alias.startswith("mbr3-home-"):  # home boxes have no Mac clearance
        members[f"{alias}/clearance.json"] = (root / "clearance.json").read_bytes()
    for name in ("release-supplement.json", "post-release-annotations.json", "client-timeout-control-proof.json"):
        if (root / name).exists():
            members[f"{alias}/{name}"] = (root / name).read_bytes()
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if not path.is_file():
            continue
        if rel.startswith("trials/") and (rel.endswith(("/ledger.jsonl", "/outcome.json", "/local-outcome.json",
                "/collected-source.bin", "/independent-grader/report.json"))):
            members[f"{alias}/{rel}"] = path.read_bytes()
        elif rel.startswith("attribution/") and rel.endswith("/attribution.json"):
            members[f"{alias}/{rel}"] = path.read_bytes()
        elif rel.startswith("trials/") and rel.endswith("/receipt/terminal.json"):
            raw = path.read_bytes(); value = json.loads(raw)
            projection = {k: value[k] for k in KEEP if k in value}
            projection["usage"] = "local: see localInference request events"
            projection.update(projection="Metadata allowlist; messages/requests/raw streams excluded.", rawTerminalSha256=sha(raw))
            members[f"{alias}/{rel}"] = enc(projection)
            projections.append({"path": f"{alias}/{rel}", "rawSha256": sha(raw), "projectionSha256": sha(members[f"{alias}/{rel}"])})
buffer = io.BytesIO()
with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0) as compressed:
    with tarfile.open(fileobj=compressed, mode="w") as archive:
        for name, raw in sorted(members.items()):
            info = tarfile.TarInfo(name); info.mode, info.size, info.mtime = 0o600, len(raw), 0
            archive.addfile(info, io.BytesIO(raw))
data = buffer.getvalue()
index = {"schema_version": 1, "archiveFile": "MBR3-local-evidence.tar.gz", "archiveSha256": sha(data),
         "localRunRoots": ALIASES, "members": {n: sha(r) for n, r in sorted(members.items())},
         "nativeTerminalProjections": projections,
         "scope": "Local-laptop and home-lab (self-hosted) windows; every physical attempt retained. Harness/environment faults are unscored."}
(DEST / "MBR3-local-evidence.tar.gz").write_bytes(data)
(DEST / "MBR3-local-verification.json").write_bytes(enc(index))
print("sealed local", len(members), "members", len(data), "bytes")
