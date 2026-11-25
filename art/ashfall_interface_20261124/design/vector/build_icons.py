"""Write icons.json from icons.py and check every path against the kit rules.

Checks: only absolute M L H V A C Q Z commands; geometry (stroke edge included)
inside the 2-unit margin; vertices on half units (arc and computed points are
reported, not failed).  Run: python3 build_icons.py
"""
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from icons import ICONS, GROUPS  # noqa: E402

ALLOWED = set("MLHVACQZ")
TOKEN = re.compile(r"[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?")
ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "A": 7, "C": 6, "Q": 4, "Z": 0}


def parse(d):
    toks = TOKEN.findall(d)
    out, i, cmd = [], 0, None
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            if t not in ALLOWED:
                raise ValueError(f"command {t!r} not allowed")
            cmd = t
            i += 1
            if cmd == "Z":
                out.append(("Z", []))
                continue
        k = ARGS[cmd]
        args = [float(x) for x in toks[i:i + k]]
        if len(args) != k:
            raise ValueError(f"bad args for {cmd}")
        out.append((cmd, args))
        i += k
    return out


def arc_points(p0, rx, ry, phi, large, sweep, p1, steps=24):
    """Sample an SVG arc (endpoint form; phi assumed 0 in this kit)."""
    x1, y1 = p0
    x2, y2 = p1
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    lam = dx * dx / (rx * rx) + dy * dy / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * dy * dy - ry * ry * dx * dx
    den = rx * rx * dy * dy + ry * ry * dx * dx
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        co = -co
    cxp, cyp = co * rx * dy / ry, -co * ry * dx / rx
    cx, cy = cxp + (x1 + x2) / 2, cyp + (y1 + y2) / 2
    a0 = math.atan2((dy - cyp) / ry, (dx - cxp) / rx)
    a1 = math.atan2((-dy - cyp) / ry, (-dx - cxp) / rx)
    da = a1 - a0
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    return [(cx + rx * math.cos(a0 + da * s / steps), cy + ry * math.sin(a0 + da * s / steps))
            for s in range(steps + 1)]


MITER_LIMIT = 4.0


def subpaths(cmds):
    """Split into (points, closed) runs, arcs and curves sampled."""
    runs, cur_run = [], None
    for c, a in cmds:
        if c == "M":
            if cur_run and len(cur_run[0]) > 1:
                runs.append(cur_run)
            cur_run = [[(a[0], a[1])], False]
            continue
        sub, _ = flatten([("M", list(cur_run[0][-1])), (c, a)])
        if c == "Z":
            cur_run[1] = True
            runs.append(cur_run)
            cur_run = [[cur_run[0][0]], False]
            continue
        cur_run[0].extend(sub[1:])
    if cur_run and len(cur_run[0]) > 1:
        runs.append(cur_run)
    return runs


def stroke_extent(cmds, hw):
    """Every outline point a stroke can reach: edge offsets, square caps, mitre tips
    (limit 4, bevel beyond it), as SVG and Painter2D with miterLimit 4 draw them."""
    out = []
    for pts, closed in subpaths(cmds):
        q = [pts[0]]
        for p in pts[1:]:
            if math.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) > 1e-6:
                q.append(p)
        if closed and len(q) > 2 and math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) < 1e-6:
            q.pop()
        if len(q) < 2:
            continue
        segs = list(zip(q, q[1:] + ([q[0]] if closed else [])))
        dirs = []
        for a, b in segs:
            m = math.hypot(b[0] - a[0], b[1] - a[1])
            u = ((b[0] - a[0]) / m, (b[1] - a[1]) / m)
            dirs.append(u)
            for p in (a, b):
                out += [(p[0] - u[1] * hw, p[1] + u[0] * hw), (p[0] + u[1] * hw, p[1] - u[0] * hw)]
        joins = range(len(segs)) if closed else range(1, len(segs))
        for i in joins:
            u, v = dirs[i - 1], dirs[i]
            p = segs[i][0]
            cos_t = -(u[0] * v[0] + u[1] * v[1])          # interior angle between the edges
            sin_half = math.sqrt(max(0.0, (1 - cos_t) / 2))
            if sin_half < 1e-6 or 1 / sin_half > MITER_LIMIT:
                continue
            bx, by = u[0] - v[0], u[1] - v[1]
            m = math.hypot(bx, by)
            if m < 1e-9:
                continue
            k = hw / sin_half
            out.append((p[0] + bx / m * k, p[1] + by / m * k))
        if not closed:
            for p, u, sgn in ((q[0], dirs[0], -1), (q[-1], dirs[-1], 1)):
                e = (p[0] + sgn * u[0] * hw, p[1] + sgn * u[1] * hw)
                out += [(e[0] - u[1] * hw, e[1] + u[0] * hw), (e[0] + u[1] * hw, e[1] - u[0] * hw)]
    return out


