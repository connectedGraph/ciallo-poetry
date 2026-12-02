#!/usr/bin/env bash
# ciallo-poetry · 幂等安装脚本
#
# 做四件事：
#   1. 建 venv 并装依赖（pypinyin / opencc）
#   2. 下载 chinese-poetry 语料（MIT）
#   3. 生成语料 / 拼音表 / 匹配结果 / 前端数据
#   4. 提示启动方式
#
# 语料与大文件全部落在 /data/ciallo-corpus（可再生）。

set -euo pipefail

here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$here"

DATA="${CIALLO_DATA:-/data/ciallo-corpus}"
export ALL_PROXY="${ALL_PROXY:-socks5://127.0.0.1:7890}"
export http_proxy="${http_proxy:-http://127.0.0.1:7890}"
export https_proxy="${https_proxy:-http://127.0.0.1:7890}"

echo "==> 目录：$here"
echo "==> 数据：$DATA"

# ---------------------------------------------------------------- 1. venv
if [ ! -x .venv/bin/python ]; then
  echo "==> 建 venv"
  python3 -m venv .venv
fi
if ! ./.venv/bin/python -c "import pypinyin, opencc" 2>/dev/null; then
  echo "==> 装依赖"
  ./.venv/bin/pip install -q --upgrade pip
  ./.venv/bin/pip install -q pypinyin opencc-python-reimplemented
fi
echo "==> 依赖就绪：$(./.venv/bin/python -c 'import pypinyin,opencc;print("pypinyin",pypinyin.__version__)')"

# ---------------------------------------------------------------- 2. 语料
mkdir -p "$DATA/src"
if [ ! -d "$DATA/src/unpack/全唐诗" ]; then
  echo "==> 下载 chinese-poetry（约 95MB）"
  curl -sSL --retry 3 -m 900 -o "$DATA/src/cp.tar.gz" \
    https://codeload.github.com/chinese-poetry/chinese-poetry/tar.gz/refs/heads/master
  mkdir -p "$DATA/src/unpack"
  tar xzf "$DATA/src/cp.tar.gz" -C "$DATA/src/unpack" --strip-components=1
fi
echo "==> 语料就绪：$(find "$DATA/src/unpack" -name '*.json' | wc -l) 个 JSON"

# ---------------------------------------------------------------- 2b. 词表
mkdir -p data/lex
if [ ! -s data/lex/jieba_dict.txt ]; then
  echo "==> 下载 jieba 词表（34.9 万词，用作「成词」判据）"
  curl -sSL --retry 3 -m 180 -o data/lex/jieba_dict.txt \
    https://raw.githubusercontent.com/fxsjy/jieba/master/jieba/dict.txt
fi
echo "==> 词表就绪：$(wc -l < data/lex/jieba_dict.txt) 条"

# ---------------------------------------------------------------- 3. 流水线
echo "==> 验收测试（用户给的 8 句，必须逐字复现）"
./.venv/bin/python pipeline/test_samples.py | tail -2

echo "==> 统一语料"
./.venv/bin/python pipeline/build_corpus.py "$DATA/src/unpack" "$DATA/corpus.jsonl"

echo "==> 拼音表"
./.venv/bin/python pipeline/build_pinyin.py

echo "==> 全量匹配（约 2~3 分钟）"
./.venv/bin/python pipeline/build_matches.py

echo "==> 筛选与打分"
./.venv/bin/python pipeline/curate.py

echo
echo "完成。启动："
echo "    ./serve.sh          # 或 PORT=9000 ./serve.sh"
