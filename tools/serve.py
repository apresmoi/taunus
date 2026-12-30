"""Serve the built website on this computer, as GitHub Pages would.

Usage: python3 tools/serve.py [port] [folder]        http://localhost:4180 from web/dist

An address without a file of its own gets the website's 404.html, which is the website too, whatever its language.
Only this computer can reach it. That is also why the website may write one file here: where the owner says the
microphones were.
"""
import io
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from places import CAR, RESULTS, ROOT

RECORDING = RESULTS / "noise-runs/20261226"  # the latest
PLACED = f"/cars/{CAR}/private/noise/placed.json"


class Site(SimpleHTTPRequestHandler):
    def send_head(self):
        path = Path(self.translate_path(self.path))
        lost = Path(self.directory) / "404.html"
        if path.is_file() or (path / "index.html").is_file() or not lost.exists():
            return super().send_head()
        page = lost.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        return io.BytesIO(page)

    def do_GET(self):
        if self.path != PLACED:
            return super().do_GET()
        file = RECORDING / "owner-places.json"
        self.answer(200, file.read_bytes() if file.exists() else b'{"places": {}}')

    def do_PUT(self):
        """Keeps where the microphones were. Another website can't ask for that, because the browser asks here first."""
        size = int(self.headers.get("Content-Length") or 0)
        host = (self.headers.get("Host") or "").split(":")[0]
        if self.path != PLACED or host not in ("localhost", "127.0.0.1") or not 0 < size < 100_000:
            return self.answer(403)
        try:
            places = {str(id): {"at": [float(x) for x in spot["at"]], "facing": [float(x) for x in spot["facing"]], "saved": str(spot["saved"])}
                      for id, spot in json.loads(self.rfile.read(size))["places"].items()}
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.answer(400)
        (RECORDING / "owner-places.json").write_text(json.dumps({"places": places}, indent=1))
        self.answer(200)

    def answer(self, status, content=b""):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def end_headers(self):
        # The files in assets have new names when they change. Everything else has to be asked for anew.
        self.send_header("Cache-Control", "max-age=31536000, immutable" if "/assets/" in self.path else "no-cache")
        super().end_headers()

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4180
    folder = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / "web/dist")
    ThreadingHTTPServer(("127.0.0.1", port), partial(Site, directory=folder)).serve_forever()
