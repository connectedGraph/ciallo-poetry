"""把 chinese-poetry 的各类 JSON 统一成「诗/词/曲」记录。

输出：data/corpus.jsonl，每行
    {"id": ..., "title": ..., "author": ..., "dynasty": ..., "genre": ...,
     "lines": [...], "full": "..."}

去重策略：按「去掉标点后的全文」做哈希；同一首诗的繁简两版会被合并，
保留信息更全的一条（有作者的优先）。
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import opencc

_T2S = opencc.OpenCC("t2s")

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "/data/ciallo-corpus/src/unpack")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/data/ciallo-corpus/corpus.jsonl")

HANZI = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
PUNCT_STRIP = re.compile(r"[^㐀-䶿一-鿿豈-﫿]+")


def norm_key(text: str) -> str:
    return PUNCT_STRIP.sub("", text)


def clean_lines(paras) -> list[str]:
    out: list[str] = []
    for p in paras or []:
        if not isinstance(p, str):
            continue
        p = _T2S.convert(p.replace("\r", "")).strip()
        # 丢掉数据集里的残缺标记
        p = re.sub(r"[{}□◇◆■□]", "", p)
        # 去掉括号里的注释/异文标记
        p = re.sub(r"[（(][^）)]{0,20}[）)]", "", p).strip()
        if not p or not HANZI.search(p):
            continue
        # 只保留中文与常见标点
        p = re.sub(r"^[^㐀-鿿]+", "", p)
        if len(HANZI.findall(p)) < 2:
            continue
        out.append(p)
    return out


records: list[dict] = []


def add(title, author, dynasty, genre, paras, source):
    lines = clean_lines(paras)
    if len(lines) < 1:
        return
    full = "".join(lines)
    key = norm_key(full)
    if len(key) < 4:
        return
    records.append(
        {
            "title": _T2S.convert((title or "").strip()),
            "author": _T2S.convert((author or "").strip()),
            "dynasty": dynasty,
            "genre": genre,
            "lines": lines,
            "full": full,
            "key": key,
            "source": source,
            "nhan": len(key),
        }
    )


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"  !! skip {path.name}: {e}", file=sys.stderr)
        return None


def walk_json(root: Path):
    for p in sorted(root.rglob("*.json")):
        yield p


def main() -> int:
    # ---------------- 全唐诗 / 全宋诗（繁体）
    for p in sorted((SRC / "全唐诗").glob("poet.*.json")):
        if p.parent.name == "error":
            continue
        d = load(p)
        if not isinstance(d, list):
            continue
        dynasty = "唐" if ".tang." in p.name else "宋"
        for it in d:
            add(it.get("title"), it.get("author"), dynasty, "诗", it.get("paragraphs"), "全唐诗")

    # ---------------- 御定全唐詩（繁体，带异文）
    for p in sorted((SRC / "御定全唐詩" / "json").glob("*.json")):
        d = load(p)
        if not isinstance(d, list):
            continue
        for it in d:
            add(it.get("title"), it.get("author"), "唐", "诗", it.get("paragraphs"), "御定全唐詩")

    # ---------------- 宋词
    for p in sorted((SRC / "宋词").glob("ci.song.*.json")):
        d = load(p)
        if not isinstance(d, list):
            continue
        for it in d:
            title = it.get("rhythmic") or ""
            add(title, it.get("author"), "宋", "词", it.get("paragraphs"), "宋词")
    p = SRC / "宋词" / "宋词三百首.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("rhythmic"), it.get("author"), "宋", "词", it.get("paragraphs"), "宋词三百首")

    # ---------------- 元曲
    p = SRC / "元曲" / "yuanqu.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("title"), it.get("author"), "元", "曲", it.get("paragraphs"), "元曲")

    # ---------------- 诗经
    p = SRC / "诗经" / "shijing.json"
    if p.exists():
        for it in load(p) or []:
            add(
                it.get("title"),
                "佚名",
                "先秦",
                "诗经",
                it.get("content"),
                "诗经",
            )

    # ---------------- 楚辞
    p = SRC / "楚辞" / "chuci.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("title"), it.get("author"), "先秦", "楚辞", it.get("content"), "楚辞")

    # ---------------- 曹操
    p = SRC / "曹操诗集" / "caocao.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("title"), "曹操", "汉", "诗", it.get("paragraphs"), "曹操诗集")

    # ---------------- 纳兰性德
    p = SRC / "纳兰性德" / "纳兰性德诗集.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("title"), "纳兰性德", "清", "词", it.get("para") or it.get("paragraphs"), "纳兰性德")

    # ---------------- 花间集
    for p in sorted((SRC / "五代诗词" / "huajianji").glob("huajianji-*.json")):
        d = load(p)
        if not isinstance(d, list):
            continue
        for it in d:
            add(it.get("title") or it.get("rhythmic"), it.get("author"), "五代", "词", it.get("paragraphs"), "花间集")

    # ---------------- 南唐二主
    p = SRC / "五代诗词" / "nantang" / "poetrys.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("title") or it.get("rhythmic"), it.get("author"), "五代", "词", it.get("paragraphs"), "南唐二主词")

    # ---------------- 唐诗三百首 / 千家诗（蒙学，繁体）
    for fname, label in [("tangshisanbaishou.json", "唐诗三百首"), ("qianjiashi.json", "千家诗")]:
        p = SRC / "蒙学" / fname
        if not p.exists():
            continue
        d = load(p)
        if not isinstance(d, dict):
            continue
        for grp in d.get("content", []):
            for it in grp.get("content", []) or []:
                author = re.sub(r"[（(].*?[）)]", "", it.get("author") or "")
                add(it.get("chapter"), author.strip(), "唐", "诗", it.get("paragraphs"), label)

    # ---------------- 水墨唐诗（简体，带赏析）
    p = SRC / "水墨唐诗" / "shuimotangshi.json"
    if p.exists():
        for it in load(p) or []:
            add(it.get("title"), it.get("author"), "唐", "诗", it.get("paragraphs"), "水墨唐诗")

    print(f"原始记录 {len(records)} 条", file=sys.stderr)

    # ---------------- 去重：同 key 保留信息更全的
    best: dict[str, dict] = {}
    for r in records:
        k = r["key"]
        cur = best.get(k)
        if cur is None:
            best[k] = r
            continue
        # 评分：有作者 > 有标题 > 行数多
        def q(x):
            return (bool(x["author"]), bool(x["title"]), len(x["lines"]))

        if q(r) > q(cur):
            best[k] = r

    # ---------------- 按源打 id 并写出
    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    n = 0
    with OUT.open("w", encoding="utf-8") as f:
        for r in best.values():
            h = hashlib.sha1(r["key"].encode()).hexdigest()[:12]
            if h in seen:
                continue
            seen.add(h)
            rec = {
                "id": h,
                "title": r["title"],
                "author": r["author"],
                "dynasty": r["dynasty"],
                "genre": r["genre"],
                "lines": r["lines"],
                "full": r["full"],
                "source": r["source"],
                "nhan": r["nhan"],
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    print(f"去重后 {n} 条 → {OUT}", file=sys.stderr)

    # ---------------- 统计
    import collections

    by_genre = collections.Counter(r["genre"] for r in best.values())
    by_dyn = collections.Counter(r["dynasty"] for r in best.values())
    print("按体裁:", dict(by_genre), file=sys.stderr)
    print("按朝代:", dict(by_dyn), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
