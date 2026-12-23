"""Serve site/ locally with the same security headers Netlify uses: python scripts/serve.py [port]"""

import sys
import tomllib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADERS = tomllib.loads((ROOT / "netlify.toml").read_text(encoding="utf-8"))["headers"][0]["values"]


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # keep connections open between requests

    def end_headers(self):
        for name, value in HEADERS.items():
            if name != "Strict-Transport-Security":  # only makes sense over https
                self.send_header(name, value)
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 512


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"FinFlexx: http://localhost:{port}")
    Server(("127.0.0.1", port), partial(Handler, directory=str(ROOT / "site"))).serve_forever()
