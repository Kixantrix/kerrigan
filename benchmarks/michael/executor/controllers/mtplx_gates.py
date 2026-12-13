"""MTPLX 3.0.0 Mac gates (a)-(d) for Michael Bench, one bounded run.

usage: mtplx_gates.py ROOT [--keep-serving]
(a) plain + tool-call smoke; (b) ~100K conversation -> server exit -> restart -> SSD restore, same continuation with
near-zero resume prefill, TTFT cold vs restored; (c) real memory at a 261,632-token prompt (fit sampler alongside);
(d) native MTP drafting on (depth 3, actual draft/accept counters). Deterministic synthetic fixtures from the Local AI
setup prep (no task content). Requests: temperature 0, thinking off, sequential, finite deadlines.
The launcher execs the exact argv/env of `mtplx serve --dry-run --json` (so the listener is the only server process).
Leaves the server running with --keep-serving if every gate passes; otherwise stops it. Never touches the standing
server (the caller boots it out / restores it).
"""
import hashlib, http.client, json, os, signal, sqlite3, subprocess, sys, time, uuid
from pathlib import Path

W = Path("/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/mtplx300")
PREP = Path.home() / "Library/Application Support/LocalModelEval/qwen4-mtplx300-20261212"
PACK = PREP / "hf-cache/models--Youssofal--Qwen4-35B-A3B-MTPLX-Bare-Speed/snapshots/9d7fca1a8fedd188444026d8fd47408ec8743deb"
PORT = 8092
MODEL = "youssofal-qwen4-35b-a3b-mtplx-bare-speed"
EXPECTED = "cb300-A732|cb300-M514|cb300-Z918"
ROOT = Path(sys.argv[1]).resolve()
KEEP = "--keep-serving" in sys.argv
ROOT.mkdir(parents=True, exist_ok=True)
BANK = ROOT / "session-bank"
REQLOG = ROOT / "request-log.jsonl"
proc = None


def log(*a):
    line = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with (ROOT / "gates.log").open("a") as f:
        f.write(line + "\n")


def save(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=1, sort_keys=True) + "\n")


def serve_argv():
    cli = [str(W / "runtime/bin/mtplx"), "serve", "--model", str(PACK), "--host", "127.0.0.1", "--port", str(PORT),
           "--context-window", "262144", "--scheduler-mode", "serial", "--max-active-requests", "1",
           "--decode-batch-max", "1", "--ngram-table", "ssd", "--ngram-prewarm", "off", "--ssd-session-cache", "on",
           "--ssd-session-cache-dir", str(BANK), "--attention-quant", "exact", "--depth", "3", "--warmup-tokens", "0",
           "--offline", "--yes", "--no-drafter", "--max-tokens", "32768", "--default-temperature", "0.6",
           "--default-top-p", "0.95", "--default-top-k", "20", "--default-presence-penalty", "0.0",
           "--fan-mode", "default", "--generation-mode", "mtp", "--speculation", "mtp"]
    env = server_env()
    out = subprocess.run(cli + ["--dry-run", "--json"], capture_output=True, text=True, timeout=120, env=env)
    if out.returncode:
        raise RuntimeError("dry_run_failed:" + out.stderr[-2000:])
    plan = json.loads(out.stdout)
    return cli, plan


def server_env():
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "TMPDIR", "USER", "LOGNAME", "SHELL")}
    env.update(HOME=str(W / "home"), HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", MTPLX_GPU_KEEPALIVE="0",
               MTPLX_REQUEST_LOG_JSONL=str(REQLOG), MTPLX_REQUEST_LOG_CONTENT="0")
    return env


def get(path, timeout=10):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
    try:
        c.request("GET", path)
        r = c.getresponse()
        body = r.read(8 << 20)
        if r.status != 200:
            raise RuntimeError(f"GET {path} {r.status}: {body[:500]!r}")
        return json.loads(body)
    finally:
        c.close()


