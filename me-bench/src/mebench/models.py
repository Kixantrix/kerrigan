"""Model clients for audits: OpenAI-compatible chat completions and Anthropic messages (stdlib, no SDK)."""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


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


def client_for(setup: dict, profile: dict) -> ModelClient:
    endpoint = next(e for e in profile["endpoints"] if e["id"] == setup["endpoint"])
    key = os.environ.get(endpoint["api_key_env"]) if endpoint.get("api_key_env") else None
    if endpoint["api"] == "anthropic":
        return AnthropicClient(setup["model"], key, endpoint.get("base_url") or AnthropicClient.base_url)
    if endpoint["api"] not in ("openai-compatible", "openai"):
        raise NotImplementedError(f"auditor endpoint api {endpoint['api']!r} is not supported yet "
                                  "(point it at a LiteLLM proxy, which is OpenAI-compatible)")
    base = endpoint.get("base_url") or "https://api.openai.com/v1"
    return OpenAICompatibleClient(base, setup["model"].split("/", 1)[-1] if endpoint["api"] == "openai" else setup["model"], key, dict(setup.get("sampling", {})))
