"""Effort-injecting OpenAI proxy for Copilot CLI BYOK conditions (Copilot CLI sends no reasoning_effort). Forwards every request to
UPSTREAM unchanged except POST /v1/chat/completions bodies, where it sets reasoning_effort and chat_template_kwargs.reasoning_effort
to EFFORT when absent. Streams responses through. usage: effort_proxy.py LISTEN_HOST:PORT UPSTREAM_HOST:PORT EFFORT [MODEL_ALIAS]"""
import http.client, http.server, json, socketserver, sys
listen, upstream, effort = sys.argv[1], sys.argv[2], sys.argv[3]
alias = sys.argv[4] if len(sys.argv) > 4 else None
uh, up = upstream.rsplit(":", 1)

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _go(self, method):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
        if method == "POST" and self.path.endswith("/chat/completions") and body:
            d = json.loads(body)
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
        self.wfile.write(b"0\r\n\r\n"); self.wfile.flush(); c.close()
    def do_GET(self): self._go("GET")
    def do_POST(self): self._go("POST")

class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
h, p = listen.rsplit(":", 1); S((h, int(p)), H).serve_forever()
