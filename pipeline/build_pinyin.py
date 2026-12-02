"""建立全字拼音表：data/pinyin.json

chinese-poetry 里唐、宋诗是繁体，宋词混杂，需要先把繁体转简体再查读音。
pypinyin 本身能读繁体，但用词性/上下文更少，所以统一走「简体优先」。

输出结构：
    {"阿": [{"p":"a","i":"","f":"a"}, ...], ...}
    同一个字的多个读音全部保留（多音字），匹配时取最有利的一个。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pypinyin import Style, pinyin

CORPUS = Path("/data/ciallo-corpus/corpus.jsonl")
OUT = Path("/data/ciallo-corpus/pinyin.json")
EXTRA = Path(__file__).resolve().parent.parent / "data" / "extra_chars.txt"


def collect_chars() -> set[str]:
    chars: set[str] = set()
    with CORPUS.open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            chars.update(rec["full"])
    if EXTRA.exists():
        chars.update(EXTRA.read_text(encoding="utf-8"))
    # 只保留汉字
    return {c for c in chars if "㐀" <= c <= "鿿" or "豈" <= c <= "﫿"}


def build(chars: set[str]) -> dict:
    table: dict[str, list[dict]] = {}
    batch = sorted(chars)
    B = 4000
    for i in range(0, len(batch), B):
        chunk = batch[i : i + B]
        ps = pinyin(chunk, style=Style.NORMAL, heteronym=True, errors=lambda x: ["" for _ in x])
        ini = pinyin(chunk, style=Style.INITIALS, strict=False, heteronym=True, errors=lambda x: ["" for _ in x])
        fin = pinyin(chunk, style=Style.FINALS, strict=False, heteronym=True, errors=lambda x: ["" for _ in x])
        for ch, p, ii, ff in zip(chunk, ps, ini, fin):
            sylls = []
            for a, b, c in zip(p, ii, ff):
                if not a:
                    continue
                sylls.append({"p": a, "i": b or "", "f": c})
            # 去重 + 限制最多 4 个读音（超出的是噪聲）
            uniq, seen = [], set()
            for s in sylls:
                k = (s["p"], s["i"], s["f"])
                if k in seen:
                    continue
                seen.add(k)
                uniq.append(s)
            if uniq:
                table[ch] = uniq[:4]
        print(f"  {i + len(chunk)}/{len(batch)}", file=sys.stderr)
    return table


def main() -> int:
    chars = collect_chars()
    print(f"收集到 {len(chars)} 个汉字", file=sys.stderr)
    table = build(chars)
    OUT.write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"写入 {len(table)} 字 → {OUT}  ({OUT.stat().st_size / 1e6:.1f} MB)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
