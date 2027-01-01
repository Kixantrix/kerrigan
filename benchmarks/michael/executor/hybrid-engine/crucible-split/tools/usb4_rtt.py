"""USB4 thunderbolt-net round-trip probe (stdlib only). server: rtt.py serve BIND_IP PORT SECONDS ; client: rtt.py client SERVER_IP PORT
Echo of N-byte messages over TCP (TCP_NODELAY) and UDP (non-blocking busy-poll); reports p50/p90/p99 microseconds."""
import socket, sys, time, json, threading
mode = sys.argv[1]
def recvall(s, n):
    b = bytearray(n); v = memoryview(b); got = 0
    while got < n:
        k = s.recv_into(v[got:], n - got)
        if not k: raise EOFError
        got += k
    return b
if mode == "serve":
    ip, port, secs = sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    deadline = time.time() + secs
    def tcp():
        ls = socket.socket(); ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); ls.bind((ip, port)); ls.listen(1); ls.settimeout(secs)
        try: c, _ = ls.accept()
        except Exception: return
        c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        try:
            while time.time() < deadline:
                hdr = recvall(c, 4); n = int.from_bytes(hdr, "little"); data = recvall(c, n); c.sendall(hdr + data)
        except Exception: pass
        c.close(); ls.close()
    def udp():
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 22)
        u.bind((ip, port + 1)); u.setblocking(False)
        while time.time() < deadline:
            try: d, a = u.recvfrom(65536); u.sendto(d, a)
            except BlockingIOError: pass
        u.close()
    t = threading.Thread(target=tcp); t.start(); udp(); t.join()
else:
    ip, port = sys.argv[2], int(sys.argv[3]); out = {}
    def stats(v):
        v.sort(); q = lambda p: round(v[int(p * (len(v) - 1))] * 1e6, 1); return {"p50": q(.5), "p90": q(.9), "p99": q(.99), "max": q(1.0)}
    s = socket.create_connection((ip, port)); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    for n in (64, 4096, 24576, 49152, 65536):
        msg = n.to_bytes(4, "little") + bytes(n); v = []
        for i in range(2200):
            t0 = time.perf_counter(); s.sendall(msg); recvall(s, n + 4); dt = time.perf_counter() - t0
            if i >= 200: v.append(dt)
        out[f"tcp_{n}"] = stats(v)
    s.close()
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.setblocking(False)
    for n in (64, 4096, 24576, 49152, 65000):
        v = []; payload = bytes(n); lost = 0
        for i in range(2200):
            t0 = time.perf_counter(); u.sendto(payload, (ip, port + 1))
            while True:
                try: u.recvfrom(65536); break
                except BlockingIOError:
                    if time.perf_counter() - t0 > 0.05: lost += 1; break
            dt = time.perf_counter() - t0
            if i >= 200: v.append(dt)
        out[f"udp_{n}"] = {**stats(v), "lost": lost}
    print(json.dumps(out))
