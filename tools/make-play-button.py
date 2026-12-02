"""生成 README 用的「在线试玩」按钮 docs/play.svg

字体转路径，不依赖客户端字体（Liberation Serif Bold，和字标同源）。
配色沿用字标：#d63384 粉底、白字、lucide 风格 ↗。

跑法：
    pip install fonttools
    python3 tools/make-play-button.py
"""

from __future__ import annotations

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

FONT = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
FONT_INDEX = 0
TEXT = "ciallo"
SIZE = 23
HEIGHT = 44
PAD = 26
GAP = 11
ARROW = 18
FILL = "#d63384"


def sc_index(path: str) -> int:
    for i in range(12):
        try:
            name = TTFont(path, fontNumber=i)["name"].getDebugName(4) or ""
        except Exception:
            break
        if "SC" in name:
            return i
    return 0


def main() -> int:
    font = TTFont(FONT, fontNumber=sc_index(FONT))
    upm = font["head"].unitsPerEm
    cmap = font.getBestCmap()
    glyphs = font.getGlyphSet()
    scale = SIZE / upm

    paths: list[str] = []
    x = PAD
    baseline = HEIGHT / 2 + SIZE * 0.36
    for ch in TEXT:
        gname = cmap.get(ord(ch))
        if not gname:
            raise SystemExit(f"字体里没有 {ch}")
        glyph = glyphs[gname]
        pen = SVGPathPen(glyphs)
        glyph.draw(pen)
        d = pen.getCommands()
        if d:
            paths.append(
                f'<path d="{d}" transform="translate({x:.2f} {baseline:.2f}) '
                f'scale({scale:.6f} {-scale:.6f})" fill="#fff"/>'
            )
        x += glyph.width * scale

    ax = x + GAP
    width = round(ax + ARROW + PAD)
    arrow_scale = ARROW / 24

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{HEIGHT}" '
        f'viewBox="0 0 {width} {HEIGHT}" role="img" aria-label="{TEXT}">\n'
        f"  <title>{TEXT}</title>\n"
        f'  <rect width="{width}" height="{HEIGHT}" rx="{HEIGHT / 2:.0f}" fill="{FILL}"/>\n'
        + "\n".join("  " + p for p in paths)
        + f'\n  <g transform="translate({ax - ARROW / 2:.2f} {HEIGHT / 2 - ARROW / 2:.2f}) scale({arrow_scale:.4f})">'
        '\n    <path d="M7 7h10v10M7 17 17 7" fill="none" stroke="#fff" '
        'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        "\n  </g>\n</svg>\n"
    )
    dest = Path(__file__).resolve().parent.parent / "docs" / "play.svg"
    dest.write_text(svg, encoding="utf-8")
    print(f"{dest}  {width}x{HEIGHT}  {len(svg) / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
