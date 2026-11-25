#!/usr/bin/env python3
"""Check digit widths, OpenType figure features and character coverage of font files.

For each font: whether the default digits 0-9 share one advance width (tabular), which
figure features the font offers (tnum, pnum, lnum, onum, zero, ss..), whether the tnum
substitutes are equal-width, and which of the characters the interface needs are missing
(Latin-1 plus a short list of symbols).

usage: uv run --with fonttools python -I check_glyphs.py [--json out.json] <font> [<font> ...]
"""
import json
import sys

from fontTools.ttLib import TTFont

DIGITS = "0123456789"
# name -> character; what the interface is known or likely to use
SYMBOLS = {
    "degree": "°", "middle dot": "·", "multiplication": "×",
    "en dash": "–", "em dash": "—", "minus": "−", "plus-minus": "±",
    "micro": "µ", "superscript two": "²", "subscript two": "₂",
    "bullet": "•", "ellipsis": "…", "right quote": "’", "left quote": "‘",
    "left dquote": "“", "right dquote": "”", "almost equal": "≈",
    "less-equal": "≤", "greater-equal": "≥", "per mille": "‰",
    "arrow right": "→", "arrow left": "←", "arrow up": "↑",
    "arrow down": "↓", "check mark": "✓", "euro": "€",
    "no-break space": " ", "figure space": " ", "thin space": " ",
    "no-break hyphen": "‑",
}
LATIN1 = [chr(c) for c in list(range(0x20, 0x7F)) + list(range(0xA0, 0x100))]


def single_subs(font, feature):
    """Map glyph -> substitute for the single substitutions of a GSUB feature."""
    out = {}
    if "GSUB" not in font:
        return out
    gsub = font["GSUB"].table
    if not gsub.FeatureList:
        return out
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag != feature:
            continue
        for idx in rec.Feature.LookupListIndex:
            lookup = gsub.LookupList.Lookup[idx]
            for sub in lookup.SubTable:
                if sub.LookupType == 7:  # extension
                    sub = sub.ExtSubTable
                if sub.LookupType == 1:
                    out.update(sub.mapping)
    return out


def inspect(path):
    font = TTFont(path)
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    upm = font["head"].unitsPerEm
    digit_glyphs = [cmap.get(ord(d)) for d in DIGITS]
    widths = [hmtx[g][0] if g else None for g in digit_glyphs]
    feats = set()
    if "GSUB" in font and font["GSUB"].table.FeatureList:
        feats = {r.FeatureTag for r in font["GSUB"].table.FeatureList.FeatureRecord}
    tnum = single_subs(font, "tnum")
    tnum_widths = [hmtx[tnum.get(g, g)][0] if g else None for g in digit_glyphs]
    kern_digits = False
    if "GPOS" in font and font["GPOS"].table.FeatureList:
        kern_digits = "kern" in {r.FeatureTag for r in font["GPOS"].table.FeatureList.FeatureRecord}
    missing_latin1 = [c for c in LATIN1 if ord(c) not in cmap and c != "­"]
    missing = [n for n, c in SYMBOLS.items() if ord(c) not in cmap]
    name = font["name"]
    return {
        "file": path.split("/")[-1],
        "family": name.getDebugName(16) or name.getDebugName(1),
        "style": name.getDebugName(17) or name.getDebugName(2),
        "version": name.getDebugName(5),
        "upm": upm,
        "cap_height": getattr(font["OS/2"], "sCapHeight", None),
        "x_height": getattr(font["OS/2"], "sxHeight", None),
        "ascender": font["hhea"].ascent, "descender": font["hhea"].descent,
        "line_gap": font["hhea"].lineGap,
        "digit_widths": widths,
        "default_digits_tabular": len(set(widths)) == 1,
        "tnum_feature": "tnum" in feats,
        "tnum_digit_widths": tnum_widths if tnum else None,
        "tnum_tabular": (len(set(tnum_widths)) == 1) if tnum else None,
        "figure_features": sorted(f for f in feats if f in (
            "tnum", "pnum", "lnum", "onum", "zero", "frac", "sups", "subs", "sinf", "case",
            "ordn", "numr", "dnom") or f.startswith("ss")),
        "gpos_kern": kern_digits,
        "missing_latin1": "".join(missing_latin1),
        "missing_symbols": missing,
        "glyphs": font["maxp"].numGlyphs,
    }


def main():
    args = sys.argv[1:]
    out = None
    if args and args[0] == "--json":
        out = args[1]
        args = args[2:]
    rows = [inspect(p) for p in args]
    for r in rows:
        print("%s  [%s %s]  %s" % (r["file"], r["family"], r["style"], r["version"]))
        print("   upm %d  cap %s  x %s  asc %d desc %d gap %d  glyphs %d" % (
            r["upm"], r["cap_height"], r["x_height"], r["ascender"], r["descender"],
            r["line_gap"], r["glyphs"]))
        print("   digits %s -> %s" % (r["digit_widths"],
                                      "TABULAR by default" if r["default_digits_tabular"] else "proportional by default"))
        if r["tnum_feature"]:
            print("   tnum %s -> %s" % (r["tnum_digit_widths"], "tabular" if r["tnum_tabular"] else "NOT tabular"))
        else:
            print("   no tnum feature")
        print("   figure features: %s" % " ".join(r["figure_features"]))
        print("   missing Latin-1: %r" % r["missing_latin1"])
        print("   missing symbols: %s" % ", ".join(r["missing_symbols"]))
    if out:
        with open(out, "w") as fh:
            json.dump(rows, fh, indent=1, ensure_ascii=False)
            fh.write("\n")


if __name__ == "__main__":
    main()
