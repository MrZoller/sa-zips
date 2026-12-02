"""Serve a built site on this machine the way Cloudflare Pages serves it, to look at it before it is uploaded.

    python scripts/serve_site.py <built site> [port]

A file is served as it is. /name serves name.html, and a folder is sent on to its address with a slash, then serves its
index.html. An address the site has no file for gets the nearest 404.html up the tree, with status 404; with no
404.html at the top, every such address gets the first page with status 200, which is what the hosted site did
until it had a not-found page (the spec, "The not-found page"). Standard library only. It answers this machine only.
"""
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE = Path(sys.argv[1]).resolve()
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".png": "image/png",
         ".ico": "image/x-icon", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8", ".json": "application/json"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *arguments):
        pass

    def send(self, status, path):
        data = path.read_bytes()
        self.send_response(status)
        self.send_header("Content-Type", TYPES.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):     # the browser left before the page was sent
            pass

    def do_GET(self):
        address = self.path.split("?")[0].split("#")[0]
        path = (SITE / address.lstrip("/")).resolve()
        if SITE not in path.parents and path != SITE:
            self.send_error(400)
        elif path.is_file():
            self.send(200, path)
        elif path.is_dir() and (path / "index.html").is_file():
            if address.endswith("/"):
                self.send(200, path / "index.html")
            else:
                self.send_response(308)
                self.send_header("Location", address + "/")
                self.end_headers()
        elif path.with_name(path.name + ".html").is_file():
            self.send(200, path.with_name(path.name + ".html"))
        else:
            folder = path.parent
            while True:
                if (folder / "404.html").is_file() and (folder == SITE or SITE in folder.parents):
                    return self.send(404, folder / "404.html")
                if folder == SITE or SITE not in folder.parents:
                    break
                folder = folder.parent
            self.send(200, SITE / "index.html")      # no 404.html anywhere: the first page, as if the address were right


if __name__ == "__main__":
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    print(f"{SITE} at http://127.0.0.1:{port}/")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
