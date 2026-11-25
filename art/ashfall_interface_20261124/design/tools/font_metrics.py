#!/usr/bin/env python3
"""Print vertical metrics, digit advances and the g / g.ss02 glyphs of the built fonts (fontTools).

usage: uv run --with fonttools python -I font_metrics.py
"""
import pathlib

from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
for p in sorted((ROOT / "fonts").glob("*.ttf")):
    f = TTFont(p)
    upm = f["head"].unitsPerEm
    hh, os2 = f["hhea"], f["OS/2"]
    cmap = f.getBestCmap()
    hm = f["hmtx"]
    digits = [hm[cmap[ord(c)]][0] for c in "0123456789"]
    print(p.name, "upm", upm, "hhea", hh.ascent, hh.descent, hh.lineGap,
          "typo", os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap,
          "win", os2.usWinAscent, os2.usWinDescent, "useTypo", bool(os2.fsSelection & 128),
          "cap", os2.sCapHeight, "x", os2.sxHeight)
    print("   digits", digits, "g ->", cmap[ord("g")], "ss02 present", "g.ss02" in f.getGlyphOrder())
