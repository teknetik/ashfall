"""Path helpers for the Ashfall vector kit.

Every helper returns SVG path data that uses only absolute M, L, A, Z (the subset
the Unity Painter2D parser accepts: M L H V A C Q Z). Numbers are written with at
most two decimals. Angles are in degrees on screen axes (x right, y down), so an
increasing angle runs clockwise on screen and maps to the SVG arc sweep flag 1.
"""
import math


def n(v):
    """Format a number: at most two decimals, no trailing zeros, no '-0'."""
    v = round(v + 0.0, 2)
    if v == 0:
        v = 0.0
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pt(p):
    return f"{n(p[0])} {n(p[1])}"


def pl(*pts, z=False):
    """Polyline through points; z closes it."""
    d = "M " + pt(pts[0]) + "".join(" L " + pt(p) for p in pts[1:])
    return d + (" Z" if z else "")


def poly(*pts):
    return pl(*pts, z=True)


def polar(c, r, a):
    t = math.radians(a)
    return (c[0] + r * math.cos(t), c[1] + r * math.sin(t))


def circle(cx, cy, r):
    """Circle as two arcs, as the kit format requires."""
    return (f"M {n(cx - r)} {n(cy)} A {n(r)} {n(r)} 0 1 1 {n(cx + r)} {n(cy)} "
            f"A {n(r)} {n(r)} 0 1 1 {n(cx - r)} {n(cy)} Z")


def arc(cx, cy, r, a0, a1):
    """Open arc from angle a0 to a1 (a1 > a0, clockwise on screen)."""
    p0, p1 = polar((cx, cy), r, a0), polar((cx, cy), r, a1)
    large = 1 if (a1 - a0) > 180 else 0
    return f"M {pt(p0)} A {n(r)} {n(r)} 0 {large} 1 {pt(p1)}"


def arc_arrow(cx, cy, r, a0, a1, head=2.5):
    """Arc with an open chevron head at its a1 end, pointing along the motion."""
    end = polar((cx, cy), r, a1)
    t = math.radians(a1)
    tan = (-math.sin(t), math.cos(t))          # clockwise tangent
    back = (-tan[0], -tan[1])
    def rot(v, deg):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)
    a = rot(back, 45)
    b = rot(back, -45)
    h1 = (end[0] + a[0] * head, end[1] + a[1] * head)
    h2 = (end[0] + b[0] * head, end[1] + b[1] * head)
    return [arc(cx, cy, r, a0, a1), pl(h1, end, h2)]


def crect(x0, y0, x1, y1, c=0.0, corners="tl tr br bl"):
    """Rectangle with 45 degree corner cuts of size c on the named corners."""
    cs = corners.split()
    p = []
    p += [(x0, y0 + c), (x0 + c, y0)] if "tl" in cs and c else [(x0, y0)]
    p += [(x1 - c, y0), (x1, y0 + c)] if "tr" in cs and c else [(x1, y0)]
    p += [(x1, y1 - c), (x1 - c, y1)] if "br" in cs and c else [(x1, y1)]
    p += [(x0 + c, y1), (x0, y1 - c)] if "bl" in cs and c else [(x0, y1)]
    return poly(*p)


def rot_rect(center, along, length0, length1, half_w):
    """Rectangle along a unit direction 'along' from length0 to length1, half width half_w."""
    ux, uy = along
    vx, vy = -uy, ux
    cx, cy = center
    a = (cx + ux * length0 + vx * half_w, cy + uy * length0 + vy * half_w)
    b = (cx + ux * length1 + vx * half_w, cy + uy * length1 + vy * half_w)
    c = (cx + ux * length1 - vx * half_w, cy + uy * length1 - vy * half_w)
    d = (cx + ux * length0 - vx * half_w, cy + uy * length0 - vy * half_w)
    return poly(a, b, c, d)


def crescent(c1, R, c2, r):
    """Crescent: the part of circle (c1, R) outside circle (c2, r)."""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    a = (R * R - r * r + d * d) / (2 * d)
    h = math.sqrt(R * R - a * a)
    mx, my = c1[0] + a * dx / d, c1[1] + a * dy / d
    p1 = (mx + h * dy / d, my - h * dx / d)
    p2 = (mx - h * dy / d, my + h * dx / d)
    # outer arc the long way round (away from c2), inner arc back
    return (f"M {pt(p1)} A {n(R)} {n(R)} 0 1 0 {pt(p2)} "
            f"A {n(r)} {n(r)} 0 0 1 {pt(p1)} Z")


