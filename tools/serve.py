"""Serve the built website on this computer, as GitHub Pages would.

Usage: python3 tools/serve.py [port] [folder]        http://localhost:4180 from web/dist

An address without a file of its own, such as that of a single plan, gets the website's 404.html, which is the
website too. Only this computer can reach it.
"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from places import ROOT


class Site(SimpleHTTPRequestHandler):
    def send_head(self):
        path = Path(self.translate_path(self.path))
        if not path.exists() and path.suffix in ("", ".html"):
            folder = next((folder for folder in path.parents if (folder / "404.html").exists()), None)
            if folder:
                self.path = "/" + str((folder / "404.html").relative_to(self.directory))
        return super().send_head()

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
