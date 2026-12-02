#!/usr/bin/env bash
# 起本地服务（静态页 + /api/analyze），并打开浏览器。
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
port="${PORT:-8788}"

fuser -k "$port/tcp" 2>/dev/null || true
sleep 0.4
setsid env PORT="$port" "$here/.venv/bin/python" "$here/serve.py" \
  >/tmp/ciallo-poetry-http.log 2>&1 </dev/null &
sleep 1.2

url="http://127.0.0.1:$port/"
echo "ciallo-poetry 已启动：$url"
echo "日志：/tmp/ciallo-poetry-http.log"
xdg-open "$url" >/dev/null 2>&1 || echo "请手动打开 $url"
