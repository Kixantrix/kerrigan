#!/usr/bin/env python3
"""Dev server for the preview harness.

Identical to `python -m http.server` except that it tells the browser never to
cache anything. Without that, editing a module and reloading silently shows you
the previous version, which is a genuinely confusing way to lose half an hour
while tuning the art.

    python serve.py [port]
"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8731
ROOT = Path(__file__).resolve().parent


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def log_message(self, fmt, *args):
        # The default per-request logging drowns out anything useful.
        pass


def main() -> None:
    handler = partial(NoCacheHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", PORT), handler) as httpd:
        print(f"Voxel Solar System preview: http://127.0.0.1:{PORT}/")
        print("Ctrl+C to stop.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")


if __name__ == "__main__":
    main()
