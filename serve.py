#!/usr/bin/env python3
"""本地服务：静态页面 + /api/random、/api/stats + /api/analyze（逐字标注）。

    ./serve.sh                 # 默认 8788
    PORT=9000 ./serve.sh
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"

sys.path.insert(0, str(ROOT / "pipeline"))

import api  # noqa: E402
import match  # noqa: E402

TABLE = None
POOL = None


def pool():
    global POOL
    if POOL is None:
        POOL = api.Pool()
    return POOL


def table():
    global TABLE
    if TABLE is None:
        TABLE = match.load_table()
    return TABLE


MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        url = urlparse(self.path)
        if url.path.startswith("/api/"):
            status, payload, ctype, headers = api.handle(url.path, url.query, pool())
            return self.raw_json(status, payload, ctype, headers)
        path = url.path
        if path in ("/", ""):
            path = "/index.html"
        f = (WEB / path.lstrip("/")).resolve()
        if not str(f).startswith(str(WEB.resolve())) or not f.is_file():
            return self.send_json({"error": "not found"}, 404)
        body = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(f.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def raw_json(self, status, payload, ctype, headers):
        body = json.dumps(payload, ensure_ascii=False).encode() if isinstance(payload, (dict, list)) else str(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.split("?")[0] != "/api/analyze":
            return self.send_json({"error": "not found"}, 404)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(min(n, 200_000)) or b"{}")
        except Exception:
            return self.send_json({"error": "bad json"}, 400)

        text = (payload.get("text") or "")[:4000]
        mode = payload.get("mode") or "match"
        t = table()
        items = []

        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if mode == "full":
                items.append(
                    {
                        "text": line,
                        "rendered": match.render_all(line, t),
                        "options": [],
                        "cells": match.cells_of(line, t),
                    }
                )
                continue

            m = match.match_line(line, t)
            if not m:
                items.append({"text": line, "rendered": line, "options": [], "cells": match.cells_of(line, t)})
                continue
            items.append(
                {
                    "text": line,
                    "rendered": m["text"],
                    "options": [
                        {"kind": m.get("kind", "pair"), "text": m["text"]},
                        *[{"kind": "alt", "text": a} for a in m.get("alts", [])],
                    ],
                    "cells": m["cells"],
                }
            )

        self.send_json({"items": items})

    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> int:
    import os

    port = int(os.environ.get("PORT") or 8788)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"ciallo-poetry 已启动： http://127.0.0.1:{port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
