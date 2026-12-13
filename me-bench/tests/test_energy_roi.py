"""ME-010 energy meters and ME-011 ROI and delegation: AC-ME-007 (roi_math) and AC-ME-008 (delegation_tiers)."""

import json
import sys
import time

import pytest
from conftest import FakeAgentBackend
from test_run_parts import _cond, _trial, _write_run
from test_runner import admitted, config_for, env, profile, trials  # noqa: F401

from mebench import config, energy, report, roi, runner

# --- integration math ------------------------------------------------------------------------------


def test_power_samples_integrate_with_coverage():
    s = 1_000_000_000
    samples = [(0, 100e6), (1 * s, 100e6), (2 * s, 200e6), (3 * s, 200e6)]  # µW
    out = energy.integrate(samples, 0, 4 * s)
    assert out["joules"] == pytest.approx(100 + 150 + 200) and out["coverage"] == 0.75
    assert out["mean_watts"] == pytest.approx(150)
    assert energy.integrate(samples[:1], 0, s)["joules"] is None


def test_counter_samples_skip_wraps():
    s = 1_000_000_000
    out = energy.integrate([(0, 5e6), (s, 15e6), (2 * s, 1e6), (3 * s, 11e6)], 0, 3 * s, counter=True)
    assert out["joules"] == pytest.approx(20.0)  # 10 J + (wrap skipped) + 10 J


@pytest.mark.parametrize("line,value", [("1734100000000000000 45000000", 45e6), ("x", None), ("1 ", None)])
def test_stream_line_parser(line, value):
    assert energy._number(line) == value


def test_powermetrics_parser():
    assert energy._powermetrics("Combined Power (CPU + GPU + ANE): 12345 mW") == 12345e3
    assert energy._powermetrics("CPU Power: 1 mW") is None


def test_sampler_commands_per_meter_kind(monkeypatch):
    monkeypatch.setenv("BOX_KEY", "/keys/box")
    remote = {"id": "ai-01", "host": "100.78.2.50", "energy_meter": {"kind": "amdgpu-hwmon", "access": "ssh",
                                                                     "ssh_identity_env": "BOX_KEY"}}
    s = energy.sampler_for(remote)
    assert s.argv[:5] == ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
    assert s.argv[5:9] == ["-i", "/keys/box", "-o", "IdentitiesOnly=yes"] and s.argv[9] == "100.78.2.50"
    assert "power1_average" in s.argv[-1] and "0x1002" in s.argv[-1]
    assert energy.sampler_for({"energy_meter": {"kind": "rapl"}}).counter is True
    assert "nvidia-smi" in energy.sampler_for({"energy_meter": {"kind": "nvml"}}).argv[-1]
    assert energy.sampler_for({"energy_meter": {"kind": "powermetrics"}}).argv[:3] == ["sudo", "-n",
                                                                                        "/usr/bin/powermetrics"]
    assert energy.sampler_for({"energy_meter": {"kind": "none"}}) is None
    assert energy.sampler_for({}) is None


def test_stream_sampler_measures_a_real_process():
    script = ("import time,sys\nfor i in range(40):\n print(f'{time.time_ns()} 50000000', flush=True); "
              "time.sleep(0.02)\n")
    s = energy.StreamSampler("nvml", [sys.executable, "-c", script], energy._number).start()
    time.sleep(0.5)
    out = s.stop()
    assert out["samples"] >= 5 and out["mean_watts"] == pytest.approx(50, rel=0.01)
    assert out["scope"] == "GPUs" and out["wh"] is not None


def test_missing_meter_binary_is_reported_not_zero():
    out = energy.StreamSampler("nvml", ["/nonexistent/meter"], energy._number).start().stop()
    assert out["joules"] is None and "FileNotFoundError" in out["reason"]


def test_smart_plug_polls_json():
    plug = energy.HttpSampler(url="http://plug/rpc", json_path="switch.0.apower", period=0.02,
                              get=lambda url: {"switch": [{"apower": 120.0}]}).start()
    time.sleep(0.2)
    out = plug.stop()
    assert out["mean_watts"] == pytest.approx(120.0) and out["scope"] == "whole machine (wall)"


