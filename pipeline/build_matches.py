"""全量扫描：37 万篇语料 → 每篇挑出最好的 ciallo 行。

标准只有一条（用户原话）：一行里**左边有 c/ch/q，右边有 l**，就算命中。

排序用「成词 > 核心档 > 跨度短 > 名句热度」——注意这是**展示排序**，
不是筛选条件；只要两边都有，就一定进结果。

输出 data/matches.jsonl，每行一首：
    {"id","title","author","dynasty","genre","source",
     "line","text","pair","span","core","wordish","heat","score","lines"}
"""

from __future__ import annotations

import collections
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import match  # noqa: E402
import phon  # noqa: E402

CORPUS = Path("/data/ciallo-corpus/corpus.jsonl")
RANK_DIR = Path("/data/ciallo-corpus/src/unpack/rank")
LEX = ROOT / "data" / "lex" / "jieba_dict.txt"
OUT = ROOT / "data" / "matches.jsonl"

# 名家：作品流传广、大家眼熟。这些人的句子优先展示（只是排序，不是筛选）。
FAMOUS = frozenset(
    "李白 杜甫 苏轼 白居易 王维 李商隐 杜牧 辛弃疾 李清照 孟浩然 王之涣 柳永 "
    "元稹 刘禹锡 王安石 欧阳修 陆游 杨万里 李煜 晏殊 秦观 曹植 曹操 屈原 "
    "陶渊明 王昌龄 岑参 高适 韩愈 柳宗元 范仲淹 文天祥 岳飞 李贺 温庭筠 "
    "韦庄 张若虚 崔颢 王勃 骆宾王 陈子昂 贺知章 张九龄 杜荀鹤 罗隐 贾岛 "
    "孟郊 李益 王翰 纳兰性德 姜夔 周邦彦 晏几道 张先 张炎 史达祖 朱淑真".split()
)

HANZI = re.compile(r"[㐀-䶿一-鿿豈-﫿]")


def load_rank() -> dict[tuple[str, str], float]:
    """各篇搜索量（log 归一化到 0..1）。只按「篇名+作者」精确匹配，避免撞名污染。"""
    raw: dict[tuple[str, str], int] = {}
    for p in list((RANK_DIR / "poet").glob("*.json")) + list((RANK_DIR / "ci").glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for it in data:
            title = (it.get("title") or "").strip()
            author = (it.get("author") or "").strip()
            if not title:
                continue
            total = sum(int(it.get(k) or 0) for k in ("baidu", "so360", "bing", "bing_en", "google"))
            key = (title, author)
            if total > raw.get(key, 0):
                raw[key] = total
    if not raw:
        return {}
    logs = {k: math.log1p(v) for k, v in raw.items()}
    hi = max(logs.values())
    return {k: v / hi for k, v in logs.items()}


def load_words() -> dict[str, int]:
    """词 → 词频。词频用来区分「千里」这种常用词和「晴岚」这种冷僻词。"""
    if not LEX.exists():
        return {}
    out: dict[str, int] = {}
    for line in LEX.open(encoding="utf-8"):
        p = line.split()
        if len(p) >= 2 and p[1].isdigit():
            out[p[0]] = int(p[1])
        elif p:
            out[p[0]] = 1
    return out


def main() -> int:
    table = match.load_table()
    rank = load_rank()
    words = load_words()
    print(f"拼音表 {len(table)} 字 / 热度 {len(rank)} 条 / 词表 {len(words)} 条", file=sys.stderr)

    n_docs = n_hits = 0
    by_genre = collections.Counter()
    by_dynasty = collections.Counter()
    span_hist = collections.Counter()
    ph_hist = collections.Counter()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    out = OUT.open("w", encoding="utf-8")

    with CORPUS.open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            n_docs += 1
            heat = rank.get((rec["title"], rec["author"]), 0.0)

            best = None
            for ln, text in enumerate(rec["lines"]):
                m = match.match_line(text, table)
                if not m:
                    continue
                pair = m["cia_ch"] + m["llo_ch"]
                ph = m["ph"]
                freq = words.get(pair, 0)
                wordish = freq > 0
                # 展示排序分（这是排序，不是筛选 —— 过硬门的都已经在结果里了）
                #   1) 音系分最高（声母已经过硬门，这里比的是韵母和声调）
                #   2) 成词，且词越常用越好（千里 742 / 沉吟 1344 / 晴岚 3）
                #   3) 跨度短
                #   4) 句子长度合适
                score = 40.0 * ph
                if wordish:
                    score += 22.0 + min(8.0, math.log10(freq + 1) * 3.2)
                score += 6.0
                score += max(0.0, 8.0 - 1.3 * m["span"])
                n_han = len(HANZI.findall(text))
                if 5 <= n_han <= 14:
                    score += 4.0
                elif n_han <= 20:
                    score += 1.0
                # 热度只做轻微加权（这份 rank 数据噪声大，不能主导排序）
                score += min(heat, 1.0) * 1.5
                # 名家加权：让李白、杜甫、苏轼、李清照这些人先出场
                if rec["author"] in FAMOUS:
                    score += 5.0
                if best is None or (ph, score) > best[0]:
                    best = ((ph, score), ln, m, pair, wordish, heat)

            if not best:
                continue
            (ph, score), ln, m, pair, wordish, heat = best
            n_hits += 1
            by_genre[rec["genre"]] += 1
            by_dynasty[rec["dynasty"]] += 1
            span_hist[min(m["span"], 8)] += 1
            ph_hist[min(round(ph, 2), 0.99)] += 1

            out.write(
                json.dumps(
                    {
                        "id": rec["id"],
                        "title": rec["title"],
                        "author": rec["author"],
                        "dynasty": rec["dynasty"],
                        "genre": rec["genre"],
                        "source": rec["source"],
                        "line_no": ln,
                        "line": m["line"],
                        "text": m["text"],
                        "pair": pair,
                        "span": m["span"],
                        "core": m["core"],
                        "kind": m.get("kind", "pair"),
                        "wordish": wordish,
                        "heat": round(heat, 4),
                        "ph": round(ph, 3),
                        "score": round(score, 3),
                        "alts": m["alts"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            if n_docs % 100000 == 0:
                print(f"  {n_docs} 篇 / 命中 {n_hits}", file=sys.stderr)

    out.close()
    print(f"共 {n_docs} 篇，筛出 {n_hits} 篇（{n_hits / n_docs:.1%}）", file=sys.stderr)
    print("按体裁:", dict(by_genre), file=sys.stderr)
    print("按朝代:", dict(by_dynasty), file=sys.stderr)
    print("跨度分布:", dict(sorted(span_hist.items())), file=sys.stderr)
    bands = [(0.85, 1.01), (0.72, 0.85), (0.65, 0.72), (0.55, 0.65), (0.0, 0.55)]
    for lo, hi in bands:
        n = sum(v for k, v in ph_hist.items() if lo <= k < hi)
        print(f"  音系分 {lo:.2f}~{hi:.2f}: {n}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
