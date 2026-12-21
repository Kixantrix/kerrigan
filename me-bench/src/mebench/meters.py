"""Meters: per-request usage and timings from a transparent proxy in front of the model endpoint.

The proxy forwards every request unchanged (bodies, headers, streaming) and records, per request:
wall time, time to first byte, the OpenAI ``usage`` block (incl. ``prompt_tokens_details.cached_tokens``)
and llama.cpp-style ``timings`` (prompt/predicted tokens and ms) when the server reports them. Anything
a server doesn't report stays None (n/a), never zero. One proxy per trial keeps attribution exact.
"""

from __future__ import annotations

import http.client
import json
import platform
import secrets
import subprocess
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from mebench.metrics import median

HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers",
       "transfer-encoding", "upgrade", "host", "content-length"}


def _scan(record: dict, payload: dict) -> None:
    usage = payload.get("usage")
    if isinstance(usage, dict):
        record["usage"] = usage
    timings = payload.get("timings")
    if isinstance(timings, dict):
        record["timings"] = timings


def parse_body(record: dict, body: bytes, streaming: bool) -> None:
    if streaming:
        for line in body.splitlines():
            if line.startswith(b"data:") and line[5:].strip() not in (b"", b"[DONE]"):
                try:
                    _scan(record, json.loads(line[5:]))
                except json.JSONDecodeError:
                    continue
    else:
        try:
            _scan(record, json.loads(body))
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass


def docker_bind(system: str | None = None, run=None) -> dict:
    """Where a per-trial proxy should listen so Docker containers (and nothing else) can reach it.

    - macOS (Docker Desktop, Colima): both forward the containers' host gateway (``host.docker.internal``)
      to the host's loopback, so the proxy stays on 127.0.0.1.
    - Linux: the default bridge gateway (e.g. 172.17.0.1) is reachable from containers but not the LAN.
    """
    system = system or platform.system()
    if system == "Darwin":
        return {"bind": "127.0.0.1", "advertise": "host.docker.internal",
                "note": "loopback; containers reach it through the Docker Desktop/Colima host gateway"}
    run = run or (lambda cmd: subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout)
    gateway = run(["docker", "network", "inspect", "bridge", "--format",
                   "{{range .IPAM.Config}}{{.Gateway}}{{end}}"]).strip()
    if not gateway:
        raise RuntimeError("could not find the Docker bridge gateway; pass --meter-bind explicitly or --no-meter")
    return {"bind": gateway, "advertise": gateway, "note": "Docker bridge gateway (containers only, not the LAN)"}


class MeteringProxy:
    """Per-trial proxy. Requests must carry the random path token (``/t/<token>/...``); others get 403."""

    def __init__(self, upstream: str, bind: str = "127.0.0.1", port: int = 0, timeout: float = 3600.0):
        self.upstream = urllib.parse.urlsplit(upstream.rstrip("/"))
        self.token = secrets.token_urlsafe(18)
        self.refused = 0
        self.records: list[dict] = []
        self._lock = threading.Lock()
        proxy = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def _forward(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                prefix = f"/t/{proxy.token}"
                if not (self.path == prefix or self.path.startswith(prefix + "/")):
                    with proxy._lock:
                        proxy.refused += 1
                    self.send_response(403)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.path = self.path[len(prefix):] or "/"
                streaming = False
                try:
                    streaming = bool(json.loads(body).get("stream")) if body else False
                except (json.JSONDecodeError, AttributeError):
                    pass
                path = self.path
                base = proxy.upstream.path
                if base and path.startswith(base):
                    path = path[len(base):]
                target = base + path
                conn_cls = http.client.HTTPSConnection if proxy.upstream.scheme == "https" else http.client.HTTPConnection
                conn = conn_cls(proxy.upstream.netloc, timeout=timeout)
                headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
                record = {"method": self.command, "path": path, "stream": streaming, "started": time.time()}
                started = time.monotonic()
                try:
                    conn.request(self.command, target, body=body or None, headers=headers)
                    resp = conn.getresponse()
                    self.send_response(resp.status)
                    for key, value in resp.getheaders():
                        if key.lower() not in HOP:
                            self.send_header(key, value)
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    captured = bytearray()
                    first = None
                    while True:
                        chunk = resp.read1(65536) if hasattr(resp, "read1") else resp.read(65536)
                        if not chunk:
                            break
                        if first is None:
                            first = time.monotonic() - started
                        captured += chunk
                        self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                        self.wfile.flush()
                    record.update(status=resp.status, ttfb_s=first, seconds=time.monotonic() - started)
                    if self.command == "POST":
                        parse_body(record, bytes(captured), streaming)
                        with proxy._lock:  # recorded before the response completes, so the caller never races it
                            proxy.records.append(record)
                        record = None
                    self.wfile.write(b"0\r\n\r\n")
                except Exception as exc:  # upstream failure: report it to the agent and the record
                    record.update(status=502, error=f"{type(exc).__name__}: {exc}", seconds=time.monotonic() - started)
                    try:
                        self.send_error(502, "upstream error")
                    except Exception:
                        pass
                finally:
                    conn.close()
                    if self.command == "POST" and record is not None:
                        with proxy._lock:
                            proxy.records.append(record)

            do_GET = do_POST = do_PUT = do_DELETE = _forward

        self.server = ThreadingHTTPServer((bind, port), Handler)
        self.server.daemon_threads = False  # server_close() joins in-flight handlers
        self._thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)

    @property
    def url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}/t/{self.token}{self.upstream.path}"

    def __enter__(self) -> "MeteringProxy":
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self.server.shutdown()
        self.server.server_close()


