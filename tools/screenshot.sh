#!/usr/bin/env bash
# 用无头 Chrome 给页面截图（用于快速冒烟检查）
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
out="${1:-/tmp/ciallo-shot.png}"
url="${2:-http://127.0.0.1:8788/}"
google-chrome --headless=new --disable-gpu --hide-scrollbars \
  --window-size=1440,2400 --virtual-time-budget=8000 \
  --screenshot="$out" "$url" 2>/dev/null
echo "$out"
