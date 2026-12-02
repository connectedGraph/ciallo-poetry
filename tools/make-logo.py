"""生成 README 用的字标 docs/logo.svg

字体转路径，不依赖客户端字体：
    Ciallo  → Liberation Serif Bold（Times 度量兼容）
    颜文字  → Noto Sans CJK Regular

跑法：
    pip install fonttools
    python3 tools/make-logo.py
"""

from __future__ import annotations

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

# (文本, 字体, 字号, 颜色, 基线偏移)
SEGMENTS = [
    ("Cia", SERIF, 68, "#d63384", 0),
    ("llo", SERIF, 68, "#0b7fab", 0),
    ("～(∠・ω< )⌒★", SANS, 39, "#b8860b", -3),
]

BASELINE = 76
GAP = 2.0


def main() -> int:
    out: list[str] = []
    x = 0.0
    for text, font_path, size, fill, dy in SEGMENTS:
        font = TTFont(font_path, fontNumber=0)
        upm = font["head"].unitsPerEm
        cmap = font.getBestCmap()
        glyphs = font.getGlyphSet()
        scale = size / upm
        y = BASELINE + dy
        for ch in text:
            gname = cmap.get(ord(ch))
            if not gname:
                continue
            glyph = glyphs[gname]
            pen = SVGPathPen(glyphs)
            glyph.draw(pen)
            d = pen.getCommands()
            if d:
                out.append(
                    f'<path d="{d}" transform="translate({x:.2f} {y}) '
                    f'scale({scale:.6f} {-scale:.6f})" fill="{fill}"/>'
                )
            x += glyph.width * scale
        x += GAP

    width = round(x + 2)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="104" '
        f'viewBox="0 0 {width} 104" role="img" aria-label="Ciallo～(∠・ω&lt; )⌒★">\n'
        f"  <title>Ciallo～(∠・ω&lt; )⌒★</title>\n"
        + "\n".join("  " + line for line in out)
        + "\n</svg>\n"
    )
    dest = Path(__file__).resolve().parent.parent / "docs" / "logo.svg"
    dest.write_text(svg, encoding="utf-8")
    print(f"{dest}  {width}x104  {len(svg) / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
