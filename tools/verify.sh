#!/usr/bin/env bash
# 全链路验证：验收测试 → 数据完整性 → 接口 → 截图
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$here"

echo "=== 1. 九句验收 ==="
./.venv/bin/python pipeline/test_samples.py | tail -3

echo
echo "=== 2. 前端数据 ==="
for f in web/data/pool.json web/data/gallery.json web/data/meta.json; do
  [ -s "$f" ] && echo "  OK  $f  $(du -h "$f" | cut -f1)" || echo "  MISSING $f"
done

echo
echo "=== 3. 服务与接口 ==="
port="${PORT:-8788}"
fuser -k "$port/tcp" 2>/dev/null || true
sleep 0.4
setsid env PORT="$port" ./.venv/bin/python serve.py >/tmp/ciallo-verify.log 2>&1 </dev/null &
sleep 1.6
curl -sS -o /dev/null -w "  index %{http_code}\n" "http://127.0.0.1:$port/"
curl -sS -X POST -H 'Content-Type: application/json' \
  -d '{"text":"我欲乘风归去，又恐琼楼玉宇","mode":"match"}' \
  "http://127.0.0.1:$port/api/analyze" | head -c 200
echo

echo
echo "=== 4. 截图 ==="
tools/screenshot.sh /tmp/ciallo-verify.png "http://127.0.0.1:$port/"