def _sum(values):
    values = list(values)
    return None if not values or any(v is None for v in values) else sum(values)


def _input_tokens(usage: dict) -> int | None:
    """Total input including cache, for OpenAI (prompt_tokens already includes cached) and Anthropic shapes."""
    if "prompt_tokens" in usage:
        return usage["prompt_tokens"]
    if usage.get("input_tokens") is None:
        return None
    return (usage["input_tokens"] + (usage.get("cache_read_input_tokens") or 0)
            + (usage.get("cache_creation_input_tokens") or 0))


def summarize(records: list[dict]) -> dict | None:
    """Per-trial meter summary from proxy records. None if no request went through the proxy."""
    calls = [r for r in records if r.get("path", "").rstrip("/").endswith(("/chat/completions", "/completions",
                                                                              "/messages", "/responses"))]
    if not calls:
        return None
    usage = [r.get("usage") for r in calls]
    timings = [r.get("timings") for r in calls]
    prompt = _sum(_input_tokens(u) if u else None for u in usage)
    completion = _sum(u.get("completion_tokens", u.get("output_tokens")) if u else None for u in usage)
    cached = _sum(((u.get("prompt_tokens_details") or {}).get("cached_tokens")
                   if u and "prompt_tokens_details" in u else (u or {}).get("cache_read_input_tokens"))
                  for u in usage)
    if all(t for t in timings):
        prompt_ms, prompt_n = _sum(t.get("prompt_ms") for t in timings), _sum(t.get("prompt_n") for t in timings)
        pred_ms, pred_n = _sum(t.get("predicted_ms") for t in timings), _sum(t.get("predicted_n") for t in timings)
        prefill = round(prompt_n / prompt_ms * 1000, 2) if prompt_n and prompt_ms else None
        decode = round(pred_n / pred_ms * 1000, 2) if pred_n and pred_ms else None
        source = "server timings"
    else:
        prefill = None
        gen = _sum((r["seconds"] - r["ttfb_s"]) if r.get("stream") and r.get("ttfb_s") is not None else None
                   for r in calls)
        decode = round(completion / gen, 2) if completion and gen else None
        source = "client stream timing" if decode else None
    return {
        "requests": len(calls), "errors": sum(1 for r in calls if r.get("status", 200) >= 400),
        "input_tokens": prompt, "output_tokens": completion, "cached_input_tokens": cached,
        "prefill_tok_s": prefill, "decode_tok_s": decode, "speed_source": source,
        "ttft_s_median": median([r["ttfb_s"] for r in calls if r.get("stream") and r.get("ttfb_s") is not None]),
        "model_seconds": round(sum(r.get("seconds", 0) for r in calls), 3),
    }
