#!/usr/bin/env python3
"""Render the benches boards, check their lettering, make the 1280 x 720 checks and the contact sheets.

Usage: python3 -I render.py [render|check|small|sheets|all] [board ...]
One browser at a time (shoot.sh and dumpdom.sh share the render lock).
"""
import html, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOOT = os.path.join(os.path.dirname(ROOT), "tools", "shoot.sh")
PNG = os.path.join(ROOT, "png")
BOARDS = [l.split("\t") for l in open(os.path.join(HERE, "boards.txt")).read().strip().split("\n")]
MAIN = ["r1-recipe-ready", "a2-bench-step", "j2-jack-choose"]


def render(names):
    os.makedirs(PNG, exist_ok=True)
    for n, _ in BOARDS:
        if names and n not in names:
            continue
        subprocess.run([SHOOT, os.path.join(ROOT, n + ".html"), os.path.join(PNG, n + ".png")], check=True, capture_output=True)
        print("rendered", n)


def check(names):
    """The fit check of every board, and the bench caption plates as tools/check.js measured and drew them
    (tools/platecheck.json: the line as rendered, the plate min(w + 64, 760), RULES.md 5)."""
    fit_path, plate_path = os.path.join(HERE, "fitcheck.json"), os.path.join(HERE, "platecheck.json")
    report = json.load(open(fit_path)) if names and os.path.exists(fit_path) else {}
    plates = json.load(open(plate_path)) if names and os.path.exists(plate_path) else {}
    for n, _ in BOARDS:
        if names and n not in names:
            continue
        dom = subprocess.run([os.path.join(HERE, "dumpdom.sh"), os.path.join(ROOT, n + ".html")], capture_output=True, text=True).stdout
        m = re.search(r'<pre id="fitcheck"[^>]*>(.*?)</pre>', dom, re.S)
        bad = json.loads(html.unescape(m.group(1))) if m else ["(no result: the check did not run)"]
        report[n] = bad
        p = re.search(r'<pre id="plates"[^>]*>(.*?)</pre>', dom, re.S)
        got = json.loads(html.unescape(p.group(1))) if p else []
        if got:
            plates[n] = got
        else:
            plates.pop(n, None)
        print(f"{n}: {'ok' if not bad else str(len(bad)) + ' problems'}"
              + "".join(f"  [plate {g['plate_w']} x {g['plate_h']} for a {g['line_w']} px line]" for g in got))
        for b in bad:
            print("   ", b)
    json.dump(report, open(fit_path, "w"), indent=1, ensure_ascii=False)
    json.dump(plates, open(plate_path, "w"), indent=1, ensure_ascii=False)


def small():
    out = os.path.join(ROOT, "png", "720")
    os.makedirs(out, exist_ok=True)
    crops = {  # the smallest lettering on each main board, at 1080p coordinates (scaled by 2/3 for 720)
        "r1-recipe-ready": [(660, 440, 600, 200), (1260, 480, 390, 360), (1100, 930, 560, 40), (270, 210, 380, 140)],
        "a2-bench-step": [(24, 60, 560, 110), (996, 1000, 600, 70), (24, 1006, 940, 52), (1584, 1006, 316, 52), (700, 62, 520, 76)],
        "j2-jack-choose": [(470, 236, 980, 150), (470, 400, 980, 210), (470, 730, 980, 110)],
        # round 3: the pack-it-in control held (a7) and stacked at Larger Text with its measured caption plate (a9)
        "a7-repair-abandon": [(1584, 1006, 316, 52)],
        "a9-bench-larger-text": [(660, 60, 600, 92), (1584, 996, 316, 80)],
    }
    for n in crops:
        src = os.path.join(PNG, n + ".png")
        dst = os.path.join(out, n + "-1280x720.png")
        subprocess.run(["magick", src, "-filter", "Triangle", "-resize", "1280x720!", dst], check=True)
        for i, (x, y, w, h) in enumerate(crops[n]):
            s = 2 / 3
            geo = f"{int(w * s)}x{int(h * s)}+{int(x * s)}+{int(y * s)}"
            subprocess.run(["magick", dst, "-crop", geo, "+repage", "-filter", "point", "-resize", "300%",
                            os.path.join(out, f"{n}-1280x720-crop{i + 1}.png")], check=True)
        print("720 check", n)


def sheets():
    names = [n for n, _ in BOARDS]
    labels = dict(BOARDS)
    half = (len(names) + 1) // 2
    for k, part in enumerate((names[:half], names[half:]), 1):
        args = ["magick", "montage"]
        for n in part:
            args += ["-label", f"{n}: {labels[n]}", os.path.join(PNG, n + ".png")]
        args += ["-tile", "3x", "-geometry", "1240x698+12+12", "-background", "#0b0f10", "-fill", "#c8dcdf",
                 "-font", os.path.join(os.path.dirname(os.path.dirname(ROOT)), "design", "fonts", "SofiaSansSemiCondensed-Medium.ttf"),
                 "-pointsize", "22", "-depth", "8", os.path.join(ROOT, f"sheet-{k}.png")]
        subprocess.run(args, check=True)
        print("sheet", k)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = sys.argv[2:]
    if what in ("render", "all"):
        render(names)
    if what in ("check", "all"):
        check(names)
    if what in ("small", "all"):
        small()
    if what in ("sheets", "all"):
        sheets()
