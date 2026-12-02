"""从 matches.jsonl 导出前端数据。

展示顺序（不是筛选条件 —— 只要「两边都有」就都已经在 matches.jsonl 里了）：
    成词 > 核心档 > 跨度短 > 句子短 > 名句热度

输出：
    web/data/pool.json      随机池（6 万）
    web/data/gallery.json   画廊（3000）
    web/data/hot.json       常见名句（600）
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

# 常见诗人：作品流传广，不至于抽出来没人认得
HOT_AUTHORS = frozenset(
    "李白 杜甫 苏轼 白居易 王维 李商隐 杜牧 辛弃疾 李清照 孟浩然 王之涣 柳永 "
    "元稹 刘禹锡 王安石 欧阳修 陆游 杨万里 李煜 晏殊 秦观 曹植 曹操 屈原 "
    "陶渊明 王昌龄 岑参 高适 韩愈 柳宗元 范仲淹 文天祥 岳飞 李贺 温庭筠 韦庄 "
    "张若虚 崔颢 王勃 骆宾王 陈子昂 贺知章 张九龄 杜荀鹤 罗隐 贾岛 孟郊 李益 "
    "王翰 纳兰性德 姜夔 周邦彦 晏几道 朱淑真 韦应物 刘长卿 王建 张籍 李颀 "
    "元好问 马致远 关汉卿 白朴 张继 张祜 许浑 赵嘏 郑谷 齐己 皎然 寒山 王绩 "
    "宋之问 沈佺期 刘希夷 张说 苏味道 李峤 王湾 常建 祖咏 綦毋潜 裴迪 储光羲 "
    "刘方平 韩翃 司空曙 卢纶 李端 钱起 郎士元 皇甫冉 戴叔伦 戎昱 顾况 耿湋 "
    "严维 朱庆馀 张乔 曹邺 于濆 邵谒 皮日休 陆龟蒙 司空图 韩偓 吴融 唐彦谦 "
    "郑燮 袁枚 龚自珍 黄景仁".split()
)

BAD_TITLE = (
    "句", "见《", "同上", "补遗", "残", "校", "卷",
    "其一", "其二", "其三", "其四", "其五", "其六", "其七", "其八",
    "十首", "九首", "八首", "七首", "六首", "五首", "四首", "三首", "二首",
)
BAD_LINE = ("：", "《", "》", "按", "注", "撰", "校", "卷")


def hanzi(s: str) -> int:
    return sum(1 for c in s if "\u4e00" <= c <= "\u9fff")


def is_hot(r: dict) -> bool:
    """常见名句：常见诗人 + 成词 + 音系分高 + 一句式的长度，排除注释、组诗、残句。"""
    if r["author"] not in HOT_AUTHORS:
        return False
    if r["genre"] not in ("诗", "词"):
        return False
    if not r["wordish"]:
        return False
    if r.get("ph", 0.0) < 0.75:
        return False
    n = hanzi(r["line"])
    if n < 5 or n > 22:
        return False
    if any(b in r["title"] for b in BAD_TITLE):
        return False
    if any(b in r["line"] for b in BAD_LINE):
        return False
    return True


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

    # 常见名句：给画廊一个「不冷门」的分区，抽到的都是眼熟的诗人和干净的句子
    hot_rows = [r for r in rows if is_hot(r)]
    hot_rows.sort(key=lambda r: (-(r["heat"] * 0.6 + r.get("ph", 0.0)), -r["score"]))
    hot: list[dict] = []
    hot_pair: collections.Counter[str] = collections.Counter()
    hot_author: collections.Counter[str] = collections.Counter()
    for r in hot_rows:
        if hot_pair[r["pair"]] >= 8 or hot_author[r["author"]] >= 80:
            continue
        hot_pair[r["pair"]] += 1
        hot_author[r["author"]] += 1
        hot.append(slim(r))
        if len(hot) >= 600:
            break
    (WEB / "hot.json").write_text(
        json.dumps(hot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    print(f"常见名句 {len(hot)} 条（候选 {len(hot_rows)}）", file=sys.stderr)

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

    for name in ("pool", "gallery", "hot", "meta"):
        p = WEB / f"{name}.json"
        print(f"  {name}.json  {p.stat().st_size / 1e6:.1f} MB", file=sys.stderr)

    print("\n=== 排行榜前 20 ===", file=sys.stderr)
    for r in rows[:20]:
        tag = "成词" if r["wordish"] else "    "
        print(f"  {r['score']:5.1f} {tag} {r['text']}   —— {r['author']}《{r['title']}》", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
