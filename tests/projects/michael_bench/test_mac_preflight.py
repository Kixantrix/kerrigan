import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "mac_preflight", Path(__file__).resolve().parents[3] / "benchmarks/michael/executor/controllers/mac_preflight.py")
preflight = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preflight)

PS = """\
  101 /opt/homebrew/bin/python3 -P -m mtplx.server.openai --model /Users/x/inkling --port 8000
  202 /Users/x/src/llama.cpp/build/bin/llama-server -m q2.gguf --port 8090
  303 /opt/homebrew/bin/limactl hostagent --pidfile /Users/x/.colima/_lima/colima-mbench/ha.pid
  404 /opt/homebrew/bin/limactl hostagent --pidfile /Users/x/.colima/_lima/colima/ha.pid
  505 /usr/bin/ollama serve
  606 grep llama-server
"""


def test_preflight_refuses_other_servers_and_bench_vm_but_allows_target_and_default_vm():
    reasons = preflight.violations(PS, target_pid=202)
    assert "other model server resident: mtplx (pid 101)" in reasons
    assert "other model server resident: ollama (pid 505)" in reasons
    assert "bench VM running (colima mbench, pid 303)" in reasons
    assert not any("pid 202" in r or "pid 404" in r or "pid 606" in r for r in reasons)


def test_preflight_clean_when_only_target_is_resident():
    clean = "  202 /Users/x/src/llama.cpp/build/bin/llama-server -m q2.gguf --port 8090\n  404 limactl hostagent _lima/colima/ha.pid\n"
    assert preflight.violations(clean, target_pid=202) == []
    assert preflight.violations(clean, target_pid=999) == ["other model server resident: llama-server (pid 202)"]


def test_preflight_ignores_wrapper_processes_that_only_mention_a_server():
    ps = ("  202 /Users/x/src/llama.cpp/build/bin/llama-server -m q4.gguf --port 8090\n"
          "  700 /bin/bash /Users/x/files/mac_fit2.sh alias tasks 131072 label 'rerun with llama-server --cache-ram 2048'\n"
          "  701 /usr/bin/caffeinate -i python run --root x ollama\n")
    assert preflight.violations(ps, target_pid=202) == []


def test_preflight_ignores_its_own_process_chain_but_not_other_mtplx():
    ps = ("  800 /opt/homebrew/bin/python3 -P -m mtplx.server.openai --port 8092\n"
          "  900 python3 make_condition_home.py 1 2 out 127.0.0.1 8092 youssofal-qwen4-35b-a3b-mtplx-bare-speed health-active\n"
          "  901 /opt/homebrew/bin/python3 -P -m mtplx.server.openai --port 8000\n")
    assert preflight.violations(ps, target_pid=800, exclude={900}) == ["other model server resident: mtplx (pid 901)"]
    assert "other model server resident: mtplx (pid 900)" in preflight.violations(ps, target_pid=800)
