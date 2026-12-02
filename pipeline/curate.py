"""从 matches.jsonl 导出前端数据。

展示顺序（不是筛选条件 —— 只要「两边都有」就都已经在 matches.jsonl 里了）：
    成词 > 核心档 > 跨度短 > 句子短 > 名句热度

输出：
    web/data/pool.json      随机池（6 万）
    web/data/gallery.json   画廊（3000）
    web/data/meta.json      统计 + 八句测试样例
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import phon  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "matches.jsonl"
WEB = ROOT / "web" / "data"

SAMPLES = [
    ("我欲乘风归去，又恐琼楼玉宇", "我欲乘风归去，又恐Ciallo玉宇"),
    ("一点寒芒先到，随后枪出如龙", "一点寒芒先到，随后枪Cia如llo"),
    ("欲穷千里目，更上一层楼", "欲穷Ciallo目，更上一层楼"),
    ("问君能有几多愁，恰似一江春水向东流", "问君能有几多愁，Cia似一江春水向东llo"),
    ("昔人已乘黄鹤去，此地空余黄鹤楼", "昔人已Cia黄鹤去，此地空余黄鹤llo"),
    ("青青子衿，悠悠我心。但为君故，沉吟至今", "青青子衿，悠悠我心。但为君故，Ciallo至今"),
    ("黄沙百战穿金甲，不破楼兰终不还", "黄沙百战Cia金甲，不破llo兰终不还"),
    ("一身转战三千里，一剑曾当百万师", "一身转战三Ciallo，一剑曾当百万师"),
    ("杨柳青青江水平，闻郎江上唱歌声", "杨柳Cia cia江水平，闻llo江上唱歌声"),
]


def main() -> int:
    WEB.mkdir(parents=True, exist_ok=True)

    total = cut = 0
    authors: set[str] = set()
    by_genre = collections.Counter()
    by_dynasty = collections.Counter()
    wordish_n = 0
    rows: list[dict] = []

    with SRC.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            # 音系分低于阈值的不进 pool / 画廊（matches.jsonl 里仍保留，便于随时调阈值）
            if r.get("ph", 1.0) < phon.THRESHOLD:
                cut += 1
                continue
            total += 1
            authors.add(r["author"])
            by_genre[r["genre"]] += 1
            by_dynasty[r["dynasty"]] += 1
            if r["wordish"]:
                wordish_n += 1
            rows.append(r)

    # matches.jsonl 里已经排好序（成词词频 + 核心档 + 跨度），这里只做稳定重排
    rows.sort(key=lambda r: (-r["score"], r["span"]))
    print(f"音系分 ≥ {phon.THRESHOLD} 的 {total} 篇（砍掉 {cut} 篇），成词 {wordish_n} 篇", file=sys.stderr)

    def slim(r: dict) -> dict:
        return {
            "id": r["id"],
            "line": r["line"],
            "text": r["text"],
            "title": r["title"],
            "author": r["author"],
            "dynasty": r["dynasty"],
            "genre": r["genre"],
            "pair": r["pair"],
            "span": r["span"],
            "wordish": r["wordish"],
            "core": r.get("core", True),
            "heat": r["heat"],
            "ph": r.get("ph", 0.0),
            "score": r["score"],
        }

    pool = [slim(r) for r in rows[:60000]]
    (WEB / "pool.json").write_text(
        json.dumps(pool, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    # 画廊要多样：同一个配词（如「城楼」）最多留 4 条，否则首屏全是陆游
    gallery: list[dict] = []
    pair_cap: collections.Counter[str] = collections.Counter()
    for r in rows:
        if pair_cap[r["pair"]] >= 4:
            continue
        pair_cap[r["pair"]] += 1
        gallery.append({**slim(r), "alts": r.get("alts", [])})
        if len(gallery) >= 3000:
            break
    (WEB / "gallery.json").write_text(
        json.dumps(gallery, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    meta = {
        "stats": {
            "docs": 365648,
            "threshold": phon.THRESHOLD,
            "hits": total,
            "wordish": wordish_n,
            "authors": len(authors),
            "byGenre": dict(by_genre),
            "byDynasty": dict(by_dynasty),
        },
        "samples": [{"original": a, "rendered": b} for a, b in SAMPLES],
    }
    (WEB / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    for name in ("pool", "gallery", "meta"):
        p = WEB / f"{name}.json"
        print(f"  {name}.json  {p.stat().st_size / 1e6:.1f} MB", file=sys.stderr)

    print("\n=== 排行榜前 20 ===", file=sys.stderr)
    for r in rows[:20]:
        tag = "成词" if r["wordish"] else "    "
        print(f"  {r['score']:5.1f} {tag} {r['text']}   —— {r['author']}《{r['title']}》", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
