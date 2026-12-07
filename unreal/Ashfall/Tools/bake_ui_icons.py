"""Deterministic offline rasterizer for Ashfall UI vector icons and wordmark.

Reads icons.json (129 icons on a 24-unit grid) and wordmark.json (324.56 x 36)
and writes crisp white-RGB + coverage-alpha RGBA PNGs matching AshfallVector.cpp
stroke, fill (nonzero / evenodd), accent, and halo rules at high-DPI UI resolution.

Pure Python 3 stdlib (no Pillow/numpy required) so it runs identically both
standalone and inside Unreal Editor's Python environment.
"""
import argparse
import hashlib
import json
import math
import struct
import zlib
from pathlib import Path

_HERE = Path(__file__).resolve()
_PROJECT_DIR = _HERE.parents[1]
DEFAULT_ICONS_JSON = _PROJECT_DIR / "Content" / "Ashfall" / "Data" / "Json" / "UI" / "icons.json"
DEFAULT_WORDMARK_JSON = _PROJECT_DIR / "Content" / "Ashfall" / "Data" / "Json" / "UI" / "wordmark.json"
DEFAULT_OUT_DIR = _PROJECT_DIR / "Intermediate" / "UiIcons"

DEFAULT_ICON_SIZE = 128
DEFAULT_STROKE_PX = 8.0          # 1.5 * (128 / 24)
DEFAULT_HALO_GROW = 128.0 / 24.0 # 1.0 unit at 24x24 scaled to 128x128
DEFAULT_WORDMARK_SCALE = 4       # 324.56 * 4 = 1298, 36 * 4 = 144

VITALS_LARGE_SIZE = 256
VITALS_THIN_STROKE_PX = 1.6      # Matches ~1.2-1.4 px stroke at ~220-260 px display size
VITALS_GLOW_STROKE_PX = 4.2      # Matches ~3.6 px glow under-stroke in CharacterApps


def sanitize_name(name):
    out = []
    for ch in name:
        if ch.isalnum() or ch == "_":
            out.append(ch)
        else:
            out.append("_")
    return "".join(out)


def _arc_points(p0, rx, ry, rot_deg, large, sweep, p1, out):
    if rx <= 0.0 or ry <= 0.0 or (abs(p0[0] - p1[0]) < 1e-6 and abs(p0[1] - p1[1]) < 1e-6):
        out.append(p1)
        return
    phi = math.radians(rot_deg)
    c = math.cos(phi)
    s = math.sin(phi)
    dx = (p0[0] - p1[0]) * 0.5
    dy = (p0[1] - p1[1]) * 0.5
    ppx = c * dx + s * dy
    ppy = -s * dx + c * dy
    rx = abs(rx)
    ry = abs(ry)
    lam = (ppx * ppx) / (rx * rx) + (ppy * ppy) / (ry * ry)
    if lam > 1.0:
        k = math.sqrt(lam)
        rx *= k
        ry *= k
    rx2 = rx * rx
    ry2 = ry * ry
    ppx2 = ppx * ppx
    ppy2 = ppy * ppy
    num = rx2 * ry2 - rx2 * ppy2 - ry2 * ppx2
    den = rx2 * ppy2 + ry2 * ppx2
    coef = math.sqrt(max(0.0, num / den)) if den > 0.0 else 0.0
    if large == sweep:
        coef = -coef
    cpx = coef * rx * ppy / ry
    cpy = -coef * ry * ppx / rx
    mid_x = (p0[0] + p1[0]) * 0.5
    mid_y = (p0[1] + p1[1]) * 0.5
    cx = c * cpx - s * cpy + mid_x
    cy = s * cpx + c * cpy + mid_y

    def angle(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)

    ux = (ppx - cpx) / rx
    uy = (ppy - cpy) / ry
    vx = (-ppx - cpx) / rx
    vy = (-ppy - cpy) / ry
    theta1 = angle(1.0, 0.0, ux, uy)
    delta = angle(ux, uy, vx, vy)
    if not sweep and delta > 0.0:
        delta -= 2.0 * math.pi
    if sweep and delta < 0.0:
        delta += 2.0 * math.pi
    steps = max(2, min(96, math.ceil(abs(delta) / math.radians(4.0))))
    for i in range(1, steps + 1):
        t = theta1 + delta * i / steps
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        out.append((c * x - s * y + cx, s * x + c * y + cy))
    out[-1] = p1


