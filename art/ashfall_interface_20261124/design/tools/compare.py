#!/usr/bin/env python3
"""Side-by-side x2 crops of each rebuilt fragment and its concept reference, from specimen/specimen.png.

Finds the fragment stages' positions itself: writes a temporary copy of specimen.html with a small script that
records each #frag-* box, reads it back with headless Chromium --dump-dom, then crops with ImageMagick.
Output: specimen/compare_<name>.png (rebuilt left, concept right). Run render.sh first.

usage: python3 -I compare.py
"""
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = ROOT / "specimen"
PNG = SPEC / "specimen.png"
REF = SPEC / "ref"

# name: (stage id, sub-rectangle of the stage or None, reference image, reference scale)
PAIRS = {
    "mission": ("frag-mission", None, "c1_mission.png", 1.0),
    "vitals": ("frag-vitals", None, "c1_vitals.png", 1.0),
    "pack": ("frag-pack", (0, 0, 548, 145), "c1_backpack.png", 1.0),
    "weapon": ("frag-pack", (0, 150, 548, 180), "c1_weapon.png", 1.0),
    "c2a": ("frag-c2a", None, "c2a_vitals.png", 1.1),
    "keys": ("frag-keys", (0, 0, 600, 34), "c1_keyhints.png", 1.0),
}


def rects():
    src = (SPEC / "specimen.html").read_text()
    # measure after the web fonts have loaded, or the page above the fragments has fallback-font heights
    js = ("<script>document.fonts.ready.then(function(){var r={};document.querySelectorAll('[id^=frag-]').forEach(function(e){var b=e.getBoundingClientRect();"
          "r[e.id]=[Math.round(b.left+scrollX),Math.round(b.top+scrollY),Math.round(b.width),Math.round(b.height)];});"
          "document.body.setAttribute('data-rects',JSON.stringify(r));});</script>")
    tmp = SPEC / "_measure.html"
    tmp.write_text(src.replace("</body>", js + "</body>"))
    try:
        out = subprocess.run(["chromium", "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=1",
                              "--window-size=1920,1200", "--virtual-time-budget=2000", "--dump-dom",
                              "file://" + str(tmp)], capture_output=True, text=True, check=True).stdout
    finally:
        tmp.unlink()
    m = re.search(r"data-rects=\"([^\"]+)\"", out)
    return json.loads(m.group(1).replace("&quot;", '"'))


def main():
    r = rects()
    print(r)
    for name, (sid, sub, ref, scale) in PAIRS.items():
        x, y, w, h = r[sid]
        if sub:
            x, y, w, h = x + sub[0], y + sub[1], sub[2], sub[3]
        a, b = SPEC / "_a.png", SPEC / "_b.png"
        subprocess.run(["magick", str(PNG), "-crop", "%dx%d+%d+%d" % (w, h, x, y), "+repage",
                        "-filter", "point", "-resize", "200%", str(a)], check=True)
        rs = "%g%%" % (200 * scale)
        subprocess.run(["magick", str(REF / ref), "-filter", "Lanczos" if scale != 1 else "point", "-resize", rs,
                        str(b)], check=True)
        out = SPEC / ("compare_%s.png" % name)
        subprocess.run(["magick", str(a), str(b), "-background", "#000", "-gravity", "north", "+append", str(out)],
                       check=True)
        a.unlink()
        b.unlink()
        print(out.name)


if __name__ == "__main__":
    main()
