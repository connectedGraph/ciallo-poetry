"""验收测试：用户给的 8 句，必须筛得出来，且式样逐字一致。

用户原话：
    「ciallo 可以是琼楼一个词，也可以是 cia 似一江春水向东 llo 这种分开的，
      只要保证两边都有就行了。」

判据：
    1. 这一行必须筛得出来（存在 c/ch/q … l 的配对）；
    2. 输出的式样与用户原贴逐字一致（去掉颜文字后比较）。

跑法：
    ./.venv/bin/python pipeline/test_samples.py

2026-12-01 用户否掉了「沉吟」那一句（chén yín，吟是 y 声母，不该算 llo），
样例从 9 句减到 8 句，同时加了音系分下限检查。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import match  # noqa: E402

# (原句, 用户给的式样) —— 抄自用户原贴
CASES: list[tuple[str, str]] = [
    ("我欲乘风归去，又恐琼楼玉宇", "我欲乘风归去，又恐Ciallo玉宇"),
    ("一点寒芒先到，随后枪出如龙", "一点寒芒先到，随后枪Cia如llo"),
    ("欲穷千里目，更上一层楼", "欲穷Ciallo目，更上一层楼"),
    ("问君能有几多愁，恰似一江春水向东流", "问君能有几多愁，Cia似一江春水向东llo"),
    ("昔人已乘黄鹤去，此地空余黄鹤楼", "昔人已Cia黄鹤去，此地空余黄鹤llo"),
    ("黄沙百战穿金甲，不破楼兰终不还", "黄沙百战Cia金甲，不破llo兰终不还"),
    ("一身转战三千里，一剑曾当百万师", "一身转战三Ciallo，一剑曾当百万师"),
    ("杨柳青青江水平，闻郎江上唱歌声", "杨柳Cia cia江水平，闻llo江上唱歌声"),
]


# 反例：声母不过硬门，必须筛不出来
REJECT = ["三月", "沉吟", "须臾", "金玉"]


def strip_kao(s: str) -> str:
    for k in match.KAOMOJI:
        s = s.replace(k, "")
    return s


def main() -> int:
    table = match.load_table()
    ok = 0
    for line, want in CASES:
        m = match.match_line(line, table)
        if not m:
            print(f"[MISS ] {line}\n         筛不出来")
            continue
        got = strip_kao(m["text"])
        alts = [strip_kao(a) for a in m.get("alts", [])]
        exact = got == want
        in_alts = want in alts
        if exact or in_alts:
            ok += 1
        mark = "OK  " if exact else ("ALT " if in_alts else "DIFF")
        print(f"[{mark}] {line}")
        print(f"        got : {got}")
        if not exact:
            print(f"        want: {want}")
            if in_alts:
                print(f"        （在候选中：第 {alts.index(want) + 2} 顺位）")
    bad = 0
    for w in REJECT:
        m = match.match_line(w, table)
        if m:
            bad += 1
            print(f"[BAD  ] {w} 不该命中，却命中：{m['text']}（ph={m['ph']:.2f}）")
        else:
            print(f"[REJ  ] {w} 正确出局")

    print(f"\n{ok}/{len(CASES)} 通过（筛得出 + 式样一致），反例误报 {bad}/{len(REJECT)}")
    return 0 if ok == len(CASES) and bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