def parse_path(d):
    """Parse SVG path string (M/L/H/V/Q/C/A/Z, abs & rel) into (polys, closed)."""
    tokens = []
    num = []

    def flush():
        if num:
            tokens.append("".join(num))
            num.clear()

    for ch in d:
        if ch.isalpha() and ch not in ("e", "E"):
            flush()
            tokens.append(ch)
        elif ch in (" ", ",", "\n", "\t", "\r"):
            flush()
        elif ch == "-" and num and num[-1] not in ("e", "E"):
            flush()
            num.append(ch)
        else:
            num.append(ch)
    flush()

    polys = []
    closed = []
    poly = None
    cur = (0.0, 0.0)
    start = (0.0, 0.0)
    cmd = "M"
    k = 0
    n_tok = len(tokens)

    def is_cmd(idx):
        return idx < n_tok and tokens[idx][0].isalpha()

    def nxt():
        nonlocal k
        if k < n_tok:
            val = float(tokens[k])
            k += 1
            return val
        return 0.0

    def begin(p):
        nonlocal poly, start
        poly = [p]
        polys.append(poly)
        closed.append(False)
        start = p

    while k < n_tok:
        if is_cmd(k):
            cmd = tokens[k][0]
            k += 1
        rel = cmd.islower()
        up = cmd.upper()
        bx, by = cur if rel else (0.0, 0.0)
        if up == "Z":
            if poly is not None:
                closed[-1] = True
            cur = start
            poly = None
            continue
        if up == "M":
            cur = (bx + nxt(), by + nxt())
            begin(cur)
            cmd = "l" if rel else "L"
            continue
        if poly is None:
            begin(cur)
        if up == "L":
            cur = (bx + nxt(), by + nxt())
            poly.append(cur)
        elif up == "H":
            cur = ((cur[0] if rel else 0.0) + nxt(), cur[1])
            poly.append(cur)
        elif up == "V":
            cur = (cur[0], (cur[1] if rel else 0.0) + nxt())
            poly.append(cur)
        elif up == "Q":
            c1x, c1y = bx + nxt(), by + nxt()
            p1x, p1y = bx + nxt(), by + nxt()
            cx, cy = cur
            steps = 16
            for s in range(1, steps + 1):
                t = s / steps
                u = 1.0 - t
                poly.append((
                    cx * u * u + c1x * 2.0 * u * t + p1x * t * t,
                    cy * u * u + c1y * 2.0 * u * t + p1y * t * t,
                ))
            cur = (p1x, p1y)
        elif up == "C":
            c1x, c1y = bx + nxt(), by + nxt()
            c2x, c2y = bx + nxt(), by + nxt()
            p1x, p1y = bx + nxt(), by + nxt()
            cx, cy = cur
            steps = 20
            for s in range(1, steps + 1):
                t = s / steps
                u = 1.0 - t
                poly.append((
                    cx * u * u * u + c1x * 3.0 * u * u * t + c2x * 3.0 * u * t * t + p1x * t * t * t,
                    cy * u * u * u + c1y * 3.0 * u * u * t + c2y * 3.0 * u * t * t + p1y * t * t * t,
                ))
            cur = (p1x, p1y)
        elif up == "A":
            rx, ry, rot, large, sweep, x, y = nxt(), nxt(), nxt(), nxt(), nxt(), nxt(), nxt()
            p1 = (bx + x, by + y)
            _arc_points(cur, rx, ry, rot, large != 0.0, sweep != 0.0, p1, poly)
            cur = p1
        else:
            k += 1

    return polys, closed


