#!/usr/bin/env python3
"""Build the comparison sheets: the concept crop with the same string set in each candidate.

Every candidate is drawn at the crop's ink height (cap height for all-capital strings), at
its own natural letter spacing, in the crop's own lettering and backing colours, with its
left ink edge on the crop's. Two thin guides mark the left and right ink edges of the
concept, so a candidate that ends short of the right guide is narrower than the concept and
one that passes it is wider. The label gives weight, natural width against the concept (w),
the letter spacing that would close the gap (trk, em), the correlation (ncc) and the ink
mass against the concept (mass, above 1 = heavier).

usage: uv run --with pillow --with numpy python -I make_sheets.py [--set shortlist|finalists] [sample ids]
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import type_match as tm  # noqa: E402

TM = tm.TM
UP = tm.UP

SETS = {
    # every family named in the task plus the DIN-like additions that ranked well
    "shortlist": [
        "sofiasanssemicondensed", "sofiasans", "barlow", "barlowsemicondensed", "rajdhani",
        "sairasemicondensed", "saira", "titilliumweb", "overpass", "aneklatin",
        "encodesanssemicondensed", "ibmplexsanscondensed", "robotocondensed", "oxanium",
        "exo2", "chakrapetch", "electrolize", "jura", "current-sans",
    ],
    "shortlist_num": ["sharetechmono", "jetbrainsmono", "ibmplexmono", "current-mono"],
    "finalists": ["rajdhani", "sofiasanssemicondensed", "barlowsemicondensed", "barlow",
                  "titilliumweb", "oxanium", "current-sans"],
    "finalists_num": [],
}


def pick_weight(scores, family, weights=(400, 500, 600, 700)):
    """Weight whose ink mass is nearest the concept's (0.95 allows for the concept's glow)."""
    best = None
    for w in weights:
        v = scores.get("%s|%d" % (family, w))
        if not v or "ncc" not in v:
            continue
        d = abs((v["mass"] or 0) - 0.95)
        if best is None or d < best[0]:
            best = (d, w, v)
    if best is None:
        for k, v in scores.items():
            if k.split("|")[0] == family and "ncc" in v:
                return int(k.split("|")[1]), v
        return None, None
    return best[1], best[2]


def colour(v):
    return tuple(int(round(max(0.0, min(1.0, float(c))) * 255)) for c in v)


def main():
    args = sys.argv[1:]
    which = "shortlist"
    if "--set" in args:
        i = args.index("--set")
        which = args[i + 1]
        del args[i:i + 2]
    res = json.loads((TM / "results.json").read_text())
    spec = json.loads((TM / "samples.json").read_text())
    faces = json.loads((tm.CAND / "faces.json").read_text())
    path_of = {"%s|%d" % (f["family"], f["weight"]): str(tm.CAND / f["path"]) for f in faces}
    name_of = {f["family"]: f["name"] for f in faces}
    for f in tm.CURRENT:
        path_of["%s|%d" % (f["family"], f["weight"])] = f["abs"]
        name_of[f["family"]] = f["name"]
    label_font = ImageFont.truetype("/usr/share/fonts/liberation/LiberationMono-Regular.ttf", 13)
    head_font = ImageFont.truetype("/usr/share/fonts/liberation/LiberationMono-Bold.ttf", 15)
    outdir = TM / "sheets" / which
    outdir.mkdir(parents=True, exist_ok=True)
    for s in spec["samples"]:
        if args and s["id"] not in args:
            continue
        r = res["samples"].get(s["id"])
        if not r:
            continue
        crop = Image.open(TM / "crops" / (s["id"] + ".png")).convert("RGB")
        big = crop.resize((crop.width * UP, crop.height * UP), Image.LANCZOS)
        if abs(r["angle"]) > 1e-6:
            big = big.rotate(r["angle"], resample=Image.BICUBIC, fillcolor=colour(r["bg"]))
        x0, y0, x1, y1 = r["ink_box_4x"]
        cw, ch = x1 - x0, y1 - y0
        families = list(SETS[which])
        if s["role"] == "num":
            families += SETS.get(which + "_num", [])
        panel_w = int(big.width * 1.22) + 8
        panel_h = big.height
        cols = 2 if panel_w >= 560 else 1
        row_h = panel_h + 22
        rows = (len(families) + cols - 1) // cols
        gap = 18
        width = cols * panel_w + (cols + 1) * gap
        top = 46 + panel_h + 30
        height = top + rows * row_h + 16
        sheet = Image.new("RGB", (width, height), (22, 22, 26))
        draw = ImageDraw.Draw(sheet)
        scale_1080 = 1920.0 / 1672.0
        draw.text((gap, 8), "%s   %r   concept %s%s" % (
            s["id"], s["text"], s["concept"], "" if s["flat"] else "   (projected panel: width not trusted)"),
            font=head_font, fill=(235, 235, 235))
        draw.text((gap, 27), "concept ink box %.1f x %.1f px  (= %.1f x %.1f px in a 1920-wide frame)%s" % (
            r["ink_px"][0], r["ink_px"][1], r["ink_px"][0] * scale_1080, r["ink_px"][1] * scale_1080,
            "   deskewed %+.2f deg" % r["angle"] if abs(r["angle"]) > 1e-6 else ""),
            font=label_font, fill=(170, 170, 170))
        cy = 46
        sheet.paste(big, (gap, cy))
        draw.text((gap + big.width + 10, cy + 2), "CONCEPT (x%d)" % UP, font=label_font, fill=(255, 190, 90))
        for gx in (x0, x1):
            draw.line((gap + gx, cy - 3, gap + gx, cy + panel_h + 2), fill=(255, 0, 255), width=1)
        fg, bg = colour(r["fg"]), colour(r["bg"])
        for i, fam in enumerate(families):
            col, row = i % cols, i // cols
            px = gap + col * (panel_w + gap)
            py = top + row * row_h
            weight, v = pick_weight(r["scores"], fam)
            if weight is None:
                draw.text((px, py), "%s: not scored" % fam, font=label_font, fill=(200, 120, 120))
                continue
            font = tm.load_font(path_of["%s|%d" % (fam, weight)])
            nat = tm.tight(tm.set_text(font, s["text"], 0.0))
            k = ch / nat.shape[0]
            w_px = max(1, int(round(nat.shape[1] * k)))
            mask = Image.fromarray((nat * 255).astype(np.uint8), mode="L").resize((w_px, ch), Image.LANCZOS)
            panel = Image.new("RGB", (panel_w, panel_h), bg)
            panel.paste(Image.new("RGB", mask.size, fg), (x0, y0), mask)
            sheet.paste(panel, (px, py + 18))
            for gx in (x0, x1):
                draw.line((px + gx, py + 16, px + gx, py + 18 + panel_h), fill=(255, 0, 255), width=1)
            draw.text((px, py + 1), "%s %d   w %.2f  trk %+.3f  ncc %.2f  mass %.2f" % (
                name_of.get(fam, fam), weight, v["width"], v["track"], v["ncc"], v["mass"]),
                font=label_font, fill=(200, 200, 205))
        out = outdir / (s["id"] + ".png")
        sheet.save(out)
        print(out, sheet.size)


if __name__ == "__main__":
    main()
