"""Egress logging and guard (ME-009): which hosts did a me-bench run, and its Python subprocesses, contact?

Uses CPython audit hooks (``socket.getaddrinfo`` and ``socket.connect``), so every name lookup and
connection is seen before any packet leaves. ``enforce`` raises ``PermissionError`` for anything not
allowed, so a disallowed lookup never reaches DNS. Python subprocesses (Harbor, Inspect, the Copilot
judge wrapper if Python) inherit it through a generated ``sitecustomize`` on PYTHONPATH.

Not covered: non-Python subprocesses (git, docker, node) and traffic inside agent containers; those are
bounded by Harbor's container network policy (``network_mode``/``allowed_hosts``) and disclosed.
"""

from __future__ import annotations

import ipaddress
import json
import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

ENV_LOG, ENV_ALLOW, ENV_ENFORCE = "MEBENCH_EGRESS_LOG", "MEBENCH_EGRESS_ALLOW", "MEBENCH_EGRESS_ENFORCE"
LOOPBACK_NAMES = {"localhost", "ip6-localhost", ""}
_installed = False
_lock = threading.Lock()


def is_local(host: str) -> bool:
    host = (host or "").strip("[]").lower()
    if host in LOOPBACK_NAMES or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def allowed_hosts(profile: dict, extra: list[str] = ()) -> set[str]:
    hosts = set(extra)
    for endpoint in profile.get("endpoints", []):
        if endpoint.get("base_url"):
            hosts.add(urlsplit(endpoint["base_url"]).hostname or "")
    for hw in profile.get("hardware", []):
        if hw.get("host"):
            hosts.add(hw["host"])
    return {h.lower() for h in hosts if h}


def _target(event: str, args) -> tuple[str | None, object]:
    if event == "socket.getaddrinfo":
        host = args[0]
        return (host.decode() if isinstance(host, bytes) else host), args[1]
    sock, address = args[0], args[1]
    if getattr(sock, "family", None) == getattr(socket, "AF_UNIX", object()) or isinstance(address, (str, bytes)):
        return None, address  # unix socket (e.g. docker.sock): local by definition
    return str(address[0]), address[1]


def install(log: str | None = None, allow: set[str] | None = None, enforce: bool | None = None) -> None:
    global _installed
    if _installed:
        return
    log = log or os.environ.get(ENV_LOG)
    if not log:
        return
    allow = {h.lower() for h in (allow if allow is not None else
                                 filter(None, os.environ.get(ENV_ALLOW, "").split(",")))}
    enforce = enforce if enforce is not None else os.environ.get(ENV_ENFORCE) == "1"
    resolved: set[str] = set()
    for host in allow:  # resolved before the hook exists, so connects to their addresses count as allowed
        try:
            resolved.update(info[4][0] for info in socket.getaddrinfo(host, None))
        except OSError:
            pass

    def hook(event, args):
        if event not in ("socket.getaddrinfo", "socket.connect"):
            return
        host, port = _target(event, args)
        if host is None:
            return
        ok = is_local(host) or host.lower() in allow or host in resolved
        record = {"t": time.time(), "pid": os.getpid(), "event": event.split(".")[1], "host": host,
                  "port": port if isinstance(port, (int, str)) or port is None else str(port), "allowed": ok,
                  "argv0": Path(sys.argv[0]).name if sys.argv and sys.argv[0] else "python"}
        with _lock, open(log, "a") as out:
            out.write(json.dumps(record) + "\n")
        if not ok and enforce:
            raise PermissionError(f"me-bench egress guard: {host} is not a configured endpoint")

    sys.addaudithook(hook)
    _installed = True


def propagate(log: str, allow: set[str], enforce: bool) -> dict[str, str]:
    """Environment for subprocesses so Python children install the same hook."""
    site = Path(tempfile.mkdtemp(prefix="mebench-egress-"))
    (site / "sitecustomize.py").write_text("from mebench import egress\negress.install()\n")
    src = str(Path(__file__).resolve().parents[1])
    path = os.pathsep.join(filter(None, [str(site), src, os.environ.get("PYTHONPATH")]))
    env = {ENV_LOG: str(log), ENV_ALLOW: ",".join(sorted(allow)), ENV_ENFORCE: "1" if enforce else "0",
           "PYTHONPATH": path}
    os.environ.update(env)
    return env


def check(log: Path, allow: set[str]) -> dict:
    """Summarise a log: every non-local host contacted, and those not allowed."""
    hosts: dict[str, dict] = {}
    if Path(log).exists():
        for line in Path(log).read_text().splitlines():
            rec = json.loads(line)
            if is_local(rec["host"]):
                continue
            entry = hosts.setdefault(rec["host"], {"lookups": 0, "connects": 0, "allowed": True, "processes": set()})
            entry["allowed"] = entry["allowed"] and (rec["allowed"] or rec["host"].lower() in allow)
            entry["lookups" if rec["event"] == "getaddrinfo" else "connects"] += 1
            entry["processes"].add(rec["argv0"])
    for entry in hosts.values():
        entry["processes"] = sorted(entry["processes"])
    violations = sorted(h for h, e in hosts.items() if not e["allowed"])
    return {"hosts": hosts, "violations": violations, "ok": not violations}
