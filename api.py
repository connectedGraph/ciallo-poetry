#!/usr/bin/env python3
"""ciallo-poetry 随机句 API（纯标准库，无依赖）。

    python3 api.py                                  # 0.0.0.0:8801
    HOST=127.0.0.1 PORT=9000 python3 api.py

接口：

    GET /api/random?count=1&genre=诗&dynasty=唐&author=苏轼&min=0.8
    GET /api/random?format=text                     # 纯文本，方便 curl
    GET /api/stats
    GET /api/health

数据来自 web/data/pool.json（60,000 条，音系分 >= 0.65），启动时一次性读进内存。
serve.py 也挂载了同一套路由，本地开发时 8788 端口直接可用。
"""

from __future__ import annotations

import json
import os
import random
import socketserver
import time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
POOL_PATH = Path(os.environ.get("POOL_PATH") or ROOT / "web" / "data" / "pool.json")
META_PATH = ROOT / "web" / "data" / "meta.json"
SITE = "https://connectedgraph.github.io/ciallo-poetry/"

MAX_COUNT = 20
FIELDS = ("id", "line", "text", "title", "author", "dynasty", "genre", "pair", "span")


class Pool:
    def __init__(self, path: Path = POOL_PATH):
        self.path = path
        self.items = json.loads(Path(path).read_text(encoding="utf-8"))
        self.size = len(self.items)

    @lru_cache(maxsize=256)
    def filtered(self, genre, dynasty, author, min_ph):
        out = []
        for it in self.items:
            if genre and it["genre"] != genre:
                continue
            if dynasty and it["dynasty"] != dynasty:
                continue
            if author and it["author"] != author:
                continue
            if min_ph is not None and it["ph"] < min_ph:
                continue
            out.append(it)
        return tuple(out)

    def sample(self, count, genre=None, dynasty=None, author=None, min_ph=None):
        group = self.filtered(genre, dynasty, author, min_ph)
        if not group:
            return []
        return random.sample(group, min(count, len(group)))


def item_of(row):
    it = {k: row[k] for k in FIELDS}
    it["score"] = row["ph"]
    it["url"] = SITE
    return it


def as_text(items):
    blocks = []
    for it in items:
        head = "—— " + " · ".join(x for x in (it["dynasty"], it["author"]) if x)
        blocks.append(f'{it["text"]}\n{head}《{it["title"]}》')
    return "\n\n".join(blocks)


def _int(qs, name, default, lo, hi):
    try:
        return max(lo, min(hi, int(qs.get(name, [default])[0])))
    except (TypeError, ValueError):
        return default


def _float(qs, name, default, lo, hi):
    try:
        return max(lo, min(hi, float(qs.get(name, [default])[0])))
    except (TypeError, ValueError):
        return default


def handle(path, query, pool: Pool):
    """返回 (status, payload, content_type, headers)。"""
    qs = parse_qs(query or "")
    cors = {"Access-Control-Allow-Origin": "*"}

    if path in ("/api/random", "/api/random/"):
        count = _int(qs, "count", 1, 1, MAX_COUNT)
        min_ph = _float(qs, "min", None, 0.0, 1.0) if qs.get("min") else None
        rows = pool.sample(
            count,
            genre=qs.get("genre", [None])[0],
            dynasty=qs.get("dynasty", [None])[0],
            author=qs.get("author", [None])[0],
            min_ph=min_ph,
        )
        if not rows:
            return 404, {"error": "no quote matches the filters", "pool": pool.size}, "application/json; charset=utf-8", cors
        items = [item_of(r) for r in rows]
        if qs.get("format", ["json"])[0] == "text":
            return 200, as_text(items), "text/plain; charset=utf-8", cors
        return 200, {"count": len(items), "pool": pool.size, "items": items}, "application/json; charset=utf-8", cors

    if path in ("/api/stats", "/api/stats/"):
        stats = json.loads(META_PATH.read_text(encoding="utf-8")).get("stats", {})
        return 200, {"pool": pool.size, **stats}, "application/json; charset=utf-8", {**cors, "Cache-Control": "public, max-age=300"}

    if path in ("/api/health", "/api/health/"):
        return 200, {"ok": True, "pool": pool.size, "uptime": round(time.time() - STARTED, 1)}, "application/json; charset=utf-8", {**cors, "Cache-Control": "no-store"}

    return 404, {
        "error": "not found",
        "endpoints": ["/api/random", "/api/stats", "/api/health"],
    }, "application/json; charset=utf-8", cors


class Limiter:
    def __init__(self, limit=120, window=60):
        self.limit = limit
        self.window = window
        self.hits: dict[str, list[float]] = {}

    def allow(self, ip):
        now = time.time()
        if len(self.hits) > 4096:
            self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < self.window}
        bucket = self.hits.setdefault(ip, [])
        bucket[:] = [t for t in bucket if now - t < self.window]
        if len(bucket) >= self.limit:
            return False
        bucket.append(now)
        return True


class Server(ThreadingHTTPServer):
    """跳过 socket.getfqdn()：这台机器反查 0.0.0.0 要等 15 秒 DNS 超时。"""

    daemon_threads = True
    allow_reuse_address = True

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name = self.server_address[0]
        self.server_port = self.server_address[1]


class Handler(BaseHTTPRequestHandler):
    pool: Pool = None  # type: ignore[assignment]
    limiter = Limiter()

    def log_message(self, fmt, *args):
        pass

    def _send(self, status, payload, ctype, headers):
        if isinstance(payload, (dict, list)):
            body = json.dumps(payload, ensure_ascii=False).encode()
        else:
            body = str(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            return self._send(404, {"error": "not found"}, "application/json; charset=utf-8", {"Access-Control-Allow-Origin": "*"})
        ip = self.client_address[0]
        if not self.limiter.allow(ip):
            return self._send(429, {"error": "too many requests", "limit": "120/min"}, "application/json; charset=utf-8", {"Access-Control-Allow-Origin": "*"})
        status, payload, ctype, headers = handle(url.path, url.query, self.pool)
        self._send(status, payload, ctype, headers)


def main():
    import sys

    global STARTED
    STARTED = time.time()
    host = os.environ.get("HOST") or "0.0.0.0"
    port = int(os.environ.get("PORT") or 8801)
    t0 = time.time()
    Handler.pool = Pool()
    print(f"pool {Handler.pool.size} 条，加载 {time.time() - t0:.2f}s", file=sys.stderr)
    srv = Server((host, port), Handler)
    print(f"ciallo-poetry API： http://{host}:{port}/api/random", file=sys.stderr)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


STARTED = time.time()

if __name__ == "__main__":
    raise SystemExit(main())
