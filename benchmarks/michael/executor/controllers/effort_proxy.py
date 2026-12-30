"""Effort-injecting OpenAI proxy for Copilot CLI BYOK conditions (Copilot CLI sends no reasoning_effort). Forwards every request to
UPSTREAM unchanged except POST /v1/chat/completions bodies, where it sets reasoning_effort and chat_template_kwargs.reasoning_effort
to EFFORT when absent. Streams responses through unchanged. If MB_PROXY_LOG is set, appends one JSON line per chat
completion (start, first content/reasoning/tool delta, end, usage if the server sent it, delta-chunk count) for load metrics. usage: effort_proxy.py LISTEN_HOST:PORT UPSTREAM_HOST:PORT EFFORT [MODEL_ALIAS]"""
import http.client, http.server, json, os, socketserver, sys, threading, time
LOG = os.environ.get("MB_PROXY_LOG"); LOCK = threading.Lock()
# MB_PROXY_CAPTURE: append the request STRUCTURE of each chat completion (roles, content-part types and sizes, tool ids;
# never content or image data) for the v31-image-view wire check.
CAPTURE = os.environ.get("MB_PROXY_CAPTURE")

def shape(d):
    def part(p):
        if not isinstance(p, dict): return {"type": type(p).__name__}
        out = {"type": p.get("type")}
        if p.get("type") == "image_url":
            u = (p.get("image_url") or {}).get("url", "")
            out.update(scheme=u.split(":", 1)[0], mime=u[5:u.find(";")] if u.startswith("data:") else None, chars=len(u))
        elif p.get("type") == "text": out["chars"] = len(p.get("text") or "")
        return out
    msgs = []
    for m in d.get("messages", []):
        c = m.get("content")
        msgs.append({"role": m.get("role"), "content": [part(p) for p in c] if isinstance(c, list) else {"str": len(c or "")},
                     "tool_calls": len(m.get("tool_calls") or []), "tool_call_id": bool(m.get("tool_call_id"))})
    return {"model": d.get("model"), "stream": d.get("stream"), "messages": msgs, "tools": len(d.get("tools") or [])}

listen, upstream, effort = sys.argv[1], sys.argv[2], sys.argv[3]
alias = sys.argv[4] if len(sys.argv) > 4 else None
uh, up = upstream.rsplit(":", 1)

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _go(self, method):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
        t0 = time.time(); chat = method == "POST" and self.path.endswith("/chat/completions") and bool(body)
        st = {"first": None, "usage": None, "timings": None, "chunks": 0, "buf": b""}
        if chat:
            d = json.loads(body)
            if CAPTURE:
                with LOCK, open(CAPTURE, "a") as f: f.write(json.dumps({"t": round(time.time(), 3), **shape(d)}) + "\n")
            if effort != "none":
                d.setdefault("reasoning_effort", effort)
                d.setdefault("chat_template_kwargs", {}).setdefault("reasoning_effort", effort)
            if alias: d["model"] = alias
            body = json.dumps(d).encode()
        c = http.client.HTTPConnection(uh, int(up), timeout=7200)
        hdr = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        hdr["Host"] = upstream
        if body is not None: hdr["Content-Length"] = str(len(body))
        c.request(method, self.path, body=body, headers=hdr)
        r = c.getresponse()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "connection", "content-length"): self.send_header(k, v)
        self.send_header("Transfer-Encoding", "chunked"); self.send_header("Connection", "close"); self.end_headers()
        while True:
            chunk = r.read1(65536) if hasattr(r, "read1") else r.read(65536)
            if not chunk: break
            self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk)); self.wfile.flush()
            if chat and LOG: self._scan(st, chunk)
        self.wfile.write(b"0\r\n\r\n"); self.wfile.flush(); c.close()
        if chat and LOG:
            if st["buf"].strip(): self._scan(st, b"\n")
            rec = {"t0": round(t0, 3), "ttft": None if st["first"] is None else round(st["first"] - t0, 3), "t_end": round(time.time(), 3),
                   "status": r.status, "usage": st["usage"], "timings": st["timings"], "delta_chunks": st["chunks"]}
            with LOCK, open(LOG, "a") as f: f.write(json.dumps(rec) + "\n")
    def _scan(self, st, chunk):
        st["buf"] += chunk
        *lines, st["buf"] = st["buf"].split(b"\n")
        for ln in lines:
            ln = ln.strip()
            if not ln.startswith(b"data:") or ln == b"data: [DONE]": continue
            try: d = json.loads(ln[5:])
            except ValueError: continue
            if d.get("usage"): st["usage"] = d["usage"]
            if d.get("timings"): st["timings"] = {k: d["timings"].get(k) for k in ("prompt_n", "predicted_n", "cache_n", "prompt_ms", "predicted_ms") if k in d["timings"]}
            for ch in d.get("choices") or []:
                dl = ch.get("delta") or ch.get("message") or {}
                if any(dl.get(k) for k in ("content", "reasoning_content", "reasoning", "tool_calls")):
                    st["chunks"] += 1
                    if st["first"] is None: st["first"] = time.time()
    def do_GET(self): self._go("GET")
    def do_POST(self): self._go("POST")

class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
h, p = listen.rsplit(":", 1); S((h, int(p)), H).serve_forever()
