#!/usr/bin/env python3
"""Build the interface's static font files in design/fonts/ from the Google Fonts variable file.

Source: type-match/candidates/sofiasanssemicondensed/SofiaSansSemiCondensed[wght].ttf, downloaded from
github.com/google/fonts (commit and sha256 in type-match/candidates/manifest.json; checked here).

Writes
  SofiaSansSemiCondensed-Regular.ttf      wght 400
  SofiaSansSemiCondensed-Medium.ttf       wght 500
  SofiaSansSemiCondensed-SemiBold.ttf     wght 600
  SofiaSansSemiCondensedTab-SemiBold.ttf  wght 600, tabular figures by default
and copies OFL.txt. (A Tab Medium file was dropped on 24 Nov: no type step uses Num 500 any more.)

The Tab file points the character map of every character the font's 'tnum' feature substitutes (the digits) at
the tabular glyphs, so equal-width digits need no OpenType feature support in the engine, and narrows those
tabular glyphs from 603 units to the widest proportional digit of that weight (559 at SemiBold, 556 at Medium;
outlines re-centred). All files also point 'g' at the font's own single-storey g.ss02 (see single_storey_g).
Nothing else changes, so every file is a modified version under OFL 1.1.
Sofia Sans declares no Reserved Font Name, so the modified files may keep a name built on it; the Tab file is
renamed "... Tab" so it cannot be mistaken for the original (OFL 1.1, conditions 3 and 5).

usage: uv run --with fonttools python -I build_fonts.py
"""
import hashlib
import json
import pathlib
import shutil

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
CAND = ROOT / "type-match" / "candidates"
SRC = CAND / "sofiasanssemicondensed" / "SofiaSansSemiCondensed[wght].ttf"
OUT = ROOT / "fonts"
FAMILY = "Sofia Sans Semi Condensed"
PS = "SofiaSansSemiCondensed"
STYLE = {400: "Regular", 500: "Medium", 600: "SemiBold"}
BUILDS = [(400, False), (500, False), (600, False), (600, True)]


def tnum_map(font):
    """glyph -> tabular glyph from the GSUB 'tnum' single substitutions."""
    out = {}
    gsub = font["GSUB"].table
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag != "tnum":
            continue
        for idx in rec.Feature.LookupListIndex:
            for sub in gsub.LookupList.Lookup[idx].SubTable:
                if sub.LookupType == 7:
                    sub = sub.ExtSubTable
                if sub.LookupType == 1:
                    out.update(sub.mapping)
    return out


def single_storey_g(font):
    """Make the stylistic set 2 'g' (plain single-storey, no flat top bar) the default 'g'.

    The default g has a flat bar across its top that reads like a strike-through at HUD sizes; the concept
    uses a plain g. U+0067 is pointed at g.ss02, so engines that do not apply ss02 still draw the plain form.
    The accented g's in this font (gbreve, gdotaccent, gcommaaccent) are already built on g.ss02; any composite
    still built on 'g' is rebased here.
    """
    glyf, hmtx = font["glyf"], font["hmtx"]
    assert "g.ss02" in font.getGlyphOrder(), "g.ss02 missing"
    for table in font["cmap"].tables:
        if ord("g") in table.cmap:
            table.cmap[ord("g")] = "g.ss02"
    dadv = hmtx["g.ss02"][0] - hmtx["g"][0]
    swapped = []
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if name in ("g", "g.ss02") or not glyph.isComposite():
            continue
        if any(c.glyphName == "g" for c in glyph.components):
            for c in glyph.components:
                if c.glyphName == "g":
                    c.glyphName = "g.ss02"
            glyph.recalcBounds(glyf)
            adv, lsb = hmtx[name]
            hmtx[name] = (adv + dadv, getattr(glyph, "xMin", lsb))
            swapped.append(name)
    print("  g -> g.ss02 (advance change %+d); composites rebased:" % dadv, " ".join(swapped))


def set_names(font, family, style, ps_family):
    name = font["name"]
    for nid in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
        name.removeNames(nameID=nid)
    ribbi = style in ("Regular", "Bold")
    legacy_family = family if ribbi else "%s %s" % (family, style)
    legacy_style = style if ribbi else "Regular"
    full = "%s %s" % (family, style)
    ps = "%s-%s" % (ps_family, style)
    version = font["head"].fontRevision
    for nid, value in ((1, legacy_family), (2, legacy_style), (3, "%.3f;ASHFALL;%s" % (version, ps)),
                       (4, full), (6, ps), (16, family), (17, style)):
        name.setName(value, nid, 3, 1, 0x409)
    if "STAT" in font:
        del font["STAT"]


def main():
    manifest = json.loads((CAND / "manifest.json").read_text())
    want = [f for f in manifest["families"]["sofiasanssemicondensed"]["files"] if f["file"] == SRC.name][0]
    digest = hashlib.sha256(SRC.read_bytes()).hexdigest()
    assert digest == want["sha256"], "source file does not match the downloaded original"
    OUT.mkdir(parents=True, exist_ok=True)
    for wght, tab in BUILDS:
        font = instancer.instantiateVariableFont(TTFont(SRC), {"wght": wght}, inplace=False)
        style = STYLE[wght]
        family, ps_family = FAMILY, PS
        if tab:
            family, ps_family = FAMILY + " Tab", PS + "Tab"
            mapping = tnum_map(font)
            pmap = dict(font.getBestCmap())  # proportional digits, read before the remap below
            changed = 0
            for table in font["cmap"].tables:
                for cp, g in list(table.cmap.items()):
                    if g in mapping:
                        table.cmap[cp] = mapping[g]
                        changed += 1
            assert changed, "no tnum substitutions applied"
            # Narrow the tabular figures from 603 to the width of this weight's widest proportional digit
            # (556 at Medium, 559 at SemiBold), outlines centred in the new advance: tabular, and no digit is
            # squeezed below its own proportional width.
            glyf, hmtx = font["glyf"], font["hmtx"]
            tab_advance = max(hmtx[pmap[ord(c)]][0] for c in "0123456789")
            for g in set(mapping.values()):
                adv, lsb = hmtx[g]
                dx = -((adv - tab_advance) // 2)
                glyph = glyf[g]
                if glyph.isComposite():
                    for comp in glyph.components:
                        comp.x += dx
                elif glyph.numberOfContours > 0:
                    glyph.coordinates.translate((dx, 0))
                glyph.recalcBounds(glyf)
                hmtx[g] = (tab_advance, getattr(glyph, "xMin", lsb + dx))
            print("  tabular digits at", tab_advance, "units")
        single_storey_g(font)
        font["OS/2"].usWeightClass = wght
        set_names(font, family, style, ps_family)
        dest = OUT / ("%s-%s.ttf" % (ps_family, style))
        font.save(dest)
        print(dest.name, dest.stat().st_size, "bytes")
    shutil.copy(CAND / "sofiasanssemicondensed" / "OFL.txt", OUT / "OFL.txt")


if __name__ == "__main__":
    main()
