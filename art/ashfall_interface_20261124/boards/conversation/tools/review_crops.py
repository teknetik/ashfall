"""Review crops (read-only helper, writes only into check/review/): the bottom band of every conversation board, where
the reply rows, notice and hint row sit, stacked into one picture per group so each can be looked at enlarged.
Usage: python3 -I review_crops.py"""
import subprocess
from pathlib import Path

AREA = Path(__file__).resolve().parent.parent
PNG = AREA / "png"
OUT = AREA / "check" / "review"
OUT.mkdir(parents=True, exist_ok=True)
FONT = str(AREA.parent.parent / "design" / "fonts" / "SofiaSansSemiCondensed-Medium.ttf")
BOARDS = sorted(p.stem for p in PNG.glob("c*.png"))


def group(name, ids, geom):
    args = ["magick", "montage"]
    for b in ids:
        args += ["-label", b, f"{PNG / (b + '.png')}[{geom}]"]
    args += ["-tile", "1x", "-geometry", "+4+4", "-background", "#0b0f10", "-fill", "#d8e4e6", "-font", FONT,
             "-pointsize", "18", "-depth", "8", str(OUT / f"{name}.png")]
    subprocess.run(args, check=True)
    print("wrote", OUT / f"{name}.png")


# the hint row and the replies above it (x 560-1360, y 880-1060)
for k in range(0, len(BOARDS), 6):
    group(f"hints-{k // 6 + 1}", BOARDS[k:k + 6], "800x180+560+880")
