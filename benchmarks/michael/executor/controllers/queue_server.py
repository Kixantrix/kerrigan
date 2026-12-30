"""Michael Bench cross-host work queue (runs as ops on the queue host's tailnet IP, port 8805 (dedicated, outside the 876x-878x bench-proxy range), reachable by both hosts'
mbench through their egress allowlists). GET /claim?alias=A&host=H&worker=W -> 200 next task name | 204 queue drained.
Queues: ~/nc/queues/<alias>.json (ordered task list, longest-expected-first); claims: ~/nc/queues/<alias>.claims.jsonl."""
import http.server, json, os, re, socketserver, sys, threading, time, urllib.parse
D = os.path.expanduser("~/nc/queues"); LOCK = threading.Lock()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        alias, host, worker = q.get("alias", ""), q.get("host", ""), q.get("worker", "")
        if u.path != "/claim" or not re.fullmatch(r"[A-Za-z0-9_.-]{1,120}", alias) or not re.fullmatch(r"[a-z0-9-]{1,16}", host):
            self.send_response(400); self.end_headers(); return
        with LOCK:
            try: order = json.load(open(f"{D}/{alias}.json"))
            except OSError: self.send_response(404); self.end_headers(); return
            cl = f"{D}/{alias}.claims.jsonl"
            claimed = {json.loads(l)["task"] for l in open(cl)} if os.path.exists(cl) else set()
            nxt = next((t for t in order if t not in claimed), None)
            if nxt:
                with open(cl, "a") as f: f.write(json.dumps({"t": round(time.time(), 2), "task": nxt, "host": host, "worker": worker}) + "\n")
        if nxt is None: self.send_response(204); self.end_headers(); return
        b = nxt.encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
h, p = sys.argv[1].rsplit(":", 1); S((h, int(p)), H).serve_forever()
