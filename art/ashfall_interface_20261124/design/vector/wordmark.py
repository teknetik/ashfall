"""ASHFALL wordmark, drawn from measurements of concept 1 (top left lettering).

Measured in concept-1 source pixels (cap top y=19, baseline y=55, see
ref/measure_wordmark.py), then shifted so the left foot of the first A is x=0
and the cap top is y=0. Cap height 36, width 324.6.
Writes wordmark.json and wordmark.svg.  Run: python3 wordmark.py
"""
import json
from pathlib import Path

from kit import n, poly, pl

HERE = Path(__file__).resolve().parent
OX, OY = 89.94, 19.0
K = 0.66          # A-leg run per unit of height; also the slant of the bar terminals
STEM = 11.0       # vertical stroke width
BAR = 7.6         # horizontal stroke height
TOP, BASE = 19.0, 55.0
MID0, MID1 = 32.9, 40.6        # middle bars (S, H, F)


def P(x, y):
    return (x - OX, y - OY)


def letter_a(apex_l):
    apex_r = apex_l + 10.0
    h = BASE - TOP
    lo = apex_l - K * h
    ro = apex_r + K * h
    t = (2 * STEM - (apex_r - apex_l)) / (2 * K)   # inner apex depth below the cap top
    cx = (apex_l + apex_r) / 2
    outline = poly(P(lo, BASE), P(apex_l, TOP), P(apex_r, TOP), P(ro, BASE),
                   P(ro - STEM, BASE), P(cx, TOP + t), P(lo + STEM, BASE))
    tip, base_y = 41.2, 49.6
    half = K * (base_y - tip)
    tri = poly(P(cx, tip), P(cx + half, base_y), P(cx - half, base_y))
    return outline, tri


def letter_s(x0=149.0, x1=192.0):
    ro, ri = 7.6, 2.5
    sl, sr = x0 + STEM, x1 - STEM          # inner stem edges
    top_end = x1 - 2.4                     # top bar stops short of the lower bowl
    b0, b1 = BASE - BAR, BASE
    t0, t1 = TOP, TOP + BAR

    def a(r, sweep, x, y):
        q = P(x, y)
        return f" A {n(r)} {n(r)} 0 0 {sweep} {n(q[0])} {n(q[1])}"

    def L(x, y):
        q = P(x, y)
        return f" L {n(q[0])} {n(q[1])}"

    s = P(x0 + ro, t0)
    d = f"M {n(s[0])} {n(s[1])}"
    d += L(top_end, t0) + L(top_end, t1) + L(sl + ri, t1)
    d += a(ri, 0, sl, t1 + ri) + L(sl, MID0 - ri) + a(ri, 0, sl + ri, MID0)
    d += L(x1 - ro, MID0) + a(ro, 1, x1, MID0 + ro)
    d += L(x1, b1 - ro) + a(ro, 1, x1 - ro, b1)
    d += L(x0, b1) + L(x0, b0) + L(sr - ri, b0)
    d += a(ri, 0, sr, b0 - ri) + L(sr, MID1 + ri) + a(ri, 0, sr - ri, MID1)
    d += L(x0 + ro, MID1) + a(ro, 1, x0, MID1 - ro)
    d += L(x0, t0 + ro) + a(ro, 1, x0 + ro, t0) + " Z"
    return d


def letter_h(x0=197.0, x1=240.6):
    return poly(P(x0, TOP), P(x0 + STEM, TOP), P(x0 + STEM, MID0), P(x1 - STEM, MID0),
                P(x1 - STEM, TOP), P(x1, TOP), P(x1, BASE), P(x1 - STEM, BASE),
                P(x1 - STEM, MID1), P(x0 + STEM, MID1), P(x0 + STEM, BASE), P(x0, BASE))


def letter_f(x0=248.3, top_end=290.5, mid_end=278.5):
    s = x0 + STEM
    return poly(P(x0, TOP), P(top_end, TOP), P(top_end - K * BAR, TOP + BAR),
                P(s, TOP + BAR), P(s, MID0), P(mid_end, MID0),
                P(mid_end - K * (MID1 - MID0), MID1), P(s, MID1), P(s, BASE), P(x0, BASE))


def letter_l(x0, foot_end):
    s = x0 + STEM
    return poly(P(x0, TOP), P(s, TOP), P(s, BASE - BAR), P(foot_end, BASE - BAR),
                P(foot_end - K * BAR, BASE), P(x0, BASE))


def build():
    a1, t1 = letter_a(113.7)
    a2, t2 = letter_a(113.7 + 189.7)
    paths = [
        {"d": a1, "mode": "fill", "width": 0, "letter": "A"},
        {"d": t1, "mode": "fill", "width": 0, "letter": "A", "role": "accent"},
        {"d": letter_s(), "mode": "fill", "width": 0, "letter": "S"},
        {"d": letter_h(), "mode": "fill", "width": 0, "letter": "H"},
        {"d": letter_f(), "mode": "fill", "width": 0, "letter": "F"},
        {"d": a2, "mode": "fill", "width": 0, "letter": "A"},
        {"d": t2, "mode": "fill", "width": 0, "letter": "A", "role": "accent"},
        {"d": letter_l(338.5, 375.5), "mode": "fill", "width": 0, "letter": "L"},
        {"d": letter_l(378.0, 414.5), "mode": "fill", "width": 0, "letter": "L"},
    ]
    width = round(414.5 - OX, 2)
    return {"viewBox": {"width": width, "height": 36}, "capHeight": 36,
            "note": "Fill paths, nonzero rule, no holes. role=accent marks the solid triangles "
                    "in the A counters: both pale cyan. The orange on the second A in concept 1 "
                    "is the ember streak that crosses F-A-L, not a second accent colour.",
            "variants": {"small": {"belowCapPx": 24, "omitRoles": ["accent"],
                                   "note": "Below 24 px cap height draw without the accent "
                                           "triangles; they smear at that size."}},
            "paths": paths}


def svg(data, ink="#E9ECEA", accent="#A9DCE0"):
    w, h = data["viewBox"]["width"], data["viewBox"]["height"]
    body = "\n".join(
        f'  <path d="{p["d"]}" fill="{accent if p.get("role") == "accent" else ink}"/>'
        for p in data["paths"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w * 4}" height="{h * 4}">\n<title>ASHFALL</title>\n{body}\n</svg>\n')


if __name__ == "__main__":
    data = build()
    (HERE / "wordmark.json").write_text(json.dumps(data, indent=1) + "\n")
    (HERE / "wordmark.svg").write_text(svg(data))
    small = dict(data, paths=[p for p in data["paths"] if p.get("role") != "accent"])
    (HERE / "wordmark_small.svg").write_text(svg(small))
    print("wrote wordmark.json, wordmark.svg; width", data["viewBox"]["width"])
