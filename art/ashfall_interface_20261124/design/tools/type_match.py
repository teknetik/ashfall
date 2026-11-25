#!/usr/bin/env python3
"""Measure how well each candidate typeface matches the lettering cropped from the concepts.

For every sample (type-match/samples.json) and every candidate face (candidates/faces.json):

  1. the crop is turned into a text-intensity map (0 = backing, 1 = lettering colour),
     enlarged 4x, deskewed when it comes from the projected panel, and its ink box measured;
  2. the same string is set in the candidate and scaled so its ink height equals the crop's
     (for all-capital strings that is the cap height);
  3. the candidate's natural width at that height is compared with the crop's
     ("width" = candidate / concept, 1.00 is the same proportion), and the letter spacing
     that would make the widths equal is solved ("track", in em);
  4. with that spacing applied the candidate is blurred to the concept's softness and
     correlated with the crop ("ncc", 1.00 is identical), and its ink mass is compared
     ("mass" = candidate / concept, above 1 is heavier than the concept).

Results go to type-match/results.json; make_sheets.py and rank.py read them.

usage: uv run --with pillow --with numpy python -I type_match.py
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
DESIGN = HERE.parent
TM = DESIGN / "type-match"
CAND = TM / "candidates"
REPO = DESIGN.parents[2]
UP = 4          # working enlargement of the concept pixels
EM = 200        # size the candidates are first set at, px per em
BLURS = (1.4, 2.2, 3.0)

# The faces the game uses today, read in place for the "before" rows.
CURRENT = [
    {"family": "current-sans", "name": "Liberation Sans Narrow (current)", "weight": 400,
     "abs": str(REPO / "unity/AthenHill/Assets/AthenHill/UI/Art/ColonySans.ttf"),
     "source": "game"},
    {"family": "current-mono", "name": "Liberation Mono (current)", "weight": 400,
     "abs": str(REPO / "unity/AthenHill/Assets/AthenHill/UI/Art/LiberationMono-Regular.ttf"),
     "source": "game"},
]


def intensity_map(crop):
    """Return (t, bg, fg): t is 0 on the backing and 1 on the lettering."""
    a = np.asarray(crop, dtype=np.float32) / 255.0
    flat = a.reshape(-1, 3)
    lum = flat @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    order = np.argsort(lum)
    bg = np.median(flat[order[: len(order) // 2]], axis=0)
    d = flat - bg
    dist = np.linalg.norm(d, axis=1)
    top = np.argsort(dist)[-max(6, len(dist) // 60):]
    fg = flat[top].mean(axis=0)
    axis = fg - bg
    t = (d @ axis) / float(axis @ axis)
    return np.clip(t, 0.0, 1.3).reshape(a.shape[:2]), bg, fg


def enlarge(t, factor):
    img = Image.fromarray(t.astype(np.float32), mode="F")
    img = img.resize((t.shape[1] * factor, t.shape[0] * factor), Image.BICUBIC)
    return np.clip(np.asarray(img, dtype=np.float32), 0.0, 1.3)


def rotate(t, degrees):
    if abs(degrees) < 1e-6:
        return t
    img = Image.fromarray(t.astype(np.float32), mode="F")
    return np.asarray(img.rotate(degrees, resample=Image.BICUBIC), dtype=np.float32)


def deskew_angle(t):
    best = (None, 0.0)
    for step in range(-28, 29):
        ang = step * 0.25
        r = rotate(t, ang)
        prof = r.sum(axis=1)
        score = float(np.sum(np.diff(prof) ** 2))
        if best[0] is None or score > best[0]:
            best = (score, ang)
    return best[1]


def ink_box(t):
    """Ink box (x0, y0, x1, y1), half-open, of the main text band."""
    peak = float(np.percentile(t, 99.5))
    mask = t > 0.5 * peak
    rows = mask.sum(axis=1)
    if rows.max() == 0:
        return None
    centre = int(np.argmax(rows))
    y0 = centre
    while y0 > 0 and rows[y0 - 1] > 0:
        y0 -= 1
    y1 = centre
    while y1 < len(rows) - 1 and rows[y1 + 1] > 0:
        y1 += 1
    cols = np.where(mask[y0:y1 + 1].any(axis=0))[0]
    return int(cols[0]), y0, int(cols[-1]) + 1, y1 + 1


_font_cache = {}


def load_font(path):
    if path not in _font_cache:
        _font_cache[path] = ImageFont.truetype(path, EM, layout_engine=ImageFont.Layout.RAQM)
    return _font_cache[path]


def set_text(font, text, tracking_px=0.0, features=None):
    """Set text glyph by glyph (kerning kept) with extra tracking; returns an L image."""
    kw = {"features": features} if features else {}
    xs = []
    for i, ch in enumerate(text):
        xs.append(font.getlength(text[: i + 1], **kw) - font.getlength(ch, **kw))
    total = font.getlength(text, **kw) + tracking_px * (len(text) - 1)
    asc, desc = font.getmetrics()
    pad = EM // 2
    img = Image.new("L", (int(total) + 2 * pad, asc + desc + 2 * pad), 0)
    draw = ImageDraw.Draw(img)
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        draw.text((pad + xs[i] + i * tracking_px, pad + asc), ch, font=font, fill=255,
                  anchor="ls", **kw)
    return img


def tight(img):
    a = np.asarray(img, dtype=np.float32) / 255.0
    mask = a > 0.5
    ys = np.where(mask.any(axis=1))[0]
    xs = np.where(mask.any(axis=0))[0]
    return a[ys[0]: ys[-1] + 1, xs[0]: xs[-1] + 1]


def ncc(a, b):
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 0 else 0.0


def measure_sample(sample, crop):
    t, bg, fg = intensity_map(crop)
    big = enlarge(t, UP)
    angle = 0.0 if sample["flat"] else deskew_angle(big)
    big = rotate(big, angle)
    box = ink_box(big)
    return {"t": big, "bg": bg, "fg": fg, "angle": angle, "box": box}


def score_face(path, text, m, features=None):
    font = load_font(path)
    x0, y0, x1, y1 = m["box"]
    cw, ch = x1 - x0, y1 - y0
    nat = tight(set_text(font, text, 0.0, features))
    k = ch / nat.shape[0]
    width_ratio = nat.shape[1] * k / cw
    gaps = max(1, len(text) - 1)
    track_em = (cw / k - nat.shape[1]) / (gaps * EM)
    fitted = tight(set_text(font, text, track_em * EM, features))
    img = Image.fromarray((fitted * 255).astype(np.uint8), mode="L").resize((cw, ch), Image.LANCZOS)
    canvas = Image.new("L", (m["t"].shape[1], m["t"].shape[0]), 0)
    canvas.paste(img, (x0, y0))
    pad = 6
    ys = slice(max(0, y0 - pad), min(m["t"].shape[0], y1 + pad))
    xs = slice(max(0, x0 - pad), min(m["t"].shape[1], x1 + pad))
    ref = m["t"][ys, xs]
    best = -1.0
    for sigma in BLURS:
        blurred = np.asarray(canvas.filter(ImageFilter.GaussianBlur(sigma)), dtype=np.float32) / 255.0
        best = max(best, ncc(ref, blurred[ys, xs]))
    cand_mass = float((np.asarray(canvas, dtype=np.float32) / 255.0)[ys, xs].sum())
    ref_mass = float(np.clip(ref, 0, 1).sum())
    return {"width": round(width_ratio, 4), "track": round(track_em, 4),
            "ncc": round(best, 4), "mass": round(cand_mass / ref_mass, 3) if ref_mass else None,
            "cap_px_1080": None}


def main():
    spec = json.loads((TM / "samples.json").read_text())
    faces = json.loads((CAND / "faces.json").read_text())
    for f in faces:
        f["abs"] = str(CAND / f["path"])
    faces = CURRENT + faces
    only = set(sys.argv[1:])
    results = {"working_scale": UP, "samples": {}, "faces": []}
    for f in faces:
        results["faces"].append({k: f[k] for k in ("family", "name", "weight", "source")})
    for s in spec["samples"]:
        if only and s["id"] not in only:
            continue
        crop = Image.open(TM / "crops" / (s["id"] + ".png")).convert("RGB")
        m = measure_sample(s, crop)
        if m["box"] is None:
            print("no ink found in", s["id"])
            continue
        x0, y0, x1, y1 = m["box"]
        entry = {"text": s["text"], "role": s["role"], "flat": s["flat"],
                 "angle": m["angle"],
                 "ink_box_4x": m["box"],
                 "ink_px": [round((x1 - x0) / UP, 2), round((y1 - y0) / UP, 2)],
                 "bg": [round(float(v), 4) for v in m["bg"]],
                 "fg": [round(float(v), 4) for v in m["fg"]],
                 "scores": {}}
        for f in faces:
            key = "%s|%d" % (f["family"], f["weight"])
            try:
                entry["scores"][key] = score_face(f["abs"], s["text"], m)
            except Exception as exc:  # a face without a needed glyph, for example
                entry["scores"][key] = {"error": str(exc)[:120]}
        results["samples"][s["id"]] = entry
        best = sorted(((v["ncc"], k) for k, v in entry["scores"].items() if "ncc" in v), reverse=True)[:3]
        print("%-20s ink %5.1f x %4.1f px  angle %+.2f  best %s" % (
            s["id"], entry["ink_px"][0], entry["ink_px"][1], m["angle"],
            ", ".join("%s %.3f" % (k, n) for n, k in best)))
    out = TM / ("results.json" if not only else "results_partial.json")
    out.write_text(json.dumps(results, indent=1) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