def flatten(cmds):
    pts, cur, start, verts = [], (0, 0), (0, 0), []
    for c, a in cmds:
        if c == "M":
            cur = start = (a[0], a[1]); pts.append(cur); verts.append(cur)
        elif c == "L":
            cur = (a[0], a[1]); pts.append(cur); verts.append(cur)
        elif c == "H":
            cur = (a[0], cur[1]); pts.append(cur); verts.append(cur)
        elif c == "V":
            cur = (cur[0], a[0]); pts.append(cur); verts.append(cur)
        elif c == "A":
            end = (a[5], a[6])
            pts += arc_points(cur, a[0], a[1], a[2], int(a[3]), int(a[4]), end)
            cur = end
        elif c == "Q":
            p1, end = (a[0], a[1]), (a[2], a[3])
            for s in range(17):
                t = s / 16
                pts.append(((1 - t) ** 2 * cur[0] + 2 * (1 - t) * t * p1[0] + t * t * end[0],
                            (1 - t) ** 2 * cur[1] + 2 * (1 - t) * t * p1[1] + t * t * end[1]))
            cur = end
        elif c == "C":
            p1, p2, end = (a[0], a[1]), (a[2], a[3]), (a[4], a[5])
            for s in range(17):
                t = s / 16
                u = 1 - t
                pts.append((u ** 3 * cur[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * end[0],
                            u ** 3 * cur[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * end[1]))
            cur = end
        elif c == "Z":
            cur = start
    return pts, verts


def check(name, paths):
    problems, offgrid = [], 0
    for p in paths:
        cmds = parse(p["d"])
        pts, verts = flatten(cmds)
        if p["mode"] == "stroke":
            pts = stroke_extent(cmds, p["width"] / 2)
        if p.get("rule") not in (None, "evenodd"):
            problems.append(f"unknown fill rule {p['rule']!r}")
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        if min(xs) < 1.99 or min(ys) < 1.99 or max(xs) > 22.01 or max(ys) > 22.01:
            problems.append(f"outside margin: x {min(xs):.2f}..{max(xs):.2f} "
                            f"y {min(ys):.2f}..{max(ys):.2f}")
        offgrid += sum(1 for v in verts if abs(v[0] * 2 - round(v[0] * 2)) > 1e-6
                       or abs(v[1] * 2 - round(v[1] * 2)) > 1e-6)
    return problems, offgrid


def main():
    out, bad = {}, 0
    report = []
    for group, names in GROUPS.items():
        for name in names:
            paths = ICONS[name]
            probs, off = check(name, paths)
            if probs:
                bad += 1
                report.append(f"FAIL {name}: " + "; ".join(probs))
            if off:
                report.append(f"note {name}: {off} vertices off the half-unit grid (computed geometry)")
            out[name] = {"viewBox": 24, "group": group, "paths": paths}
    (HERE / "icons.json").write_text(json.dumps(out, indent=1) + "\n")
    print("\n".join(report))
    print(f"{len(out)} icons in {len(GROUPS)} groups, {bad} failing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
