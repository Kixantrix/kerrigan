import io
import json

from mebench import executors, harbor_checks, models


def test_harbor_executor_command_and_result_parsing(tmp_path):
    ex = executors.HarborExecutor(harbor="/opt/harbor", jobs_dir=tmp_path)
    assert ex.command(tmp_path / "t", "oracle", "j") == [
        "/opt/harbor", "run", "-p", str(tmp_path / "t"), "-a", "oracle", "-e", "docker", "-n", "1",
        "-o", str(tmp_path), "--job-name", "j", "-y", "-q"]
    trial = executors.parse_harbor_result({"verifier_result": {"rewards": {"reward": 1}},
                                           "started_at": "2026-12-13T10:00:00Z",
                                           "finished_at": "2026-12-13T10:01:30Z"}, "oracle", 99.0)
    assert trial.passed and trial.seconds == 90.0
    crashed = executors.parse_harbor_result({"exception_info": {"exception_type": "DockerError",
                                                                "exception_message": "boom"}}, "nop", 3.0)
    assert crashed.error == "DockerError: boom" and crashed.reward is None


def test_harbor_executor_missing_binary_is_an_error(tmp_path):
    trial = executors.HarborExecutor(harbor=str(tmp_path / "nope"), jobs_dir=tmp_path).run(tmp_path, "nop")
    assert trial.error.startswith("harbor not found")


def test_harbor_check_command():
    cmd = harbor_checks.check_command("harbor", "t", "jobs", "j", model="m", rubric="r.toml")
    assert cmd == ["harbor", "check", "t", "-o", "jobs", "--job-name", "j", "-e", "docker", "-q",
                   "-m", "m", "-r", "r.toml"]


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_model_clients_build_requests_without_network(monkeypatch):
    sent = []

    def fake_urlopen(req, timeout):
        sent.append((req.full_url, dict(req.header_items()), json.loads(req.data)))
        if "anthropic" in req.full_url:
            return FakeResponse(json.dumps({"content": [{"type": "text", "text": "hi"}]}).encode())
        return FakeResponse(json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode())

    monkeypatch.setattr(models.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setenv("LOCAL_KEY", "k1")
    profile = {"endpoints": [
        {"id": "box", "kind": "local", "api": "openai-compatible", "base_url": "http://box:8000/v1",
         "api_key_env": "LOCAL_KEY"},
        {"id": "anthropic", "kind": "cloud", "api": "anthropic", "api_key_env": "LOCAL_KEY"},
        {"id": "copilot", "kind": "cloud", "api": "copilot"}]}
    local = models.client_for({"endpoint": "box", "model": "qwen4", "sampling": {"temperature": 0}}, profile)
    assert local.complete([{"role": "user", "content": "x"}]) == "ok"
    url, headers, body = sent[-1]
    assert url == "http://box:8000/v1/chat/completions" and headers["Authorization"] == "Bearer k1"
    assert body["model"] == "qwen4" and body["temperature"] == 0
    claude = models.client_for({"endpoint": "anthropic", "model": "anthropic/claude-sonnet-5.5"}, profile)
    assert claude.complete([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]) == "hi"
    url, headers, body = sent[-1]
    assert body["model"] == "claude-sonnet-5.5" and body["system"] == "s" and headers["X-api-key"] == "k1"
    try:
        models.client_for({"endpoint": "copilot", "model": "m"}, profile)
    except NotImplementedError as exc:
        assert "LiteLLM" in str(exc)
    else:
        raise AssertionError("copilot auditors are not supported yet")
