#!/usr/bin/env python3
"""Cut the text samples listed in type-match/samples.json out of the concepts.

Writes type-match/crops/<id>.png (the concept's own pixels) and a contact sheet
type-match/crops/_contact_<n>.png (each crop enlarged, with its id and intended string) for
checking that every rectangle holds the whole string and nothing else.

usage: uv run --with pillow python -I crop_samples.py
"""
import json
import pathlib

from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
DESIGN = HERE.parent
CONCEPTS = DESIGN.parent / "concepts"
TM = DESIGN / "type-match"
SCALE = 5
PER_SHEET = 16


def main():
    spec = json.loads((TM / "samples.json").read_text())
    images = {k: Image.open(CONCEPTS / v).convert("RGB") for k, v in spec["concepts"].items()}
    out = TM / "crops"
    out.mkdir(exist_ok=True)
    label_font = ImageFont.truetype("/usr/share/fonts/liberation/LiberationMono-Regular.ttf", 15)
    tiles = []
    for s in spec["samples"]:
        x, y, w, h = s["rect"]
        crop = images[s["concept"]].crop((x, y, x + w, y + h))
        crop.save(out / (s["id"] + ".png"))
        big = crop.resize((w * SCALE, h * SCALE), Image.LANCZOS)
        tiles.append((s, big))
    for n in range(0, len(tiles), PER_SHEET):
        chunk = tiles[n:n + PER_SHEET]
        width = max(t.width for _, t in chunk) + 24
        height = sum(t.height + 34 for _, t in chunk) + 12
        sheet = Image.new("RGB", (width, height), (24, 24, 28))
        draw = ImageDraw.Draw(sheet)
        yy = 8
        for s, big in chunk:
            draw.text((12, yy), "%s   %r   rect %s" % (s["id"], s["text"], s["rect"]),
                      font=label_font, fill=(210, 210, 210))
            sheet.paste(big, (12, yy + 20))
            draw.rectangle((11, yy + 19, 12 + big.width, yy + 20 + big.height),
                           outline=(255, 0, 255))
            yy += big.height + 34
        name = out / ("_contact_%d.png" % (n // PER_SHEET + 1))
        sheet.save(name)
        print(name, sheet.size)


if __name__ == "__main__":
    main()
