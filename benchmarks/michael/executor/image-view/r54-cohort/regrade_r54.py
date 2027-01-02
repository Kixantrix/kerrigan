"""Information-only regrade (coordinator, 2027-01-02): preserved outputs of the retired airball-shared-switch (v1) and
voxel-ring-occlusion-v2 graded against their successors airball-shared-switch-v2 / voxel-ring-occlusion-v3 at native
r54. Non-scoring: reports are written under <root>/regrade-r54/<new task>/<model>/ and never replace the originals.
usage: regrade_r54.py OUT.json   (run with cwd/PYTHONPATH = the r54 worktree, Colima grader)"""
import glob, json, sys
from pathlib import Path

sys.path.insert(0, "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/nv31r54")
from benchmarks.michael.replay_trial import curriculum as native  # noqa: E402

OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
SUCCESSOR = {"airball-shared-switch": "airball-shared-switch-v2", "voxel-ring-occlusion-v2": "voxel-ring-occlusion-v3"}
ROOTS = ["mbr7-v31r5b-vision-nano-crucible-high-img", "mbr7-v31r5b-vision-glimmer-r9700-medium-img",
         "mbr7-v31-nano-fracE-vis-high-img", "mbr7-v31-nano-fracE-vis-high-img-r2", "mbr7-v31-nano-crucible-high-img-ctl",
         *sorted(Path(p).name for p in glob.glob(str(OWNED / "mbr7-v31-cloud-img-*")))]
rows = []
for root in ROOTS:
    for old, new in SUCCESSOR.items():
        for src in sorted(glob.glob(str(OWNED / root / "**" / old / "repeat-1" / "*" / "collected-source.bin"), recursive=True)):
            src = Path(src); model = src.parent.name
            original = json.loads((src.parent / "independent-grader/report.json").read_bytes())
            folder = OWNED / root / "regrade-r54" / new / model
            report_path = folder / "independent-grader/report.json"
            if not report_path.exists():
                try:
                    native.offline(OWNED, folder, new, src.read_bytes())
                except Exception as error:  # noqa: BLE001
                    rows.append({"root": root, "task": old, "successor": new, "model": model, "error": repr(error)[:300]})
                    print(json.dumps(rows[-1]), flush=True); continue
            report = json.loads(report_path.read_bytes())
            rows.append({"root": root, "task": old, "successor": new, "model": model,
                         "original": {"verdict": original.get("verdict"), "counts": original.get("counts")},
                         "regrade": {"verdict": report.get("verdict"), "status": report.get("status"), "counts": report.get("counts"),
                                     "failed": [a["original_id"] for a in report.get("assertions", []) if not a["passed"]]},
                         "nonScoring": True})
            print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open(sys.argv[1], "w"), indent=1)
