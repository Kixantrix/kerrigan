import pytest

from mebench import tasks
from mebench.config import ConfigError

TASK_TOML = """schema_version = "1.4"

[task]
name = "acme/fix-login"

[metadata]
family = "Implement"

[metadata.mebench]
work_type = "implement"
split = "{split}"
version = 2
predecessor = "acme/fix-login@1"
source = "mined"

[metadata.mebench.provenance]
source_repo = "acme/app"
base_ref = "abc123"
pull_request = "acme/app#42"
"""


def write_task(tmp_path, split="held-out"):
    (tmp_path / "task.toml").write_text(TASK_TOML.format(split=split))
    return tmp_path


def test_reads_metadata_from_a_harbor_task(tmp_path):
    meta = tasks.load_task(write_task(tmp_path))
    assert meta["split"] == "held-out"
    assert meta["provenance"]["source_repo"] == "acme/app"


@pytest.mark.parametrize("split,ok", [("train", True), ("dev", True), ("held-out", False)])
def test_held_out_tasks_are_never_exportable(tmp_path, split, ok):
    assert tasks.exportable(tasks.load_task(write_task(tmp_path, split))) is ok


def test_unknown_split_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="split"):
        tasks.load_task(write_task(tmp_path, "test"))


def test_plain_harbor_task_without_mebench_metadata_is_rejected(tmp_path):
    (tmp_path / "task.toml").write_text('[task]\nname = "x/y"\n')
    with pytest.raises(ConfigError, match=r"missing \[metadata.mebench\]"):
        tasks.load_task(tmp_path)
