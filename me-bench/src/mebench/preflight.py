"""Run preflight: one model server per machine, and the target endpoint answering.

Process patterns and wrapper exclusions adapted from Michael Bench
``benchmarks/michael/executor/controllers/mac_preflight.py`` (Kerrigan, MIT).
Process listings come from an injectable runner so tests never touch real machines.
"""

from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
import urllib.request
from typing import Callable

SERVER_PATTERNS = (
    ("mtplx", r"\bmtplx\b"), ("mlx", r"\bmlx_lm\.server\b|\bmlx-server\b"), ("llama.cpp", r"\bllama-server\b"),
    ("ollama", r"\bollama\b"), ("lmstudio", r"LM Studio|\blms\b|lmstudio"), ("vllm", r"\bvllm\b"),
    ("sglang", r"\bsglang\b"), ("tgi", r"text-generation-launcher"), ("halogen", r"\bhalogen\b|flash[-_]serve"),
    ("lucebox", r"\blucebox\b"), ("koboldcpp", r"\bkoboldcpp\b"),
)
WRAPPERS = ("grep", "pgrep", "ps", "bash", "sh", "zsh", "dash", "caffeinate", "timeout", "ssh", "tail", "less")

Runner = Callable[[list[str]], str]


def local_runner(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout


def _rows(ps_text: str, with_ppid: bool):
    pattern = r"\s*(\d+)\s+(\d+)\s+(.*)" if with_ppid else r"\s*(\d+)\s+(.*)"
    for line in ps_text.splitlines():
        m = re.match(pattern, line)
        if m:
            yield (int(m.group(1)), int(m.group(2)), m.group(3)) if with_ppid else (int(m.group(1)), None, m.group(2))


def descendants(ps_text: str, root: int) -> set[int]:
    """``root`` and every process below it, from ``ps -o pid=,ppid=,args=`` output."""
    children: dict[int, list[int]] = {}
    for pid, ppid, _ in _rows(ps_text, True):
        children.setdefault(ppid, []).append(pid)
    found, stack = set(), [root]
    while stack:
        pid = stack.pop()
        if pid not in found:
            found.add(pid)
            stack += children.get(pid, [])
    return found


def servers(ps_text: str, with_ppid: bool = False) -> list[tuple[int, str]]:
    """(pid, runtime label) for every model-server process in ``ps -axww -o pid=,[ppid=,]args=`` output."""
    found = []
    for pid, _, args in _rows(ps_text, with_ppid):
        exe = args.split()[0].rsplit("/", 1)[-1] if args.split() else ""
        if exe in WRAPPERS or "mebench" in args or "me-bench" in args:
            continue
        for label, rx in SERVER_PATTERNS:
            if re.search(rx, args):
                found.append((pid, label))
                break
    return found


def listener_pid(port: int, run: Runner) -> int | None:
    out = run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"])
    pids = [int(p) for p in out.split() if p.isdigit()]
    return pids[0] if pids else None


def health(base_url: str, timeout: float = 5.0) -> str | None:
    """None when ``GET {base_url}/models`` answers, else the error."""
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/models", timeout=timeout) as resp:
            json.loads(resp.read() or b"{}")
        return None
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"[:300]


def check_endpoint(endpoint: dict, hardware: dict | None, *, run: Runner = local_runner,
                   probe: Callable[[str], str | None] = health) -> dict:
    """Refusal reasons (empty = clear to run) for a local endpoint on exclusive hardware."""
    result: dict = {"endpoint": endpoint["id"], "refusals": []}
    if endpoint["kind"] != "local":
        return result
    if error := probe(endpoint["base_url"]):
        result["refusals"].append(f"endpoint not answering: {error}")
    if not hardware or not hardware.get("exclusive", True):
        return result
    runtime = endpoint["runtime"]["name"]
    if hardware["kind"] == "local":
        port = urllib.parse.urlsplit(endpoint["base_url"]).port
        target = listener_pid(port, run) if port else None
        listing = run(["ps", "-axww", "-o", "pid=,ppid=,args="])
        own = descendants(listing, target) if target else set()
        others = [(pid, label) for pid, label in servers(listing, with_ppid=True) if pid not in own]
        result["target_pid"] = target
    else:
        others = [(pid, label) for pid, label in
                  servers(run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", hardware["host"],
                               "ps -axww -o pid=,args="])) if label != runtime]
    result["refusals"] += [f"other model server resident on {hardware['id']}: {label} (pid {pid})"
                           for pid, label in others]
    return result
