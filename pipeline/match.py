"""ciallo 匹配 —— 标准只有一个：**一行里，左边有 c/ch/q，右边有 l**。

用户原话：
    「ciallo 可以是琼楼一个词，也可以是 cia 似一江春水向东 llo 这种分开的，
      只要保证两边都有就行了。」

所以本模块不做「唯一最优解」的臆断，而是产出一行里**所有**合法的
(Cia, llo) 配对，前端/流水线自己挑：

    * 跨度 0（相邻）→ 写成 Ciallo
    * 跨度 >0     → 写成 Cia…llo，中间原样保留

音系层级：
    核心档：Cia = c/ch/q，llo = l          ← 用户给的样例全部落在这一档
    扩展档：Cia = j/zh/z/x/sh/s，llo = y/w/零声母（`嗯` 之类）

多音字只用**第一个读音**（最常用），避免「昔 xī / cuò」这种生僻读法污染。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PINYIN = Path("/data/ciallo-corpus/pinyin.json")

import phon  # noqa: E402  音系打分（硬门 + 韵母 + 声调）

# 硬门：只认 c/ch/q + l。z/zh/j/s/sh/x/y/w/零声母一律不要
# （用户 2026-12-01 否掉了「三月 san/yue」「沉吟 chen/yin」之后定的）
CIA = frozenset({"q", "ch", "c"})
LLO = frozenset({"l"})

KAOMOJI = ("～(∠・ω< )⌒★", "～(∠・ω< )⌒☆")

HANZI_RANGE = (("㐀", "䶿"), ("一", "鿿"), ("豈", "﫿"))


def is_hanzi(ch: str) -> bool:
    return any(a <= ch <= b for a, b in HANZI_RANGE)


def load_table(path: Path = PINYIN, *, all_readings: bool = False) -> dict[str, tuple[str, ...]]:
    """字 → 声母元组。

    all_readings=False（默认）只用第一个读音，这是「常用读音」，
    能避开 昔(xī/cuò)、愁(chóu/qiáo) 这类生僻读法造成的误判。
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    if all_readings:
        return {ch: tuple(s["i"] for s in v) for ch, v in raw.items()}
    return {ch: (v[0]["i"],) for ch, v in raw.items()}


def classify(ch: str, initials: tuple[str, ...]) -> tuple[int, int]:
    """(cia 级别, llo 级别)：1=过硬门, 0=不是。扩展档已全部关闭。"""
    c = 1 if any(i in CIA for i in initials) else 0
    l = 1 if any(i in LLO for i in initials) else 0
    return c, l


def cells_of(line: str, table: dict[str, tuple[str, ...]]) -> list[dict]:
    """逐字标注：每个有音系的汉字给出 cia/llo 级别。"""
    out = []
    for pos, ch in enumerate(line):
        if not is_hanzi(ch):
            continue
        initials = table.get(ch)
        if not initials:
            continue
        c, l = classify(ch, initials)
        if c or l:
            out.append(
                {
                    "pos": pos,
                    "ch": ch,
                    "cia": c,
                    "llo": l,
                    "initial": initials[0],
                    "pinyin": initials[0],
                }
            )
    return out


def find_all(line: str, table: dict[str, tuple[str, ...]]) -> list[dict]:
    """一行里所有 (Cia 在前, llo 在后) 的配对，按跨度升序。

    每个元素：
        {"cia_pos","llo_pos","span","cia_ch","llo_ch","core"}
    core = 两边都是核心档（c/ch/q ... l）
    """
    cells = cells_of(line, table)
    out: list[dict] = []
    for i, a in enumerate(cells):
        if not a["cia"]:
            continue
        for b in cells[i + 1 :]:
            if not b["llo"]:
                continue
            span = b["pos"] - a["pos"] - 1
            out.append(
                {
                    "cia_pos": a["pos"],
                    "llo_pos": b["pos"],
                    "span": span,
                    "cia_ch": a["ch"],
                    "llo_ch": b["ch"],
                    "core": True,
                    "ph": phon.pair_score(a["ch"], b["ch"], span),
                }
            )
    # 音系分优先，其次跨度短
    out.sort(key=lambda h: (-h["ph"], h["span"]))
    return out


def render(line: str, hit: dict, *, seed: int = 0, kaomoji: bool = True) -> str:
    """把一对配对渲染成 ciallo 文本。

    跨度 0（相邻）→ Ciallo（两字合成一个词）
    跨度 >0       → Cia…llo（中间保留原字）
    """
    a, b = hit["cia_pos"], hit["llo_pos"]
    if hit["span"] == 0:
        out = line[:a] + "Ciallo" + line[b + 1 :]
    else:
        out = line[:a] + "Cia" + line[a + 1 : b] + "llo" + line[b + 1 :]
    if kaomoji:
        idx = out.index("llo") + 3
        out = out[:idx] + KAOMOJI[seed % len(KAOMOJI)] + out[idx:]
    return out