def _rasterize_stroke(segs, w, h, reach, radius, coverage):
    reach2 = reach * reach
    dist2_buf = {}
    for ax, ay, bx, by in segs:
        x0 = max(0, math.floor(min(ax, bx) - reach))
        x1 = min(w - 1, math.ceil(max(ax, bx) + reach))
        y0 = max(0, math.floor(min(ay, by) - reach))
        y1 = min(h - 1, math.ceil(max(ay, by) + reach))
        abx = bx - ax
        aby = by - ay
        len2 = abx * abx + aby * aby
        inv_len2 = (1.0 / len2) if len2 > 0.0 else 0.0
        for y in range(y0, y1 + 1):
            py = y + 0.5
            row_off = y * w
            for x in range(x0, x1 + 1):
                px = x + 0.5
                if len2 > 0.0:
                    t = ((px - ax) * abx + (py - ay) * aby) * inv_len2
                    if t < 0.0:
                        t = 0.0
                    elif t > 1.0:
                        t = 1.0
                else:
                    t = 0.0
                dx = px - (ax + abx * t)
                dy = py - (ay + aby * t)
                d2 = dx * dx + dy * dy
                if d2 < reach2:
                    idx = row_off + x
                    prev = dist2_buf.get(idx)
                    if prev is None or d2 < prev:
                        dist2_buf[idx] = d2

    for idx, d2 in dist2_buf.items():
        c = radius - math.sqrt(d2)
        if c > 0.0:
            if c > 1.0:
                c = 1.0
            if c > coverage[idx]:
                coverage[idx] = c


def _rasterize_fill(polys, w, h, even_odd, grow, coverage):
    edges = []
    min_x = float(w)
    max_x = 0.0
    min_y = float(h)
    max_y = 0.0
    for poly in polys:
        n = len(poly)
        if n < 2:
            continue
        for i in range(n):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % n]
            edges.append((ax, ay, bx, by))
            if ax < min_x:
                min_x = ax
            if ax > max_x:
                max_x = ax
            if ay < min_y:
                min_y = ay
            if ay > max_y:
                max_y = ay
    if not edges:
        return

    y0 = max(0, math.floor(min_y))
    y1 = min(h - 1, math.ceil(max_y))
    x0 = max(0, math.floor(min_x))
    x1 = min(w - 1, math.ceil(max_x))

    local_cov = {}
    for y in range(y0, y1 + 1):
        sub_counts = [0] * (x1 - x0 + 1) if x1 >= x0 else []
        if not sub_counts:
            continue
        for sy in range(4):
            py = y + (sy + 0.5) * 0.25
            crossings = []
            for ax, ay, bx, by in edges:
                if ay <= py < by:
                    crossings.append((ax + (bx - ax) * (py - ay) / (by - ay), 1))
                elif by <= py < ay:
                    crossings.append((ax + (bx - ax) * (py - ay) / (by - ay), -1))
            if not crossings:
                continue
            crossings.sort(key=lambda item: item[0])
            nc = len(crossings)
            ci = 0
            winding = 0
            for x in range(x0, x1 + 1):
                col = x - x0
                for sx in range(4):
                    px = x + (sx + 0.5) * 0.25
                    while ci < nc and crossings[ci][0] <= px:
                        winding += crossings[ci][1]
                        ci += 1
                    inside = (winding & 1) != 0 if even_odd else winding != 0
                    if inside:
                        sub_counts[col] += 1
        row_off = y * w
        for col, cnt in enumerate(sub_counts):
            if cnt > 0:
                c = cnt / 16.0
                idx = row_off + x0 + col
                local_cov[idx] = c
                if c > coverage[idx]:
                    coverage[idx] = c

    if grow > 0.0:
        reach = grow + 0.5
        reach2 = reach * reach
        dist2_buf = {}
        for ax, ay, bx, by in edges:
            ex0 = max(0, math.floor(min(ax, bx) - reach))
            ex1 = min(w - 1, math.ceil(max(ax, bx) + reach))
            ey0 = max(0, math.floor(min(ay, by) - reach))
            ey1 = min(h - 1, math.ceil(max(ay, by) + reach))
            abx = bx - ax
            aby = by - ay
            len2 = abx * abx + aby * aby
            inv_len2 = (1.0 / len2) if len2 > 0.0 else 0.0
            for y in range(ey0, ey1 + 1):
                py = y + 0.5
                row_off = y * w
                for x in range(ex0, ex1 + 1):
                    idx = row_off + x
                    if local_cov.get(idx, 0.0) >= 1.0:
                        continue
                    px = x + 0.5
                    if len2 > 0.0:
                        t = ((px - ax) * abx + (py - ay) * aby) * inv_len2
                        if t < 0.0:
                            t = 0.0
                        elif t > 1.0:
                            t = 1.0
                    else:
                        t = 0.0
                    dx = px - (ax + abx * t)
                    dy = py - (ay + aby * t)
                    d2 = dx * dx + dy * dy
                    if d2 < reach2:
                        prev = dist2_buf.get(idx)
                        if prev is None or d2 < prev:
                            dist2_buf[idx] = d2
        for idx, d2 in dist2_buf.items():
            c = reach - math.sqrt(d2)
            if c > 1.0:
                c = 1.0
            if c > coverage[idx]:
                coverage[idx] = c


