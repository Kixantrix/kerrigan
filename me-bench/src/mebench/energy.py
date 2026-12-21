"""Energy meters (ME-010). One sampler per trial window; energy is integrated over the window and reported
with its coverage and scope. Missing or failed meters give n/a, never zero.

Sampler scripts print ``<unix-ns> <value>`` lines. The amdgpu script is Michael Bench's remote sampler
(``benchmarks/michael/executor/controllers/remote_window_controller.py``, Kerrigan, MIT), generalised:

- ``amdgpu-hwmon``: ``power1_average`` (µW) of the first AMD GPU (vendor 0x1002). Scope: GPU package.
- ``nvml``: ``nvidia-smi`` power.draw summed over GPUs (W -> µW). Scope: GPUs.
- ``rapl``: ``/sys/class/powercap/intel-rapl:0/energy_uj`` counter (µJ). Scope: CPU package.
- ``powermetrics`` (macOS, needs passwordless sudo): "Combined Power (CPU + GPU + ANE)" in mW. Scope: SoC.
- ``smart-plug``: HTTP JSON polled every period; ``json_path`` picks the watts field. Scope: whole machine.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

SCRIPTS = {
    "amdgpu-hwmon": ("D=; for d in /sys/class/drm/card*/device; do [ \"$(cat $d/vendor 2>/dev/null)\" = 0x1002 ] "
                     "&& D=$d && break; done; while :; do echo \"$(date +%s%N) $(cat $D/hwmon/hwmon*/power1_average "
                     "2>/dev/null | head -1)\"; sleep {period}; done"),
    "nvml": ("while :; do echo \"$(date +%s%N) $(nvidia-smi --query-gpu=power.draw --format=csv,noheader,nounits "
             "| awk '{{s+=$1}} END {{printf \"%d\", s*1000000}}')\"; sleep {period}; done"),
    "rapl": "while :; do echo \"$(date +%s%N) $(cat /sys/class/powercap/intel-rapl:0/energy_uj)\"; sleep {period}; done",
}
SCOPES = {"amdgpu-hwmon": "GPU package", "nvml": "GPUs", "rapl": "CPU package", "powermetrics": "SoC (CPU+GPU+ANE)",
          "smart-plug": "whole machine (wall)"}
COUNTERS = {"rapl"}
POWERMETRICS = re.compile(r"Combined Power \(CPU \+ GPU \+ ANE\):\s*([\d.]+)\s*mW")


def integrate(samples: list[tuple[int, float]], start_ns: int, stop_ns: int, counter: bool = False) -> dict:
    """Joules from (ns, µW) power samples (trapezoid) or (ns, µJ) counter samples, inside [start, stop]."""
    inside = [s for s in samples if start_ns <= s[0] <= stop_ns]
    span = max(1, stop_ns - start_ns)
    if len(inside) < 2:
        return {"joules": None, "samples": len(inside), "coverage": 0.0, "reason": "fewer than two samples"}
    if counter:
        joules = sum(b[1] - a[1] for a, b in zip(inside, inside[1:]) if b[1] >= a[1]) / 1e6  # wraps skipped
    else:
        joules = sum((a[1] + b[1]) / 2 * (b[0] - a[0]) for a, b in zip(inside, inside[1:])) / 1e6 / 1e9
    covered = inside[-1][0] - inside[0][0]
    return {"joules": round(joules, 3), "samples": len(inside), "coverage": round(min(1.0, covered / span), 3),
            "mean_watts": round(joules / (covered / 1e9), 3) if covered else None}


@dataclass
class StreamSampler:
    """Runs a sampler process (local or over ssh) and stamps each reading on arrival."""

    meter: str
    argv: list[str]
    parse: Callable[[str], float | None]
    counter: bool = False
    spawn: Callable = subprocess.Popen
    samples: list = field(default_factory=list)
    error: str | None = None

    def start(self) -> "StreamSampler":
        self.started = time.time_ns()
        try:
            self.proc = self.spawn(self.argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError as exc:
            self.proc, self.error = None, f"{type(exc).__name__}: {exc}"
            return self
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()
        return self

    def _read(self) -> None:
        for line in self.proc.stdout:
            value = self.parse(line)
            if value is not None:
                self.samples.append((time.time_ns(), value))

    def stop(self) -> dict:
        stopped = time.time_ns()
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except Exception:
                self.proc.kill()
            self.thread.join(timeout=5)
        return finish(self.meter, integrate(self.samples, self.started, stopped, self.counter), self.error)


@dataclass
class HttpSampler:
    """Smart plug (or any HTTP JSON power reading) polled every ``period`` seconds."""

    url: str
    json_path: str = "apower"
    period: float = 1.0
    get: Callable[[str], dict] = None
    samples: list = field(default_factory=list)
    error: str | None = None
    meter: str = "smart-plug"

    def _get(self, url: str) -> dict:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return json.loads(resp.read())

    def watts(self) -> float | None:
        data = (self.get or self._get)(self.url)
        for part in self.json_path.split("."):
            data = data[int(part)] if isinstance(data, list) else data[part]
        return float(data)

    def start(self) -> "HttpSampler":
        self.started, self._stop = time.time_ns(), threading.Event()
        self.thread = threading.Thread(target=self._poll, daemon=True)
        self.thread.start()
        return self

    def _poll(self) -> None:
        while not self._stop.is_set():
            try:
                self.samples.append((time.time_ns(), self.watts() * 1e6))
            except Exception as exc:
                self.error = f"{type(exc).__name__}: {exc}"[:200]
            self._stop.wait(self.period)

    def stop(self) -> dict:
        stopped = time.time_ns()
        self._stop.set()
        self.thread.join(timeout=5)
        return finish(self.meter, integrate(self.samples, self.started, stopped), self.error)


def finish(meter: str, result: dict, error: str | None) -> dict:
    out = {"meter": meter, "scope": SCOPES.get(meter), **result}
    out["wh"] = round(out["joules"] / 3600, 6) if out.get("joules") is not None else None
    if error and out.get("joules") is None:
        out["reason"] = error
    return out


def _number(line: str) -> float | None:
    parts = line.split()
    return float(parts[1]) if len(parts) == 2 and parts[1].replace(".", "", 1).isdigit() else None


def _powermetrics(line: str) -> float | None:
    m = POWERMETRICS.search(line)
    return float(m.group(1)) * 1000 if m else None  # mW -> µW


def sampler_for(hardware: dict, *, spawn: Callable = subprocess.Popen, get: Callable | None = None):
    """A sampler for a hardware entry's ``energy_meter``, or None when there is no meter."""
    meter = hardware.get("energy_meter") or {"kind": "none"}
    kind, period = meter["kind"], meter.get("period_s", 1)
    if kind == "none":
        return None
    if kind == "smart-plug":
        return HttpSampler(url=meter["device"], json_path=meter.get("json_path", "apower"), period=period, get=get)
    if kind == "powermetrics":
        argv = ["sudo", "-n", "/usr/bin/powermetrics", "--samplers", "cpu_power,gpu_power,ane_power",
                "-i", str(int(period * 1000))]
        return StreamSampler(kind, argv, _powermetrics, spawn=spawn)
    script = SCRIPTS[kind].format(period=period)
    if meter.get("access", "local") == "ssh":
        argv = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
        if meter.get("ssh_identity_env") and os.environ.get(meter["ssh_identity_env"]):
            argv += ["-i", os.environ[meter["ssh_identity_env"]], "-o", "IdentitiesOnly=yes"]
        argv += [hardware["host"], script]
    else:
        argv = ["sh", "-c", script]
    return StreamSampler(kind, argv, _number, counter=kind in COUNTERS, spawn=spawn)
