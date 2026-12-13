"""Execution backends for ``me-bench run``.

- ``HarborBackend``: one ``harbor run`` per trial with the setup's agent, model and endpoint
  (flags verified against harbor 0.28.0 ``harbor run --help``); reads ``<job>/<trial>/result.json``.
- ``InspectBackend``: ``inspect eval`` for non-agentic Inspect tasks (verified against inspect-ai 0.3.x);
  one trial per sample and epoch, read from the JSON eval log.

Both return trial dicts with outcome, reward, timings and usage; ``runner`` adds identity, meters and cost.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

API_FORMATS = {"openai-compatible": "openai_chat_completions", "openai": "openai_chat_completions",
               "anthropic": "anthropic_messages", "gemini": "google_generate_content"}


def _seconds(span: dict | None) -> float | None:
    if not span or not span.get("started_at") or not span.get("finished_at"):
        return None
    parse = lambda v: dt.datetime.fromisoformat(v.replace("Z", "+00:00"))  # noqa: E731
    return round((parse(span["finished_at"]) - parse(span["started_at"])).total_seconds(), 3)


def harbor_model(setup: dict, endpoint: dict) -> str:
    model = setup["model"]
    if endpoint["api"] == "openai-compatible" and "/" not in model.split(":")[0]:
        return f"openai/{model}"
    return model


def trial_from_harbor(result: dict) -> dict:
    """TrialResult JSON -> outcome, reward, timings, usage (harbor/models/trial/result.py)."""
    reward = ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    exc = result.get("exception_info")
    ctx = result.get("agent_result") or {}
    if exc and reward is None:
        outcome = "error"
    else:
        outcome = "pass" if reward is not None and float(reward) >= 1.0 else "fail"
    return {
        "outcome": outcome,
        "reward": None if reward is None else float(reward),
        "error": f"{exc.get('exception_type')}: {str(exc.get('exception_message'))[:600]}" if exc else None,
        "timings": {"total_s": _seconds(result), "environment_setup_s": _seconds(result.get("environment_setup")),
                    "agent_setup_s": _seconds(result.get("agent_setup")),
                    "agent_s": _seconds(result.get("agent_execution")), "verifier_s": _seconds(result.get("verifier"))},
        "usage": {"input_tokens": ctx.get("n_input_tokens"), "cached_input_tokens": ctx.get("n_cache_tokens"),
                  "output_tokens": ctx.get("n_output_tokens"), "cost_usd": ctx.get("cost_usd"), "source": "harbor"},
        "agent": (result.get("agent_info") or {}).get("name"),
        "agent_version": (result.get("agent_info") or {}).get("version"),
    }


@dataclass
class HarborBackend:
    harbor: str = "harbor"
    environment: str = "docker"
    jobs_dir: Path = Path(".mebench/jobs")
    timeout: int = 7200
    name: str = "harbor"

    def command(self, task_dir: Path, setup: dict, endpoint: dict, harness: dict, base_url: str | None,
                job: str) -> list[str]:
        cmd = [self.harbor, "run", "-p", str(task_dir), "-a", harness["agent"], "-m", harbor_model(setup, endpoint),
               "-e", self.environment, "-n", "1", "-o", str(self.jobs_dir), "--job-name", job, "-y", "-q"]
        if base_url:
            cmd += ["--base-url", base_url]
            host = re.sub(r"^https?://([^/:]+).*$", r"\1", base_url)
            cmd += ["--allow-agent-host", host]
        if endpoint.get("api_key_env"):
            cmd += ["--api-key-name", endpoint["api_key_env"]]
        if endpoint["api"] in API_FORMATS:
            cmd += ["--api-format", API_FORMATS[endpoint["api"]]]
        effort = (setup.get("sampling") or {}).get("reasoning_effort")
        if effort:
            cmd += ["--effort", str(effort)]
        for key, value in sorted((harness.get("agent_kwargs") or {}).items()):
            cmd += ["--ak", f"{key}={json.dumps(value) if not isinstance(value, str) else value}"]
        for key, value in sorted((harness.get("agent_env") or {}).items()):
            cmd += ["--ae", f"{key}={os.path.expandvars(value)}"]
        return cmd

    def run(self, task_dir: Path, setup: dict, endpoint: dict, harness: dict, base_url: str | None,
            job: str) -> dict:
        started = time.monotonic()
        try:
            proc = subprocess.run(self.command(task_dir, setup, endpoint, harness, base_url, job),
                                  capture_output=True, text=True, timeout=self.timeout)
            tail = (proc.stdout + proc.stderr)[-1500:]
        except subprocess.TimeoutExpired:
            tail = f"harbor run timed out after {self.timeout}s"
        except FileNotFoundError:
            tail = f"harbor not found: {self.harbor}"
        results = sorted((Path(self.jobs_dir) / job).glob("*/result.json"))
        if not results:
            return {"outcome": "error", "reward": None, "error": tail or "no trial result",
                    "timings": {"total_s": round(time.monotonic() - started, 3)}, "usage": {}}
        trial = trial_from_harbor(json.loads(results[0].read_text()))
        trial["artifacts"] = {"harbor_trial": str(results[0].parent)}
        return trial


def inspect_model(setup: dict, endpoint: dict) -> tuple[str, dict[str, str]]:
    """Inspect model string plus env for the endpoint (``openai-api/<service>/<model>`` for local servers)."""
    if endpoint["api"] == "openai-compatible":
        service = re.sub(r"[^a-z0-9]+", "-", endpoint["id"].lower()).strip("-")
        key = os.environ.get(endpoint.get("api_key_env", ""), "") or "none"
        return f"openai-api/{service}/{setup['model']}", {f"{service.upper().replace('-', '_')}_API_KEY": key}
    env = {}
    if endpoint.get("api_key_env"):
        provider = setup["model"].split("/", 1)[0].upper()
        env[f"{provider}_API_KEY"] = os.environ.get(endpoint["api_key_env"], "")
    return setup["model"], env


def trials_from_inspect(log: dict) -> list[dict]:
    """Inspect EvalLog JSON -> one trial dict per sample/epoch (inspect_ai/log/_log.py)."""
    trials = []
    for sample in log.get("samples") or []:
        scores = sample.get("scores") or {}
        value = next(iter(scores.values()), {}).get("value") if scores else None
        passed = value in ("C", 1, 1.0, True) or (isinstance(value, (int, float)) and value >= 1)
        usage_by_model = sample.get("model_usage") or {}
        inp = sum(u.get("input_tokens", 0) + (u.get("input_tokens_cache_read") or 0)
                  + (u.get("input_tokens_cache_write") or 0) for u in usage_by_model.values()) if usage_by_model else None
        cached = sum((u.get("input_tokens_cache_read") or 0) for u in usage_by_model.values()) if usage_by_model else None
        out = sum(u.get("output_tokens", 0) for u in usage_by_model.values()) if usage_by_model else None
        cost = [u.get("total_cost") for u in usage_by_model.values()]
        error = sample.get("error")
        trials.append({
            "sample": str(sample.get("id")), "epoch": sample.get("epoch", 1),
            "outcome": "error" if error else ("pass" if passed else "fail"),
            "reward": None if value is None else (1.0 if passed else 0.0),
            "error": (error or {}).get("message") if isinstance(error, dict) else error,
            "timings": {"total_s": sample.get("total_time"), "agent_s": sample.get("working_time")},
            "usage": {"input_tokens": inp, "cached_input_tokens": cached, "output_tokens": out,
                      "cost_usd": sum(cost) if cost and all(c is not None for c in cost) else None,
                      "source": "inspect"},
        })
    return trials


@dataclass
class InspectBackend:
    inspect: str = "inspect"
    logs_dir: Path = Path(".mebench/inspect-logs")
    timeout: int = 7200
    name: str = "inspect"
    extra_env: dict = field(default_factory=dict)

    def command(self, task_file: Path, setup: dict, endpoint: dict, base_url: str | None, log_dir: Path,
                epochs: int) -> tuple[list[str], dict[str, str]]:
        model, env = inspect_model(setup, endpoint)
        cmd = [self.inspect, "eval", str(task_file), "--model", model, "--log-format", "json",
               "--log-dir", str(log_dir), "--display", "none", "--epochs", str(epochs)]
        if base_url:
            cmd += ["--model-base-url", base_url]
        sampling, limits = setup.get("sampling") or {}, setup.get("limits") or {}
        for key, flag in (("temperature", "--temperature"), ("top_p", "--top-p"),
                          ("reasoning_effort", "--reasoning-effort")):
            if key in sampling:
                cmd += [flag, str(sampling[key])]
        if "output_tokens" in limits:
            cmd += ["--max-tokens", str(limits["output_tokens"])]
        if "task_seconds" in limits:
            cmd += ["--time-limit", str(int(limits["task_seconds"]))]
        return cmd, env

    def run(self, task_file: Path, setup: dict, endpoint: dict, base_url: str | None, job: str,
            epochs: int = 1) -> list[dict] | dict:
        log_dir = Path(self.logs_dir) / job
        cmd, env = self.command(task_file, setup, endpoint, base_url, log_dir, epochs)
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout,
                                  env={**os.environ, **env, "PYTHONDONTWRITEBYTECODE": "1", **self.extra_env})
            tail = (proc.stdout + proc.stderr)[-1500:]
        except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
            tail = str(exc)
        logs = sorted(log_dir.glob("*.json"))
        if not logs:
            return {"outcome": "error", "reward": None, "error": tail or "no eval log", "timings": {}, "usage": {}}
        log = json.loads(logs[-1].read_text())
        results = log.get("results") or {}
        total, completed = results.get("total_samples"), results.get("completed_samples")
        if log.get("status") != "success" or not log.get("samples") or (total and completed != total):
            error = (log.get("error") or {}).get("message") if isinstance(log.get("error"), dict) else log.get("error")
            return {"outcome": "error", "reward": None, "usage": {}, "timings": {},
                    "error": f"inspect eval {log.get('status')}: {completed}/{total} samples; {error or tail[-300:]}"}
        return trials_from_inspect(log)
