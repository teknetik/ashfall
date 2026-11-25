#!/usr/bin/env python3
"""Print name-table and metric facts for font files.

usage: uv run --with fonttools python -I font_info.py <font> [<font> ...]
"""
import sys

from fontTools.ttLib import TTFont


def main():
    for path in sys.argv[1:]:
        f = TTFont(path, lazy=True)
        name = f["name"]
        get = lambda i: (name.getDebugName(i) or "")
        os2 = f["OS/2"]
        print(path)
        print("  family %r  sub %r  full %r  version %r" % (get(1), get(2), get(4), get(5)))
        print("  copyright %r" % get(0)[:160])
        print("  licence %r  url %r" % (get(13)[:90], get(14)))
        print("  upm %d  cap %s  xheight %s  weightclass %d  widthclass %d  glyphs %d" % (
            f["head"].unitsPerEm, getattr(os2, "sCapHeight", None),
            getattr(os2, "sxHeight", None), os2.usWeightClass, os2.usWidthClass,
            f["maxp"].numGlyphs))
        print("  fvar %s" % ("fvar" in f))


if __name__ == "__main__":
    main()