# --- runner and report energy -----------------------------------------------------------------------------

class FakeSampler:
    def __init__(self, wh):
        self.wh = wh

    def start(self):
        return self

    def stop(self):
        return {"meter": "amdgpu-hwmon", "scope": "GPU package", "joules": self.wh * 3600, "wh": self.wh,
                "samples": 10, "coverage": 0.9, "mean_watts": 100.0}


def test_runner_meters_local_trials_only_and_report_shows_energy_per_pass(env):  # noqa: F811
    for name in ("a", "b"):
        admitted(env["store"], name)
    cfg = config_for(env, profile(env["cloud"].url, env["local"].url),
                     FakeAgentBackend(script={("local-qwen", "b"): ["fail"]}))
    cfg.energy_factory = lambda hardware: FakeSampler(2.5)
    runner.run(cfg)
    recs = trials(env)
    assert all(r["energy"]["wh"] == 2.5 for r in recs if r["setup"] == "local-qwen")
    assert all(r["energy"] is None for r in recs if r["setup"] == "cloud-model")
    data = report.build([env["tmp"] / "results" / "r1"])
    local = next(v for k, v in data["sections"]["private"].items() if k.startswith("local-qwen"))
    assert local["energy_wh"] == 5.0 and local["energy_per_pass_wh"] == 5.0 and local["energy_coverage"] == 0.9
    assert "5.00 Wh (GPU package, 90% coverage)" in report.markdown(data)


# --- ROI (AC-ME-007 roi_math) --------------------------------------------------------------------------------

ECON = {"purchase_usd": 87_600, "lifetime_years": 4, "utilisation": 0.5, "electricity_usd_per_kwh": 0.20}


def test_roi_math():
    assert roi.amortised_per_hour(ECON) == pytest.approx(5.0)  # 87,600 / (4 x 8,760 x 0.5)
    row = {"passes": 8, "trials": 10, "pass_rate": 0.8, "busy_hours": 2.0, "energy_wh": 1000.0}
    cost = roi.local_cost(row, ECON)
    assert cost["hardware_usd"] == 10.0 and cost["energy_usd"] == 0.2
    assert cost["cost_per_pass_usd"] == pytest.approx(10.2 / 8, abs=1e-4)
    assert cost["energy_cost_per_pass_usd"] == pytest.approx(0.025)
    cloud = {"cheap-but-worse": {"pass_rate": 0.7, "cost_per_pass_usd": 0.10},
             "good": {"pass_rate": 0.8, "cost_per_pass_usd": 2.00},
             "best": {"pass_rate": 0.9, "cost_per_pass_usd": 3.00}}
    p = roi.payback(row, ECON, cost, cloud)
    assert p["versus"] == "good" and p["saving_per_pass_usd"] == pytest.approx(1.975)
    assert p["passes_per_month"] == pytest.approx(0.5 * 730 / 0.25)  # 1,460 passes a month
    assert p["monthly_saving_usd"] == pytest.approx(1.975 * 1460, abs=0.01)
    assert p["payback_months"] == pytest.approx(87_600 / (1.975 * 1460), abs=0.1)


def test_roi_edge_cases():
    row = {"passes": 0, "busy_hours": 1.0, "energy_wh": None, "pass_rate": 0.0}
    assert roi.local_cost(row, ECON)["note"] == "no passes"
    unmetered = roi.local_cost({**row, "passes": 2, "pass_rate": 0.5}, ECON)
    assert unmetered["note"].startswith("energy unmeasured") and unmetered["cost_per_pass_usd"] == 2.5
    assert roi.payback({**row, "passes": 2, "pass_rate": 0.99}, ECON, unmetered,
                       {"c": {"pass_rate": 0.5, "cost_per_pass_usd": 1.0}})["versus"] is None
    never = roi.payback({**row, "passes": 2, "pass_rate": 0.5}, ECON, {**unmetered, "energy_cost_per_pass_usd": 2.0},
                        {"c": {"pass_rate": 0.6, "cost_per_pass_usd": 1.0}})
    assert never["payback_months"] is None and never["note"] == "never pays back at this utilisation"


