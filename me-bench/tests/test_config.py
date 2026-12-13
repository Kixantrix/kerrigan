import copy

import pytest
import yaml

from mebench import config


@pytest.fixture
def example():
    return yaml.safe_load(config.example_text())


def errors_of(data):
    with pytest.raises(config.ConfigError) as exc:
        config.validate(data)
    return exc.value.errors


@pytest.mark.parametrize("name", ["setups.example.yaml", "michael.profile.yaml"])
def test_bundled_profiles_are_valid(name):
    config.validate(yaml.safe_load(config.example_text(name)))


def test_michael_profile_expresses_his_real_setups():
    data = yaml.safe_load(config.example_text("michael.profile.yaml"))
    endpoints = {e["id"]: e for e in data["endpoints"]}
    runtimes = {e["runtime"]["name"] for e in endpoints.values() if e["kind"] == "local"}
    assert {"mtplx", "llama.cpp", "halogen", "lucebox"} <= runtimes
    assert endpoints["copilot"]["api"] == "copilot"
    prices = {s["price"]["mode"] for s in data["setups"] if "price" in s}
    assert "credits" in prices
    meters = {h["energy_meter"]["kind"] for h in data["hardware"]}
    assert {"amdgpu-hwmon", "none"} <= meters


def test_missing_required_section_is_reported(example):
    del example["setups"]
    assert any("'setups' is a required property" in e for e in errors_of(example))


def test_unknown_field_is_rejected(example):
    example["setups"][0]["temperture"] = 0.2
    assert any("temperture" in e for e in errors_of(example))


def test_inline_api_key_field_is_rejected(example):
    example["endpoints"][0]["api_key"] = "sk-live-123"
    assert any("api_key" in e for e in errors_of(example))


def test_secret_like_agent_env_must_be_a_reference(example):
    harness = example["harnesses"][0]
    harness["agent_env"] = {"ANTHROPIC_API_KEY": "sk-live-123"}
    assert any("must be a ${VAR} reference" in e for e in errors_of(example))
    harness["agent_env"] = {"ANTHROPIC_API_KEY": "${ANTHROPIC_API_KEY}", "LOG_LEVEL": "debug"}
    config.validate(example)


def test_local_endpoint_requires_hardware_runtime_and_url(example):
    local = next(e for e in example["endpoints"] if e["kind"] == "local")
    for field in ("hardware", "runtime", "base_url"):
        broken = copy.deepcopy(example)
        next(e for e in broken["endpoints"] if e["id"] == local["id"]).pop(field)
        assert any(field in e for e in errors_of(broken)), field


def test_cloud_endpoint_takes_no_hardware(example):
    example["endpoints"][0]["hardware"] = "gpu-box"
    assert any("cloud endpoints take no hardware" in e for e in errors_of(example))


def test_dangling_references_and_duplicates(example):
    example["setups"][0]["endpoint"] = "nope"
    example["setups"][1]["harness"] = "nada"
    example["setups"].append(copy.deepcopy(example["setups"][2]))
    errs = errors_of(example)
    assert any("unknown endpoint 'nope'" in e for e in errs)
    assert any("unknown harness 'nada'" in e for e in errs)
    assert any("duplicate id" in e for e in errs)


def test_unknown_hardware_reference(example):
    example["endpoints"][2]["hardware"] = "ghost"
    assert any("unknown hardware 'ghost'" in e for e in errors_of(example))


def test_harbor_harness_needs_an_agent(example):
    del example["harnesses"][0]["agent"]
    assert any("'agent' is a required property" in e for e in errors_of(example))


def test_hardware_price_needs_local_endpoint_with_economics(example):
    example["setups"][0]["price"] = {"mode": "hardware"}
    assert any("needs a local endpoint" in e for e in errors_of(example))

    no_economics = yaml.safe_load(config.example_text())
    del no_economics["hardware"][0]["economics"]
    assert any("needs economics" in e for e in errors_of(no_economics))


def test_price_modes_are_exclusive(example):
    example["setups"][0]["price"] = {"mode": "credits", "input_usd_per_mtok": 3}
    assert errors_of(example)


def test_omitted_price_is_allowed_and_means_not_available(example):
    assert "price" not in example["setups"][1]
    config.validate(example)


def test_token_limits_must_fit_context(example):
    example["setups"][2]["limits"] = {"context_tokens": 1000, "input_tokens": 900, "output_tokens": 200}
    assert any("exceeds context_tokens" in e for e in errors_of(example))


def test_context_cannot_exceed_served_context(example):
    example["setups"][2]["limits"] = {"context_tokens": 300000}
    assert any("exceeds the server's 262144" in e for e in errors_of(example))


def test_local_setup_needs_a_recipe(example):
    del example["setups"][2]["recipe"]
    assert any("need a recipe" in e for e in errors_of(example))


def test_recipe_ids_are_consistent_across_setups(example):
    twin = copy.deepcopy(example["setups"][2])
    twin["id"] = "qwen4-local-codex"
    twin["harness"] = "codex"
    example["setups"].append(twin)
    config.validate(example)
    twin["recipe"] = {**twin["recipe"], "quant": "Q4_K_M"}
    assert any("differs from an earlier setup's recipe" in e for e in errors_of(example))


def test_yaml_parse_errors_are_config_errors(tmp_path):
    bad = tmp_path / "setups.yaml"
    bad.write_text("version: [1\n")
    with pytest.raises(config.ConfigError, match="YAML parse error"):
        config.load(bad)
