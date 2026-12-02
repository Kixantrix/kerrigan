"""Grade a remote window whose release.json is unproven, using its approved, disclosed release-supplement.json
(release.json stays unchanged; the supplement must name its exact sha256)."""
import hashlib, json, sys, datetime
from pathlib import Path
from benchmarks.michael.local_transport import local_trial
root = Path(sys.argv[1])
release = json.loads((root / "release-supplement.json").read_bytes())
assert hashlib.sha256((root / "release.json").read_bytes()).hexdigest() in release["supplements"]
model = json.loads((root / "condition.json").read_bytes())["model"]
done = []
for row in json.loads((root / "schedule.json").read_bytes()):
    run = root / row["slot"] / model
    if (run / "local-outcome.json").exists():
        if not (run / "outcome.json").exists():
            local_trial.finalize(root / row["slot"], release)
        done.append(json.loads((run / "outcome.json").read_bytes()))
        print(row["task"], done[-1]["status"], done[-1].get("counts"), flush=True)
with (root / "finalized.json").open("x") as f:
    json.dump({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "outcomes": done,
               "release": "release-supplement.json (approved disclosed supplement; release.json unchanged)"}, f)
