"""Verify the standing MTPLX LaunchAgent on 127.0.0.1:8090 (user decision 2026-12-13).
usage: verify_standing_mtplx.py OUT_DIR
1) health + model id; 2) one short chat (thinking default, Qwen sampling defaults) with tok/s; 3) ~100K conversation,
   then `launchctl kickstart -k` (service restart), same continuation with SSD restore (request log: cache_source ssd,
   near-zero new prefill); 4) relogin simulation: bootout + bootstrap of the plist (RunAtLoad) and health again;
   5) preflight: no other model server resident."""
import json, subprocess, sys, time, uuid, http.client
from pathlib import Path

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
B = Path.home() / "Library/Application Support/LocalModelEval/mtplx300-standing"
PREP = Path.home() / "Library/Application Support/LocalModelEval/qwen4-mtplx300-20261212"
PLIST = Path.home() / "Library/LaunchAgents/local.qwen4-mtplx.plist"
REQLOG = B / "logs/request-log.jsonl"
res = {}


def get(path, t=5):
    c = http.client.HTTPConnection("127.0.0.1", 8090, timeout=t)
    try:
        c.request("GET", path); r = c.getresponse(); return r.status, json.loads(r.read(8 << 20))
    finally:
        c.close()


def wait_ready(limit=600):
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit:
        try:
            s, h = get("/health", 3)
            if s == 200 and h.get("ok") is True:
                return time.monotonic() - t0
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("not ready")


def chat(messages, session, max_tokens=256, deterministic=True):
    rid = "chatcmpl-mb-standing-" + str(uuid.uuid4())
    body = {"model": "qwen4-35b-a3b", "messages": messages, "stream": True, "stream_options": {"include_usage": True},
            "max_tokens": max_tokens}
    if deterministic:
        body.update(temperature=0.0, top_p=1.0, top_k=0, seed=7, chat_template_kwargs={"enable_thinking": False})
    c = http.client.HTTPConnection("127.0.0.1", 8090, timeout=1800)
    t0 = time.monotonic(); first = None; text = ""; usage = None; stats = {}
    c.request("POST", "/v1/chat/completions", json.dumps(body).encode(),
              {"Content-Type": "application/json", "x-mtplx-request-id": rid, "x-mtplx-session-id": session})
    r = c.getresponse()
    assert r.status == 200, r.read(2000)
    while True:
        line = r.readline(1 << 22)
        if not line or line.strip() == b"data: [DONE]":
            break
        if not line.startswith(b"data:"):
            continue
        ch = json.loads(line[5:]); usage = ch.get("usage") or usage; stats.update(ch.get("mtplx_stats") or {})
        for x in ch.get("choices", []):
            d = x.get("delta") or {}
            if (d.get("content") or d.get("reasoning_content") or d.get("reasoning")) and first is None:
                first = time.monotonic() - t0
            text += d.get("content") or ""
    c.close()
    wall = time.monotonic() - t0
    out = usage.get("completion_tokens", 0)
    return {"request_id": rid, "text": text, "usage": usage, "ttft_s": first, "wall_s": wall,
            "decode_tok_s": out / (wall - first) if first and wall > first else None}


def row(rid):
    for _ in range(100):
        if REQLOG.exists():
            m = [json.loads(x) for x in REQLOG.read_text().splitlines() if rid in x]
            if m:
                return m[-1]
        time.sleep(0.3)
    return {}


def ssd_writes():
    try:
        return get("/admin/cache/ssd")[1].get("writes_completed", 0)
    except Exception:
        return None


def wait_ssd(prev):
    for _ in range(360):
        w = ssd_writes()
        if w is not None and w > prev:
            return w
        time.sleep(0.5)
    raise RuntimeError("ssd write not completed")


s, h = get("/health"); _, m = get("/v1/models")
res["health"] = {"ok": h.get("ok"), "model": h.get("model"), "ids": [d["id"] for d in m["data"]]}
short = chat([{"role": "user", "content": "In two sentences, why do people use version control?"}], "mb-standing-short",
             max_tokens=1024, deterministic=False)
res["shortChat"] = {k: short[k] for k in ("ttft_s", "wall_s", "decode_tok_s", "usage")} | {"text": short["text"][:300]}
print("short chat", res["shortChat"], flush=True)

fx = json.loads((PREP / "curriculum-100352.json").read_bytes())["messages"]
w0 = ssd_writes(); cold = chat(fx, "mb-standing-persist", 64); wait_ssd(w0)
probe = [*fx, {"role": "assistant", "content": cold["text"]}, {"role": "user", "content":
         "Return the synthetic ledger alpha, middle, omega values joined by |, with no spaces or other text."}]
w1 = ssd_writes(); ref = chat(probe, "mb-standing-persist", 64); wait_ssd(w1)
print("cold", cold["ttft_s"], cold["text"], "ref", ref["text"], flush=True)
subprocess.run(["launchctl", "kickstart", "-k", "gui/501/local.qwen4-mtplx"], check=True, timeout=120)
time.sleep(3); restart_s = wait_ready()
again = chat(probe, "mb-standing-persist", 64); r = row(again["request_id"])
res["ssdRestore"] = {"coldTtftS": cold["ttft_s"], "coldText": cold["text"], "reference": ref["text"],
                     "afterRestartText": again["text"], "afterRestartTtftS": again["ttft_s"], "restartReadyS": restart_s,
                     "sameContinuation": again["text"] == ref["text"],
                     "row": {k: r.get(k) for k in ("cache_source", "ssd_cache_hit", "new_prefill_tokens", "cached_tokens",
                                                   "cache_restore_time_s")}}
print("ssd", res["ssdRestore"], flush=True)

subprocess.run(["launchctl", "bootout", "gui/501/local.qwen4-mtplx"], timeout=120)
for _ in range(60):
    if subprocess.run(["/usr/bin/pgrep", "-f", "mtplx.server.openai.*--port 8090"], capture_output=True).returncode:
        break
    time.sleep(1)
subprocess.run(["launchctl", "bootstrap", "gui/501", str(PLIST)], check=True, timeout=60)
res["relogin"] = {"readyS": wait_ready(), "print": [l.strip() for l in subprocess.run(
    ["launchctl", "print", "gui/501/local.qwen4-mtplx"], capture_output=True, text=True).stdout.splitlines()
    if l.strip().startswith(("state =", "pid =", "runs ="))]}
print("relogin", res["relogin"], flush=True)

sys.path.insert(0, str(Path(__file__).parent))
import mac_preflight
pre = mac_preflight.preflight(8090)
res["preflight"] = {"targetPid": pre["targetPid"], "refusals": pre["refusals"], "baseline": pre["baseline"]}
res["ok"] = (res["health"]["ok"] is True and "qwen4-35b-a3b" in res["health"]["ids"] and res["ssdRestore"]["sameContinuation"]
             and res["ssdRestore"]["row"].get("cache_source") == "ssd" and not pre["refusals"])
(OUT / "verify.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
print("OK" if res["ok"] else "NOT OK", flush=True)