# --- delegation (AC-ME-008 delegation_tiers) -----------------------------------------------------------------

def test_delegation_tiers():
    work = {
        "implement": {"cloud@1": {"trials": 30, "passes": 27}, "local@2": {"trials": 30, "passes": 12}},
        "plan": {"cloud@1": {"trials": 12, "passes": 9}, "local@2": {"trials": 12, "passes": 8}},
        "ops": {"cloud@1": {"trials": 3, "passes": 3}},
    }
    m = roi.delegation(work, {"cloud@1": 0.50, "local@2": 0.05})
    assert (m["implement"]["recommended"], m["implement"]["tier"]) == ("cloud@1", "established")
    assert (m["plan"]["recommended"], m["plan"]["tier"]) == ("local@2", "provisional")  # tied, cheaper
    assert m["plan"]["reason"].startswith("cheapest among setups statistically tied")
    assert (m["ops"]["recommended"], m["ops"]["tier"]) == ("cloud@1", "insufficient")
    unknown = roi.delegation({"plan": work["plan"]}, {})
    assert unknown["plan"]["recommended"] == "cloud@1" and unknown["plan"]["reason"] == "best pass rate (costs unknown)"


def test_report_economics_section(tmp_path):
    cloud, local = "c" * 64, "l" * 64
    trials_ = [_trial("cloud", f"t{i}", "pass", cond=cloud, cost=0.5) for i in range(8)]
    trials_ += [_trial("local", f"t{i}", "pass" if i < 8 else "fail", cond=local, cost=None, total=900)
                for i in range(10)]
    for t in trials_:
        if t["setup"] == "local":
            t["energy"] = {"wh": 50.0, "coverage": 1.0, "scope": "GPU package"}
    run = _write_run(tmp_path, trials_, {"cloud": _cond("cloud", cloud), "local": _cond("local", local)})
    prof = config.validate({
        "version": 1, "profile": {"name": "roi"},
        "hardware": [{"id": "box", "kind": "local", "economics": ECON}],
        "endpoints": [{"id": "api", "kind": "cloud", "api": "openai"},
                      {"id": "box-llm", "kind": "local", "api": "openai-compatible", "base_url": "http://127.0.0.1:8000/v1",
                       "hardware": "box", "runtime": {"name": "llama.cpp"}}],
        "harnesses": [{"id": "h", "runner": "harbor", "agent": "claude-code"}],
        "setups": [{"id": "cloud", "model": "m", "endpoint": "api", "harness": "h",
                    "price": {"mode": "per-token", "input_usd_per_mtok": 1, "output_usd_per_mtok": 1}},
                   {"id": "local", "model": "q", "endpoint": "box-llm", "harness": "h", "recipe": {"id": "r", "base_model": "q"},
                    "price": {"mode": "hardware"}}]})
    data = report.build([run], profile=prof)
    r = data["roi"]["local@llllllll"]
    assert r["busy_hours"] == 2.5 and r["energy_usd"] == pytest.approx(0.1)  # 500 Wh x $0.20/kWh
    assert r["cost_per_pass_usd"] == pytest.approx((5.0 * 2.5 + 0.1) / 8, abs=1e-3)
    p = r["payback"]  # the cloud setup is at better quality (100% >= 80%), so it is the comparison
    assert p["versus"] == "cloud@cccccccc" and p["saving_per_pass_usd"] == pytest.approx(0.5 - 0.1 / 8, abs=1e-4)
    assert p["payback_months"] > 0
    assert data["delegation"]["implement"]["recommended"] == "cloud@cccccccc"
    md = report.markdown(data)
    assert "## Return on investment (your hardware)" in md and "## Delegation matrix" in md
