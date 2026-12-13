"""Model clients for audits: OpenAI-compatible chat completions and Anthropic messages (stdlib, no SDK)."""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Protocol

DEFAULT_SPACING_S = 30.0
DEFAULT_BACKOFF_S = (120.0, 300.0, 600.0, 900.0)


class Deferred(RuntimeError):
    """The judge endpoint is rate limited; the work is left for a later rerun."""


@dataclass
class RateLimiter:
    """Shared by every judge client of a profile: calls run one at a time, at least ``min_spacing_s`` apart;
    a 429 backs off through ``backoff_s`` (or Retry-After if longer), then defers this and all later calls."""

    min_spacing_s: float = DEFAULT_SPACING_S
    backoff_s: tuple = DEFAULT_BACKOFF_S
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    deferred: str | None = None
    calls: int = 0
    _last: float | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def _space(self) -> None:
        if self._last is not None:
            wait = self.min_spacing_s - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)

    def call(self, fn: Callable[[], str]) -> str:
        with self._lock:
            if self.deferred:
                raise Deferred(self.deferred)
            waits = (0.0, *self.backoff_s)
            for attempt, backoff in enumerate(waits):
                if backoff:
                    self.sleep(backoff)
                self._space()
                self._last = self.clock()
                self.calls += 1
                try:
                    return fn()
                except urllib.error.HTTPError as exc:
                    if exc.code != 429:
                        raise
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    upcoming = waits[attempt + 1] if attempt + 1 < len(waits) else 0.0
                    if retry_after and retry_after.isdigit() and float(retry_after) > upcoming:
                        self.sleep(float(retry_after) - upcoming)
            self.deferred = (f"judge endpoint rate limited (HTTP 429) after backoff "
                             f"{'/'.join(str(int(b)) for b in self.backoff_s)} s; deferred")
            raise Deferred(self.deferred)


@dataclass
class LimitedClient:
    inner: "ModelClient"
    limiter: RateLimiter

    @property
    def model(self) -> str:
        return self.inner.model

    def complete(self, messages: list[dict]) -> str:
        return self.limiter.call(lambda: self.inner.complete(messages))


def limiter_for(profile: dict, **kwargs) -> RateLimiter:
    judges = profile.get("judges", {})
    return RateLimiter(min_spacing_s=judges.get("min_spacing_s", DEFAULT_SPACING_S),
                       backoff_s=tuple(judges.get("backoff_s", DEFAULT_BACKOFF_S)), **kwargs)


class ModelClient(Protocol):
    model: str

    def complete(self, messages: list[dict]) -> str: ...


@dataclass
class OpenAICompatibleClient:
    base_url: str
    model: str
    api_key: str | None = None
    sampling: dict = field(default_factory=dict)
    timeout: float = 600.0

    def complete(self, messages: list[dict]) -> str:
        body = {"model": self.model, "messages": messages, "stream": False,
                **{k: v for k, v in self.sampling.items() if k != "extra_body"},
                **self.sampling.get("extra_body", {})}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.base_url.rstrip("/") + "/chat/completions",
                                     data=json.dumps(body).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"] or ""


@dataclass
class AnthropicClient:
    model: str
    api_key: str | None
    base_url: str = "https://api.anthropic.com/v1"
    max_tokens: int = 8192
    timeout: float = 600.0

    def complete(self, messages: list[dict]) -> str:
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        body = {"model": self.model.split("/", 1)[-1], "max_tokens": self.max_tokens, "system": system,
                "messages": [m for m in messages if m["role"] != "system"]}
        req = urllib.request.Request(self.base_url.rstrip("/") + "/messages", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "x-api-key": self.api_key or "",
                                              "anthropic-version": "2023-06-01"}, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read())
        return "".join(block.get("text", "") for block in data.get("content", []))


def client_for(setup: dict, profile: dict, limiter: RateLimiter | None = None) -> ModelClient:
    client = _client_for(setup, profile)
    return LimitedClient(client, limiter) if limiter else client


def _client_for(setup: dict, profile: dict) -> ModelClient:
    endpoint = next(e for e in profile["endpoints"] if e["id"] == setup["endpoint"])
    key = os.environ.get(endpoint["api_key_env"]) if endpoint.get("api_key_env") else None
    if endpoint["api"] == "anthropic":
        return AnthropicClient(setup["model"], key, endpoint.get("base_url") or AnthropicClient.base_url)
    if endpoint["api"] not in ("openai-compatible", "openai"):
        raise NotImplementedError(f"auditor endpoint api {endpoint['api']!r} is not supported yet "
                                  "(point it at a LiteLLM proxy, which is OpenAI-compatible)")
    base = endpoint.get("base_url") or "https://api.openai.com/v1"
    return OpenAICompatibleClient(base, setup["model"].split("/", 1)[-1] if endpoint["api"] == "openai" else setup["model"], key, dict(setup.get("sampling", {})))
