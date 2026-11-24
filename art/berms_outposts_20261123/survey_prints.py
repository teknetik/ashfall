"""Make the north dunes survey contact prints from native photographs of the Berms."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
VIEWS = ROOT / "unity/evidence/berms-outposts/20261123/native/worklight-review"
ART = ROOT / "unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
PLATES = [
    ("cam_bo_ridge_window-13", "11   SOUTH RIDGE"),
    ("cam_bo_windpump-13", "12   AQUIFER"),
    ("cam_bo_northgate_tram-13", "13   NORTHGATE"),
]


def bake():
    paper = Image.new("RGB", (1536, 596), (222, 211, 180))
    draw = ImageDraw.Draw(paper)
    font = ImageFont.truetype("/usr/share/fonts/liberation/LiberationMono-Regular.ttf", 34)
    for index, (name, caption) in enumerate(PLATES):
        with Image.open(VIEWS / (name + ".png")) as capture:
            width, height = capture.size
            # Crop the photographic subject from the game view, inside the HUD.
            crop = capture.crop((int(.25*width), int(.19*height), int(.75*width), int(.79*height)))
        frame = ImageOps.fit(crop.convert("L"), (470, 450))
        frame = ImageOps.autocontrast(frame, cutoff=.8)
        toned = ImageOps.colorize(frame, (32, 35, 35), (217, 207, 183))
        left = index * 512
        paper.paste(toned, (left+21, 27))
        draw.line((left+23, 500, left+487, 500), fill=(136, 122, 99), width=2)
        draw.text((left+27, 514), caption, font=font, fill=(65, 57, 47))
    rng = np.random.default_rng(141)
    pixels = np.asarray(paper, dtype=float)
    grain = rng.normal(0, 2.2, (*pixels.shape[:2], 1))
    Image.fromarray(np.uint8(np.clip(pixels+grain, 0, 255))).save(
        ART / "BO_DunePrints.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    bake()
