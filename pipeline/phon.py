"""ciallo 音系打分 —— 硬门 + 韵母 + 声调。

用户 2026-12-01 校准后的口径：

    硬门（不过门直接 0，没有折扣）
        Cia: c / ch / q          ← z/zh/j/s/sh/x 一律不要
        llo: l
    过门后打分
        韵母: Cia 要 a 系（a/ia/ua/ian/an/ang…）
              llo 要圆唇后元音（o/ou/uo/iu），lian 这种 ian 明显不搭
        声调: Cia 四声最贴（qia4），llo 二声最贴（lou2）
    相邻成词（span=0）: 韵母放宽 25%，连读时 n/ng 会接到下字声母上

反例（必须 0）：三月 san/yue、沉吟 chen/yin、须臾 xu/yu
正例（必须高）：千里、层楼、琼楼、恰…流、枪…龙、穿…楼、翠柳
"""

from __future__ import annotations

import sys
from functools import lru_cache
from math import sqrt
from pathlib import Path

from pypinyin import Style, lazy_pinyin

sys.path.insert(0, str(Path(__file__).resolve().parent))

# ---------------------------------------------------------------- 硬门
CIA_INIT = frozenset({"c", "ch", "q"})
LLO_INIT = frozenset({"l"})

# ---------------------------------------------------------------- 韵母
CIA_FIN = {
    "a": 1.0, "ia": 1.0, "ua": .95, "ian": .86, "an": .80, "ang": .80,
    "iang": .78, "uan": .78, "iong": .70, "ai": .55, "ao": .50,
    "eng": .56, "en": .50, "e": .44, "ei": .40, "ou": .40, "o": .36,
    "uo": .36, "ong": .34, "u": .30, "i": .24, "iu": .20, "ui": .28,
    "v": .16,
}
LLO_FIN = {
    "o": 1.0, "ou": .96, "uo": .95, "iu": .90, "ong": .70, "u": .56,
    "ao": .46, "a": .30, "e": .26, "ei": .26, "ai": .26, "i": .20,
    "ui": .20, "ie": .18, "eng": .16, "in": .16, "ing": .20,
    "ian": .12, "an": .12, "en": .12, "ve": .14, "v": .12,
    "iang": .12, "uang": .12,
}

# ---------------------------------------------------------------- 声调
CIA_TONE = {"4": 1.0, "1": .82, "2": .82, "3": .78, "5": .70}
LLO_TONE = {"2": 1.0, "1": .78, "4": .76, "3": .72, "5": .66}

W_INIT, W_FIN, W_TONE = .50, .35, .15

# 展示阈值：低于这个分不进 pool / 画廊
THRESHOLD = 0.65
# 下列分档给前端用
GOOD = 0.72


@lru_cache(maxsize=None)
def parse(ch: str) -> tuple[str, str, str]:
    """字 → (声母, 韵母, 声调)。用第一个读音，避开生僻多音。"""
    if not ch:
        return "", "", ""
    i = lazy_pinyin(ch, style=Style.INITIALS, strict=False)[0]
    f = lazy_pinyin(ch, style=Style.FINALS, strict=False)[0]
    t = lazy_pinyin(ch, style=Style.TONE3, neutral_tone_with_five=True)[0][-1]
    return i, f, t


def has_cia(ch: str) -> bool:
    return parse(ch)[0] in CIA_INIT


def has_llo(ch: str) -> bool:
    return parse(ch)[0] in LLO_INIT


def pair_score(cia_ch: str, llo_ch: str, span: int = 0) -> float:
    """一对 (Cia 字, llo 字) 的音系分，0~1。任一边不过硬门即 0。"""
    ci, cf, ct = parse(cia_ch)
    li, lf, lt = parse(llo_ch)
    if ci not in CIA_INIT or li not in LLO_INIT:
        return 0.0
    sf = sqrt(CIA_FIN.get(cf, .15) * LLO_FIN.get(lf, .12))
    if span == 0:                       # 相邻连读，韵母宽容 25%
        sf = min(1.0, sf * 1.25)
    st = sqrt(CIA_TONE.get(ct, .6) * LLO_TONE.get(lt, .6))
    # 声母过了硬门就是 1，只剩韵母和声调加权
    return sf ** W_FIN * st ** W_TONE


def explain(cia_ch: str, llo_ch: str, span: int = 0) -> str:
    ci, cf, ct = parse(cia_ch)
    li, lf, lt = parse(llo_ch)
    if ci not in CIA_INIT or li not in LLO_INIT:
        return f"{cia_ch}({ci}) / {llo_ch}({li}) → 硬门失败"
    return (
        f"{cia_ch}({ci}{cf}{ct}) / {llo_ch}({li}{lf}{lt}) → "
        f"韵母 {CIA_FIN.get(cf, .15):.2f}×{LLO_FIN.get(lf, .12):.2f} "
        f"声调 {CIA_TONE.get(ct, .6):.2f}×{LLO_TONE.get(lt, .6):.2f}"
    )


def main() -> int:
    cases = [
        ("千", "里"), ("层", "楼"), ("琼", "楼"), ("恰", "流"), ("枪", "龙"),
        ("穿", "楼"), ("乘", "楼"), ("穷", "里"), ("三", "月"), ("沉", "吟"),
        ("须", "臾"), ("翠", "柳"), ("清", "流"), ("青", "莲"), ("齿", "冷"),
        ("从", "来"), ("城", "楼"), ("苍", "龙"),
    ]
    print(f"{'Cia':<4}{'llo':<4}{'分':>6}   说明")
    for a, b in cases:
        print(f"{a:<4}{b:<4}{pair_score(a, b):>6.2f}   {explain(a, b)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