def launch(tag):
    global proc
    cli, plan = serve_argv()
    save(f"launch-{tag}.json", {"public_cli_argv": cli, "dry_run": plan, "at": time.time()})
    env = server_env()
    env.update(plan["env"])
    t0 = time.monotonic()
    proc = subprocess.Popen(plan["argv"], env=env, stdout=(ROOT / f"server-{tag}.log").open("ab"),
                            stderr=subprocess.STDOUT, start_new_session=True)
    log("launch", tag, "pid", proc.pid)
    while time.monotonic() - t0 < 900:
        if proc.poll() is not None:
            raise RuntimeError(f"server_exited_during_load rc={proc.returncode}")
        try:
            h = get("/health", 3)
            if h.get("ok") is True:
                models = get("/v1/models")
                save(f"health-{tag}.json", {"health": h, "models": models, "loadSeconds": time.monotonic() - t0})
                log("ready", tag, f"{time.monotonic() - t0:.0f}s", [m.get("id") for m in models.get("data", [])])
                return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("server_not_ready_900s")


def stop(tag):
    global proc
    if proc is None:
        return
    proc.send_signal(signal.SIGINT)
    try:
        proc.wait(90)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(30)
    log("stopped", tag, "rc", proc.returncode)
    proc = None


def request(name, messages, *, session, tools=None, max_tokens=256, timeout=1800):
    rid = "chatcmpl-mb-mtplx300-" + str(uuid.uuid4())
    body = {"model": MODEL, "messages": messages, "stream": True, "stream_options": {"include_usage": True},
            "max_tokens": max_tokens, "temperature": 0.0, "top_p": 1.0, "top_k": 0, "seed": 91827,
            "enable_thinking": False, "chat_template_kwargs": {"enable_thinking": False}}
    if tools:
        body.update(tools=tools, tool_choice="auto")
    raw = json.dumps(body).encode()
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
    start = time.monotonic()
    first, content, calls, usage, stats, finish, done = None, "", {}, None, {}, None, False
    try:
        c.request("POST", "/v1/chat/completions", body=raw, headers={
            "Content-Type": "application/json", "x-mtplx-request-id": rid, "x-mtplx-session-id": session})
        r = c.getresponse()
        if r.status != 200:
            raise RuntimeError(f"status {r.status}: {r.read(4096)!r}")
        while True:
            if time.monotonic() - start > timeout:
                raise TimeoutError("request_deadline")
            line = r.readline(1 << 22)
            if not line:
                break
            if not line.startswith(b"data:"):
                continue
            p = line[5:].strip()
            if p == b"[DONE]":
                done = True
                break
            ch = json.loads(p)
            if ch.get("error"):
                raise RuntimeError("stream_error " + json.dumps(ch["error"]))
            usage = ch.get("usage") or usage
            stats.update(ch.get("mtplx_stats") or {})
            for choice in ch.get("choices", []):
                d = choice.get("delta") or {}
                if (d.get("content") or d.get("tool_calls")) and first is None:
                    first = time.monotonic() - start
                content += d.get("content") or ""
                for call in d.get("tool_calls") or []:
                    v = calls.setdefault(call["index"], {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                    v["id"] += call.get("id") or ""
                    fn = call.get("function") or {}
                    v["function"]["name"] += fn.get("name") or ""
                    v["function"]["arguments"] += fn.get("arguments") or ""
                finish = choice.get("finish_reason") or finish
    finally:
        c.close()
    if not done or usage is None:
        raise RuntimeError(f"{name}: incomplete stream")
    msg = {"role": "assistant", "content": content}
    if calls:
        msg["tool_calls"] = [calls[k] for k in sorted(calls)]
    res = {"request_id": rid, "session": session, "message": msg, "usage": usage, "stats": stats, "finish": finish,
           "ttft_s": first, "elapsed_s": time.monotonic() - start, "request_sha256": hashlib.sha256(raw).hexdigest()}
    save(f"req-{name}.json", res)
    log("req", name, "prompt", usage.get("prompt_tokens"), "out", usage.get("completion_tokens"),
        f"ttft {first if first is None else round(first, 2)}s", f"wall {res['elapsed_s']:.1f}s", repr(content[:80]))
    return res


def log_row(rid):
    until = time.monotonic() + 30
    while time.monotonic() < until:
        if REQLOG.exists():
            rows = [json.loads(x) for x in REQLOG.read_text().splitlines() if x.strip()]
            m = [x for x in rows if x.get("request_id") == rid]
            if m:
                return m[-1]
        time.sleep(0.2)
    raise RuntimeError("request_log_row_missing")


def wait_ssd(prev):
    until = time.monotonic() + 180
    while time.monotonic() < until:
        v = get("/admin/cache/ssd")
        if v.get("enabled") and v.get("writes_completed", 0) > prev:
            return v
        time.sleep(0.5)
    raise RuntimeError("ssd_write_not_completed")


def bank_rows():
    db = BANK / "manifest.sqlite"
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute("SELECT entry_id,prefix_len,mtp_enabled,template_hash,mtp_history_policy,"
                                              "snapshot_epoch,mtp_snapshot_epoch FROM entries")]


def sampler(tag):
    stopf = ROOT / f"sampler-{tag}.STOP"
    env = dict(os.environ, MB_FIT_PGREP=f"mtplx.server.openai.*--port {PORT}")
    return stopf, subprocess.Popen([sys.executable, str(Path(__file__).with_name("mac_fit_sampler.py")),
                                    str(ROOT / f"samples-{tag}.jsonl"), str(stopf), "7200", "2"], env=env)


def gate(name, fn):
    log("gate", name, "start")
    try:
        out = fn()
    except Exception as e:
        save(f"gate-{name}-FAIL.json", {"type": type(e).__name__, "reason": str(e)[:4000], "at": time.time()})
        log("gate", name, "FAIL", type(e).__name__, str(e)[:500])
        raise
    save(f"gate-{name}-PASS.json", {**out, "at": time.time()})
    log("gate", name, "PASS")
    return out


TOOL = [{"type": "function", "function": {"name": "echo_nonce", "description": "Return a synthetic nonce; no external action.",
         "parameters": {"type": "object", "properties": {"nonce": {"type": "string"}}, "required": ["nonce"],
                        "additionalProperties": False}}}]


def gate_a():
    plain = request("smoke-plain", [{"role": "user", "content": "Reply with exactly READY_QWEN4 and nothing else."}],
                    session="mb-smoke")
    if plain["message"]["content"].strip() != "READY_QWEN4":
        raise RuntimeError("plain_smoke_wrong: " + plain["message"]["content"][:200])
    tool = request("smoke-tool", [{"role": "user", "content": "Call echo_nonce with nonce N-4417 now."}],
                   session="mb-smoke-tool", tools=TOOL)
    calls = tool["message"].get("tool_calls") or []
    if not calls or calls[0]["function"]["name"] != "echo_nonce" or \
            json.loads(calls[0]["function"]["arguments"]).get("nonce") != "N-4417":
        raise RuntimeError("tool_smoke_wrong: " + json.dumps(tool["message"])[:400])
    back = request("smoke-tool-result", [{"role": "user", "content": "Call echo_nonce with nonce N-4417 now."},
                   tool["message"], {"role": "tool", "tool_call_id": calls[0]["id"], "content": "N-4417 echoed"},
                   ], session="mb-smoke-tool", tools=TOOL)
    return {"plain": plain["message"]["content"], "toolCall": calls[0], "finish": tool["finish"],
            "afterToolResult": back["message"]["content"][:300]}


def gate_b():
    fx = json.loads((PREP / "curriculum-100352.json").read_bytes())
    msgs = fx["messages"]
    w0 = get("/admin/cache/ssd").get("writes_completed", 0)
    cold = request("100k-cold", msgs, session="mb-persist", max_tokens=64)
    if cold["message"]["content"].strip() != "PRIMER_OK":
        raise RuntimeError("100k_prime_wrong: " + cold["message"]["content"][:200])
    wait_ssd(w0)
    probe = [*msgs, cold["message"], {"role": "user", "content":
             "Return the synthetic ledger alpha, middle, omega values joined by |, with no spaces or other text."}]
    w1 = get("/admin/cache/ssd").get("writes_completed", 0)
    ref = request("100k-reference", probe, session="mb-persist", max_tokens=64)
    if ref["message"]["content"].strip() != EXPECTED:
        raise RuntimeError("100k_reference_wrong: " + ref["message"]["content"][:200])
    wait_ssd(w1)
    rows_before = bank_rows()
    refrow = log_row(ref["request_id"])
    stop("b-cold")
    launch("b-restored")
    res = request("100k-restored", probe, session="mb-persist", max_tokens=64)
    row = log_row(res["request_id"])
    new = row.get("new_prefill_tokens")
    ok = (res["message"]["content"] == ref["message"]["content"] and row.get("cache_source") == "ssd"
          and row.get("ssd_cache_hit") is True and isinstance(new, int) and new <= 512
          and row.get("cached_tokens", 0) >= 100000 and res["ttft_s"] < cold["ttft_s"])
    out = {"promptTokensCold": cold["usage"]["prompt_tokens"], "coldTtftS": cold["ttft_s"],
           "referenceTtftS": ref["ttft_s"], "restoredTtftS": res["ttft_s"], "referenceRow": refrow, "restoredRow": row,
           "sameContinuation": res["message"]["content"] == ref["message"]["content"], "bankBefore": rows_before,
           "bankAfter": bank_rows(), "note": "OS file page cache not purged between exit and restart"}
    if not ok:
        save("gate-b-evidence.json", out)
        raise RuntimeError("ssd_restore_unproved: " + json.dumps({k: row.get(k) for k in
                           ("cache_source", "ssd_cache_hit", "new_prefill_tokens", "cached_tokens")}))
    return out


def gate_c():
    fx = json.loads((PREP / "curriculum-261632.json").read_bytes())
    stopf, sp = sampler("c")
    try:
        time.sleep(4)
        fit = request("262k-fit", fx["messages"], session="mb-fit", max_tokens=256, timeout=3000)
        time.sleep(4)
    finally:
        stopf.touch()
        sp.wait(30)
    samples = [json.loads(x) for x in (ROOT / "samples-c.jsonl").read_text().splitlines() if x.strip()]
    peak = max((s.get("physFootprintPeak") or s.get("physFootprint") or 0) for s in samples)
    wired = max((s.get("wiredBytes") or 0) for s in samples)
    press = sorted({s.get("pressure") for s in samples if s.get("pressure")})
    swap = [s.get("swapUsedBytes") for s in samples if s.get("swapUsedBytes") is not None]
    if fit["message"]["content"].strip() != "PRIMER_OK":
        raise RuntimeError("262k_fit_wrong: " + fit["message"]["content"][:200])
    return {"promptTokens": fit["usage"]["prompt_tokens"], "ttftS": fit["ttft_s"], "wallS": fit["elapsed_s"],
            "physFootprintPeakBytes": peak, "systemWiredMaxBytes": wired, "pressureSeen": press,
            "swapUsedFirstLast": [swap[0], swap[-1]] if swap else None, "samples": len(samples)}


def gate_d():
    p = [{"role": "user", "content": "Output the integers 1 through 32 as a JSON array, no markdown and no commentary."}]
    r = request("mtp-depth3", p, session="mb-mtp", max_tokens=256)
    row = log_row(r["request_id"])
    keys = ("mtp_depth", "verify_calls", "drafted_tokens", "accepted_drafts", "rejected_drafts", "accepted_by_depth",
            "drafted_by_depth", "bonus_tokens", "generation_mode", "mtp_history_policy")
    counters = {k: row.get(k) for k in keys}
    if json.loads(r["message"]["content"]) != list(range(1, 33)):
        raise RuntimeError("mtp_output_wrong")
    if counters["mtp_depth"] != 3 or not all(isinstance(counters[k], (int, float)) and counters[k] > 0
                                            for k in ("verify_calls", "drafted_tokens", "accepted_drafts")):
        raise RuntimeError("mtp_counters_unproved: " + json.dumps(counters))
    return {"counters": counters, "row": row}


def main():
    t0 = time.time()
    log("gates start root", ROOT)
    try:
        launch("a")
        only = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--gates=")), "abcd")
        for g in only:
            gate(g, {"a": gate_a, "b": gate_b, "c": gate_c, "d": gate_d}[g])
        save("ALL-GATES-PASS.json", {"at": time.time(), "seconds": time.time() - t0})
        log("ALL GATES PASS")
        if KEEP:
            save("serving.json", {"pid": proc.pid, "port": PORT})
            log("keeping server", proc.pid)
            return 0
        return 0
    except Exception as e:
        log("STOPPED at failure:", type(e).__name__, str(e)[:300])
        return 1
    finally:
        if not (KEEP and (ROOT / "ALL-GATES-PASS.json").exists()):
            stop("final")


if __name__ == "__main__":
    sys.exit(main())
