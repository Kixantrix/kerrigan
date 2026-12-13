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


@pytest.mark.parametrize("command", ["mine", "admit", "run", "report"])
def test_stub_commands_exit_not_implemented(command, capsys):
    assert cli.main([command, "--anything"]) == cli.NOT_IMPLEMENTED
    assert "not implemented yet" in capsys.readouterr().err