def ngon(c, r, sides, start):
    return poly(*[polar(c, r, start + i * 360.0 / sides) for i in range(sides)])


def wrench_head(h, s=1.0):
    """Open-jaw wrench head centred at h, shaft running down-left at 45 degrees.

    Returns (outline, shaft_start) where shaft_start is the middle of the head's base.
    """
    def P(across, along):
        # across = (1, 1) direction, along = (1, -1) direction, both in grid steps
        return (h[0] + (across + along) * s, h[1] + (across - along) * s)
    pts = [P(-2.5, -2), P(2.5, -2), P(2.5, 2.5), P(1, 2.5), P(1, 0.5),
           P(-1, 0.5), P(-1, 2.5), P(-2.5, 2.5)]
    return poly(*pts), P(0, -2)


def xf(pts, ang=0.0, scale=1.0, to=(0.0, 0.0)):
    """Rotate points by ang degrees (clockwise on screen) about the origin, scale, then move."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(to[0] + scale * (x * c - y * s), to[1] + scale * (x * s + y * c)) for x, y in pts]


def fit(groups, ang, box=(2.5, 2.5, 21.5, 21.5)):
    """Rotate several point lists together and fit them uniformly into box (centred).

    Returns the transformed lists and the (scale, to) used, so stroke-only parts can
    be placed with the same transform.
    """
    rot = [xf(g, ang) for g in groups]
    xs = [p[0] for g in rot for p in g]
    ys = [p[1] for g in rot for p in g]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    k = min((box[2] - box[0]) / w, (box[3] - box[1]) / h)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    ox, oy = cx - k * (min(xs) + max(xs)) / 2, cy - k * (min(ys) + max(ys)) / 2
    return [[(ox + k * x, oy + k * y) for x, y in g] for g in rot], k, (ox, oy)


def _unit(dx, dy):
    m = math.hypot(dx, dy)
    return (dx / m, dy / m)


def stroke_poly(pts, hw):
    """Outline of an open polyline drawn with half width hw, square caps, mitre joins.

    Used to cut stroke-shaped holes (check marks, slits) out of solid shapes.
    """
    pts = list(pts)
    d = [_unit(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    nrm = [(-y, x) for x, y in d]

    def side(sign):
        out = []
        for i, p in enumerate(pts):
            if i == 0:
                q = (p[0] - d[0][0] * hw, p[1] - d[0][1] * hw)
                out.append((q[0] + sign * nrm[0][0] * hw, q[1] + sign * nrm[0][1] * hw))
            elif i == len(pts) - 1:
                q = (p[0] + d[-1][0] * hw, p[1] + d[-1][1] * hw)
                out.append((q[0] + sign * nrm[-1][0] * hw, q[1] + sign * nrm[-1][1] * hw))
            else:
                n1, n2 = nrm[i - 1], nrm[i]
                m = _unit(n1[0] + n2[0], n1[1] + n2[1])
                k = hw / max(0.25, m[0] * n1[0] + m[1] * n1[1])
                out.append((p[0] + sign * m[0] * k, p[1] + sign * m[1] * k))
        return out
    return side(1) + list(reversed(side(-1)))


def inset_convex(pts, dist):
    """Move every edge of a convex polygon inward by dist (keeps the shape, opens gaps)."""
    pts = list(pts)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    sgn = 1 if area > 0 else -1
    lines = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        u = _unit(b[0] - a[0], b[1] - a[1])
        nn = (-u[1] * sgn, u[0] * sgn)              # inward normal
        lines.append(((a[0] + nn[0] * dist, a[1] + nn[1] * dist), u))
    out = []
    for (p1, u1), (p2, u2) in zip(lines[-1:] + lines[:-1], lines):
        den = u1[0] * u2[1] - u1[1] * u2[0]
        t = ((p2[0] - p1[0]) * u2[1] - (p2[1] - p1[1]) * u2[0]) / den
        out.append((p1[0] + u1[0] * t, p1[1] + u1[1] * t))
    return out


S = lambda d, w=1.5: {"d": d, "mode": "stroke", "width": w}


def F(d, holes=False):
    """Fill path. holes=True marks a path whose later sub-paths are cut out (even-odd rule)."""
    p = {"d": d, "mode": "fill", "width": 0}
    if holes:
        p["rule"] = "evenodd"
    return p