def rasterize_art(viewbox_w, viewbox_h, paths, w, h, stroke_px, grow, skip_accent=False, only_accent=False):
    scale = min(w / viewbox_w, h / viewbox_h)
    ox = (w - viewbox_w * scale) * 0.5
    oy = (h - viewbox_h * scale) * 0.5
    coverage = [0.0] * (w * h)

    for p in paths:
        is_accent = p.get("role") == "accent"
        if (skip_accent and is_accent) or (only_accent and not is_accent):
            continue
        is_fill = p.get("mode") == "fill"
        even_odd = p.get("rule") == "evenodd"
        width_units = float(p.get("width", 0.0))

        raw_polys, closed = parse_path(p["d"])
        polys = [[(ox + pt[0] * scale, oy + pt[1] * scale) for pt in poly] for poly in raw_polys]

        if is_fill:
            _rasterize_fill(polys, w, h, even_odd, grow, coverage)
        else:
            half_width = max(0.5, width_units / 1.5 * stroke_px) * 0.5
            radius = half_width + grow + 0.5
            reach = half_width + grow + 1.5
            segs = []
            for idx, src in enumerate(polys):
                if len(src) < 2:
                    continue
                s = list(src)
                if not closed[idx]:
                    dx0 = s[0][0] - s[1][0]
                    dy0 = s[0][1] - s[1][1]
                    l0 = math.hypot(dx0, dy0)
                    if l0 > 1e-6:
                        s[0] = (s[0][0] + dx0 / l0 * half_width, s[0][1] + dy0 / l0 * half_width)
                    dx1 = s[-1][0] - s[-2][0]
                    dy1 = s[-1][1] - s[-2][1]
                    l1 = math.hypot(dx1, dy1)
                    if l1 > 1e-6:
                        s[-1] = (s[-1][0] + dx1 / l1 * half_width, s[-1][1] + dy1 / l1 * half_width)
                else:
                    s.append(s[0])
                for i in range(len(s) - 1):
                    segs.append((s[i][0], s[i][1], s[i + 1][0], s[i + 1][1]))
            _rasterize_stroke(segs, w, h, reach, radius, coverage)

    return bytes(max(0, min(255, round(c * 255.0))) for c in coverage)


def encode_white_alpha_png(alpha_bytes, w, h):
    """Encode white RGB (255,255,255) + alpha_bytes as deterministic RGBA8 PNG."""
    rows = []
    for y in range(h):
        row = bytearray(1 + w * 4)
        row[0] = 0
        off = y * w
        for x in range(w):
            p = 1 + x * 4
            row[p] = 255
            row[p + 1] = 255
            row[p + 2] = 255
            row[p + 3] = alpha_bytes[off + x]
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )


