"""No-image controls for vision tasks: the oracle with every image-only detail replaced by what a careful
implementer working from TASK.md alone would plausibly write. A control must still pass every text-specified row
and fail exactly the task's declared image-only rows, which proves the images carry information the text does not.

    python -m benchmarks.michael.curriculum.vision_controls TASK   -> writes curriculum/MBR5-<TASK>-vision-control.json
"""

import json
import sys
import tempfile
from pathlib import Path

from benchmarks.michael.replay_grader import api, specs
from benchmarks.michael.tasks import curriculum

HERE = Path(__file__).resolve().parent

# path -> [(oracle text, text-only replacement)] per task, or BASE when the frames are the only information about
# what to fix (a text-only implementer has nothing to change, so the control is the unfixed base).
BASE = "base"
FILES = "files"  # whole candidate files from vision-controls/<task>/ (a plausible page written from TASK.md alone)
# Successors that reuse a predecessor's control files unchanged.
CONTROL_DIRS = {"airball-connect-previs-v2": "airball-connect-previs"}
CONTROLS = {
    "airball-shared-switch-v2": "airball-shared-switch",
    "airball-shared-switch-v3": "airball-shared-switch",
    "airball-shared-switch-v4": "airball-shared-switch",  # same control edits as its predecessor
    "airball-connect-previs": FILES,
    "airball-connect-previs-v2": FILES,
    "voxel-ring-occlusion-v2": BASE,
    "voxel-ring-occlusion-v3": BASE,
    "airball-shared-switch": {
        "frontend/apps/admin/src/routes/PictureQuality.svelte": [
            ("{auto ? 'Auto: on' : 'Auto: off, you choose below'}", "{auto ? 'Auto is on' : 'Auto is off'}"),
            ("&nbsp;Calibrate below to choose a step yourself.", "&nbsp;Calibrate a step to choose one yourself."),
        ],
        "frontend/apps/admin/src/routes/Viewers.svelte": [
            ("{settings.viewer.enabled ? 'on' : 'off'}", "{settings.viewer.enabled ? 'On' : 'Off'}"),
            ("{settings.recording.viewers_can_schedule ? 'on' : 'off'}",
             "{settings.recording.viewers_can_schedule ? 'On' : 'Off'}"),
        ],
    },
}


def control(task: str) -> bytes:
    if isinstance(CONTROLS[task], str) and CONTROLS[task] in CONTROLS:
        return _control(task, CONTROLS[CONTROLS[task]])
    return _control(task, CONTROLS[task])


def _control(task, how) -> bytes:
    if how == BASE:
        agent = curriculum.agent_files(task)
        return specs.bundle({path: agent[path] for path in specs.candidate_files(task)})
    if how == FILES:
        return specs.bundle({path: (HERE / "vision-controls" / CONTROL_DIRS.get(task, task) / Path(path).name).read_bytes()
                             for path in specs.candidate_files(task)})
    files = specs.unbundle(task, specs.reference(task))
    for path, edits in how.items():
        text = files[path].decode()
        for old, new in edits:
            if text.count(old) != 1:
                raise ValueError(f"{task}: control edit not unique in {path}: {old}")
            text = text.replace(old, new)
        files[path] = text.encode()
    return specs.bundle(files)


def run(task: str) -> dict:
    report = api.grade(control(task), Path(tempfile.mkdtemp()) / task, task=task)
    failed = [a["original_id"] for a in report["assertions"] if not a["passed"]]
    expected = curriculum.meta(task)["modality"]["image_only_rows"]
    return {"task": task, "phase": "no_image_control", "status": report["status"], "counts": report["counts"],
            "failed": failed, "image_only_rows": expected, "discriminates": report["status"] == "graded"
            and sorted(failed) == sorted(expected), "image_id": report.get("image_id"), "browser": report.get("browser"),
            "edits": _describe(task)}


def _describe(task):
    how = CONTROLS[task]
    if isinstance(how, str) and how in CONTROLS:
        how = CONTROLS[how]
    return how if how in (BASE, FILES) else {path: [list(edit) for edit in edits] for path, edits in how.items()}


if __name__ == "__main__":
    receipt = run(sys.argv[1])
    (HERE / f"MBR5-{sys.argv[1]}-vision-control.json").write_text(json.dumps(receipt, indent=1) + "\n")
    print(json.dumps({k: receipt[k] for k in ("status", "counts", "discriminates")}))
