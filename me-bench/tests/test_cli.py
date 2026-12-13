import pytest

from mebench import cli


def test_init_writes_a_valid_profile_and_refuses_to_overwrite(tmp_path, capsys):
    target = tmp_path / "setups.yaml"
    assert cli.main(["init", str(target)]) == 0
    assert cli.main(["validate", str(target)]) == 0
    assert "profile 'example-team'" in capsys.readouterr().out
    assert cli.main(["init", str(target)]) == 1
    assert cli.main(["init", str(target), "--force"]) == 0


def test_validate_reports_errors(tmp_path, capsys):
    bad = tmp_path / "setups.yaml"
    bad.write_text("version: 1\nprofile: {name: x}\n")
    assert cli.main(["validate", str(bad)]) == 1
    assert "'endpoints' is a required property" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["run", "report"])
def test_stub_commands_exit_not_implemented(command, capsys):
    assert cli.main([command, "--anything"]) == cli.NOT_IMPLEMENTED
    assert "not implemented yet" in capsys.readouterr().err


def test_mine_then_admit_from_the_cli(fixture_repo, tmp_path, capsys):
    from conftest import TEST_CMD

    out = tmp_path / "tasks"
    assert cli.main(["mine", str(fixture_repo), "--out", str(out), "--repo-name", "acme/calc",
                     "--test-cmd", TEST_CMD, "--executor", "host-unsafe", "--held-out", "0"]) == 0
    text = capsys.readouterr()
    assert "2 emitted, 4 rejected, 0 errors" in text.out and "host-unsafe runs repository code" in text.err
    assert cli.main(["admit", str(out), "--no-models", "--no-lint", "--executor", "host-unsafe"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == ["provisional             acme/calc-pr1  need audits from 2 model families, have 0",
                     "provisional             acme/calc-pr6  need audits from 2 model families, have 0"]
