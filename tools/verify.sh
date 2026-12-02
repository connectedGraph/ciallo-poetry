#!/usr/bin/env bash
# 全链路验证：验收测试 → 数据完整性 → 接口 → 截图
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$here"

echo "=== 1. 八句验收 ==="
./.venv/bin/python pipeline/test_samples.py | tail -3

echo
echo "=== 2. 前端数据 ==="
for f in web/data/pool.json web/data/gallery.json web/data/hot.json web/data/meta.json; do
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
echo "  -- 随机 API --"
curl -sS "http://127.0.0.1:$port/api/random?count=1" | head -c 220
echo
curl -sS -o /dev/null -w "  stats %{http_code}\n" "http://127.0.0.1:$port/api/stats"
curl -sS -o /dev/null -w "  health %{http_code}\n" "http://127.0.0.1:$port/api/health"
curl -sS "http://127.0.0.1:$port/api/random?genre=%E8%AF%8D&format=text" | head -2

echo
echo "=== 4. 截图 ==="
tools/screenshot.sh /tmp/ciallo-verify.png "http://127.0.0.1:$port/"