def render_all(line: str, table: dict[str, tuple[str, ...]]) -> str:
    """「全部替换」模式：这一行所有核心档 c/ch/q → Cia，所有 l → llo。"""
    parts = []
    for ch in line:
        initials = table.get(ch) if is_hanzi(ch) else None
        if not initials:
            parts.append(ch)
            continue
        c, l = classify(ch, initials)
        parts.append("Cia" if c == 1 else ("llo" if l == 1 else ch))
    text = "".join(parts)
    for token in ("llo", "Cia"):
        if token in text:
            idx = text.rindex(token) + 3
            return text[:idx] + KAOMOJI[0] + text[idx:]
    return text


def find_double(line: str, table: dict[str, tuple[str, ...]]) -> list[dict]:
    """式样三：相邻的叠字双 Cia（「青青」→ 「Cia cia」），后面再跟一个 llo。

    用户样例：「杨柳青青江水平，闻郎江上唱歌声」→「杨柳Cia cia江水平，闻llo江上唱歌声」
    这里用 (叠字起始位置, 其后的 llo 位置) 表示。
    """
    cells = cells_of(line, table)
    out: list[dict] = []
    for i in range(len(cells) - 1):
        a, b = cells[i], cells[i + 1]
        if not (a["cia"] == 1 and b["cia"] == 1):
            continue
        if b["pos"] != a["pos"] + 1 or a["ch"] != b["ch"]:
            continue
        for c in cells[i + 2 :]:
            if c["llo"] == 1 and c["pos"] - b["pos"] > 2:
                span = c["pos"] - b["pos"] - 1
                out.append(
                    {
                        "kind": "double",
                        "cia_pos": a["pos"],
                        "cia2_pos": b["pos"],
                        "llo_pos": c["pos"],
                        "span": span,
                        "cia_ch": a["ch"] + b["ch"],
                        "llo_ch": c["ch"],
                        "core": True,
                        "ph": phon.pair_score(a["ch"], c["ch"], span),
                    }
                )
                break
    return out


def render_double(line: str, hit: dict, *, seed: int = 0) -> str:
    a, b, c = hit["cia_pos"], hit["cia2_pos"], hit["llo_pos"]
    out = line[:a] + "Cia cia" + line[b + 1 : c] + "llo" + line[c + 1 :]
    idx = out.index("llo") + 3
    return out[:idx] + KAOMOJI[seed % len(KAOMOJI)] + out[idx:]


def match_line(line: str, table: dict[str, tuple[str, ...]], *, top: int = 6) -> dict | None:
    """一行 → 命中信息。text 取最优先的那一对（核心档 + 最短跨度）。"""
    hits = find_all(line, table)
    doubles = find_double(line, table)
    # 叠字双 Cia 的写法更像样例，优先
    if doubles:
        d = doubles[0]
        return {
            "line": line,
            "kind": "double",
            "cia_ch": d["cia_ch"],
            "llo_ch": d["llo_ch"],
            "cia_pos": d["cia_pos"],
            "llo_pos": d["llo_pos"],
            "span": d["span"],
            "core": True,
            "ph": d["ph"],
            "text": render_double(line, d),
            "alts": [render(line, h, seed=i + 1) for i, h in enumerate(hits[:top - 1], 1)],
            "cells": cells_of(line, table),
        }
    if not hits:
        return None
    best = hits[0]
    return {
        "line": line,
        "cia_ch": best["cia_ch"],
        "llo_ch": best["llo_ch"],
        "cia_pos": best["cia_pos"],
        "llo_pos": best["llo_pos"],
        "span": best["span"],
        "core": best["core"],
        "ph": best["ph"],
        "text": render(line, best),
        "alts": [render(line, h, seed=i + 1) for i, h in enumerate(hits[1:top], 1)],
        "cells": cells_of(line, table),
    }


def main() -> int:
    table = load_table()
    text = sys.stdin.read() if len(sys.argv) < 2 else sys.argv[1]
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = match_line(line, table)
        print(line)
        if m:
            print(f"  → {m['text']}")
            print(
                f"    Cia={m['cia_ch']}@{m['cia_pos']}  llo={m['llo_ch']}@{m['llo_pos']}"
                f"  span={m['span']}  core={m['core']}"
            )
        else:
            print("  → （没有 c/ch/q … l 的配对）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