def _write_if_changed(path, data, force=False):
    if not force and path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def bake_all(
    icons_json=DEFAULT_ICONS_JSON,
    wordmark_json=DEFAULT_WORDMARK_JSON,
    out_dir=DEFAULT_OUT_DIR,
    icon_size=DEFAULT_ICON_SIZE,
    stroke_px=DEFAULT_STROKE_PX,
    halo_grow=DEFAULT_HALO_GROW,
    wordmark_scale=DEFAULT_WORDMARK_SCALE,
    force=False,
):
    icons_path = Path(icons_json)
    wordmark_path = Path(wordmark_json)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    icons = json.loads(icons_path.read_text(encoding="utf-8"))
    wordmark = json.loads(wordmark_path.read_text(encoding="utf-8"))

    written = 0
    unchanged = 0
    assets = []

    def emit(asset_name, w, h, alpha_bytes, source_name, variant):
        nonlocal written, unchanged
        png = encode_white_alpha_png(alpha_bytes, w, h)
        dst = out / (asset_name + ".png")
        if _write_if_changed(dst, png, force=force):
            written += 1
        else:
            unchanged += 1
        assets.append({
            "asset": asset_name,
            "file": str(dst),
            "width": w,
            "height": h,
            "source": source_name,
            "variant": variant,
            "sha256": hashlib.sha256(png).hexdigest(),
        })

    for name in sorted(icons.keys()):
        spec = icons[name]
        vb = float(spec["viewBox"])
        paths = spec["paths"]
        sname = sanitize_name(name)

        base_alpha = rasterize_art(vb, vb, paths, icon_size, icon_size, stroke_px, 0.0)
        emit("T_Icon_" + sname, icon_size, icon_size, base_alpha, name, "base")

        halo_alpha = rasterize_art(vb, vb, paths, icon_size, icon_size, stroke_px, halo_grow)
        emit("T_Icon_" + sname + "_Halo", icon_size, icon_size, halo_alpha, name, "halo")

        if name == "vitals-figure":
            thin_alpha = rasterize_art(vb, vb, paths, VITALS_LARGE_SIZE, VITALS_LARGE_SIZE, VITALS_THIN_STROKE_PX, 0.0)
            emit("T_Icon_" + sname + "_Thin", VITALS_LARGE_SIZE, VITALS_LARGE_SIZE, thin_alpha, name, "thin")

            glow_alpha = rasterize_art(vb, vb, paths, VITALS_LARGE_SIZE, VITALS_LARGE_SIZE, VITALS_GLOW_STROKE_PX, 0.0)
            emit("T_Icon_" + sname + "_Glow", VITALS_LARGE_SIZE, VITALS_LARGE_SIZE, glow_alpha, name, "glow")

    wb = wordmark["viewBox"]
    wm_vb_w = float(wb["width"])
    wm_vb_h = float(wb["height"])
    wm_w = round(wm_vb_w * wordmark_scale)
    wm_h = round(wm_vb_h * wordmark_scale)
    wm_paths = wordmark["paths"]

    wm_base = rasterize_art(wm_vb_w, wm_vb_h, wm_paths, wm_w, wm_h, 1.5 * wordmark_scale, 0.0, skip_accent=True)
    emit("T_Wordmark_Base", wm_w, wm_h, wm_base, "wordmark", "base")

    wm_acc = rasterize_art(wm_vb_w, wm_vb_h, wm_paths, wm_w, wm_h, 1.5 * wordmark_scale, 0.0, only_accent=True)
    emit("T_Wordmark_Accent", wm_w, wm_h, wm_acc, "wordmark", "accent")

    manifest = {
        "icon_count": len(icons),
        "asset_count": len(assets),
        "icon_size": icon_size,
        "wordmark_size": [wm_w, wm_h],
        "written": written,
        "unchanged": unchanged,
        "assets": assets,
    }
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    _write_if_changed(out / "manifest.json", manifest_bytes, force=force)
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bake Ashfall UI icons and wordmark to RGBA PNGs.")
    ap.add_argument("--icons-json", default=str(DEFAULT_ICONS_JSON))
    ap.add_argument("--wordmark-json", default=str(DEFAULT_WORDMARK_JSON))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--icon-size", type=int, default=DEFAULT_ICON_SIZE)
    ap.add_argument("--stroke-px", type=float, default=DEFAULT_STROKE_PX)
    ap.add_argument("--halo-grow", type=float, default=DEFAULT_HALO_GROW)
    ap.add_argument("--wordmark-scale", type=int, default=DEFAULT_WORDMARK_SCALE)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    m = bake_all(
        icons_json=args.icons_json,
        wordmark_json=args.wordmark_json,
        out_dir=args.out_dir,
        icon_size=args.icon_size,
        stroke_px=args.stroke_px,
        halo_grow=args.halo_grow,
        wordmark_scale=args.wordmark_scale,
        force=args.force,
    )
    print(
        f"Baked {m['icon_count']} icons + wordmark -> {m['asset_count']} PNGs "
        f"(written={m['written']}, unchanged={m['unchanged']}) in {args.out_dir}"
    )


if __name__ == "__main__":
    main()
