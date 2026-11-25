"""Where does the workspace edge sit in a game frame? Scans lines across the drawn outline (the brightest cyan-white
pixels) and compares them with SHOT-v2 section 3.4's virtual corners. Usage: python3 -I measure_frame.py FRAME.png"""
import subprocess, sys

FRAME = sys.argv[1]
TL, TR, BR, BL = (910.7, 145.9), (1752.4, 116.7), (1753.1, 674.5), (896.6, 644.9)


def line(x0, y0, w, h):
    out = subprocess.run(["magick", FRAME, "-crop", "%dx%d+%d+%d" % (w, h, x0, y0), "+repage", "-depth", "8", "txt:-"],
                         capture_output=True, text=True).stdout.splitlines()[1:]
    px = []
    for ln in out:
        pos, rest = ln.split(":", 1)
        x, y = map(int, pos.split(","))
        rgb = rest.split("(")[1].split(")")[0].split(",")[:3]
        r, g, b = [float(v) for v in rgb]
        px.append((x + x0, y + y0, r, g, b))
    return px


def edge_score(r, g, b):
    # the drawn edge is near-white cyan (#C9FFFF): high green and blue, red a little lower
    return min(g, b) - 0.35 * max(0.0, 160 - r)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def report(name, px, axis, expect):
    best = max(px, key=lambda p: edge_score(*p[2:]))
    got = best[1] if axis == "y" else best[0]
    print("%-22s found %s=%.0f (rgb %d,%d,%d)  SHOT-v2 %.1f  diff %+.1f" % (name, axis, got, best[2], best[3], best[4], expect, got - expect))


for x in (1100, 1300, 1500, 1650):
    t = (x - TL[0]) / (TR[0] - TL[0])
    report("top at x %d" % x, line(x, 90, 1, 80), "y", lerp(TL, TR, t)[1])
for x in (1300, 1500, 1650):
    t = (x - BL[0]) / (BR[0] - BL[0])
    report("bottom at x %d" % x, line(x, 630, 1, 70), "y", lerp(BL, BR, t)[1])
for y in (250, 400, 550):
    t = (y - TL[1]) / (BL[1] - TL[1])
    report("left at y %d" % y, line(870, y, 70, 1), "x", lerp(TL, BL, t)[0])
for y in (250, 400, 550):
    t = (y - TR[1]) / (BR[1] - TR[1])
    report("right at y %d" % y, line(1720, y, 70, 1), "x", lerp(TR, BR, t)[0])
